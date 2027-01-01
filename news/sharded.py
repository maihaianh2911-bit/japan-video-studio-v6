"""Cinema v8.0 — 4-Core Sharded Parallel Video Encoder (`news/sharded.py`).

Unlocks all 4 vCPUs on GitHub Actions `ubuntu-24.04` runners by splitting deterministic frame rendering
`f(frame_idx)` across forked worker processes (zero-copy CoW on Linux), encoding GOP-aligned video-only
H.264 segments in parallel (`-threads 2`), and stitching them losslessly via `ffmpeg -f concat -c copy`
combined with a single audio/BGM/SFX mux pass.

Falls back cleanly and automatically to single-process piping when:
- OS is non-POSIX (Windows), OR
- NVIDIA NVENC hardware encoding is available (already 400+ fps), OR
- `total_frames < min_frames` (short tests like `encode_test.py`), OR
- `has_live_clips=True` (active `.mp4` clip subprocess pipes cannot cross `fork()`), OR
- `NEWS_SHARD_WORKERS=1` is set explicitly.
"""
from __future__ import annotations

import multiprocessing as mp
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Callable

from PIL import Image


def _has_live_clips(photos: dict | None) -> bool:
    for plist in (photos or {}).values():
        for p in (plist or ()):
            if getattr(p, "clip", None) is not None:
                return True
    return False


def _extract_audio_mux_args(full_cmd: list[str], out_mp4: Path) -> tuple[list[str], list[str]]:
    """Split a standard rawvideo-stdin+audio ffmpeg command into `(video_enc_args, audio_and_mux_args)`.

    Expects input 0 to be `-f rawvideo ... -i -` and input 1+ to be audio (`wav`, optional `music`, `sfx`).
    """
    # Find index of first `-i -`
    raw_i = -1
    for i in range(len(full_cmd) - 1):
        if full_cmd[i] == "-i" and full_cmd[i + 1] == "-":
            raw_i = i + 2
            break
    if raw_i < 0:
        raise ValueError("Cannot parse rawvideo stdin marker `-i -` in ffmpeg command")

    # Find `-c:v` and `-c:a`
    cv_i = full_cmd.index("-c:v")
    ca_i = full_cmd.index("-c:a")

    audio_inputs_and_maps = list(full_cmd[raw_i:cv_i])
    video_enc = list(full_cmd[cv_i:ca_i])
    audio_enc_tail = list(full_cmd[ca_i:-1])  # drop final out_mp4 path
    return video_enc, audio_inputs_and_maps, audio_enc_tail


def _strip_threads(v_args: list[str]) -> list[str]:
    out = []
    skip = False
    for tok in v_args:
        if skip:
            skip = False
            continue
        if tok == "-threads":
            skip = True
            continue
        out.append(tok)
    return out


def _shard_worker(
    shard_idx: int,
    f_start: int,
    f_end: int,
    width: int,
    height: int,
    fps: int,
    v_args: list[str],
    seg_path: str,
    frame_fn: Callable[[int], Image.Image],
    err_queue,
) -> None:
    try:
        v_clean = _strip_threads(v_args)
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24",
            "-video_size", f"{width}x{height}", "-framerate", str(fps), "-i", "-",
            *v_clean,
            "-g", str(fps * 2), "-threads", "2",
            "-an", seg_path,
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            try:
                for f_i in range(f_start, f_end):
                    fr = frame_fn(f_i)
                    if fr.mode != "RGB":
                        fr = fr.convert("RGB")
                    proc.stdin.write(fr.tobytes())
            finally:
                proc.stdin.close()
            rc = proc.wait()
            if rc != 0:
                raise RuntimeError(f"shard {shard_idx} ffmpeg exited with code {rc}")
        err_queue.put((shard_idx, None))
    except BaseException as exc:
        err_queue.put((shard_idx, f"shard {shard_idx} [{f_start}:{f_end}] failed: {type(exc).__name__}: {exc}"))


def encode_video(
    cmd: list[str],
    total_frames: int,
    width: int,
    height: int,
    fps: int,
    frame_fn: Callable[[int], Image.Image],
    out_mp4: Path,
    photos: dict | None = None,
    min_frames: int = 240,
    max_workers: int | None = None,
    on_close: Callable[[], None] | None = None,
) -> bool:
    """Encode `total_frames` via 4-core Linux fork-sharding when safe, else single-process pipe.

    Returns `True` when sharded parallel encoding was used, `False` when single-process pipe ran.
    """
    from . import render as R

    env_w = os.environ.get("NEWS_SHARD_WORKERS", "").strip()
    if max_workers is None:
        if env_w.isdigit():
            n_workers = int(env_w)
        else:
            n_workers = min(4, max(1, os.cpu_count() or 1))
    else:
        n_workers = max(1, int(max_workers))

    can_shard = (
        os.name == "posix"
        and n_workers >= 2
        and total_frames >= min_frames
        and not R._has_nvenc()
        and not _has_live_clips(photos)
    )

    if not can_shard:
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
            try:
                for f_i in range(total_frames):
                    fr = frame_fn(f_i)
                    if fr.mode != "RGB":
                        fr = fr.convert("RGB")
                    proc.stdin.write(fr.tobytes())
            finally:
                proc.stdin.close()
                if on_close is not None:
                    on_close()
            if proc.wait() != 0:
                raise RuntimeError(f"FFmpeg encode failed for {out_mp4}")
        return False

    v_args, audio_inputs_and_maps, audio_enc_tail = _extract_audio_mux_args(cmd, out_mp4)
    # Shift `-map 0:v` / input indices: concat video is still input 0, wav is still input 1, music is still input 2+!
    ctx = mp.get_context("fork")
    tmp_dir = Path(tempfile.mkdtemp(prefix="jnews-shards-"))
    try:
        n_shards = min(n_workers, max(2, total_frames // 30))
        base_chunk = total_frames // n_shards
        ranges = []
        cur = 0
        for s_i in range(n_shards):
            end = total_frames if s_i == n_shards - 1 else (cur + base_chunk)
            ranges.append((s_i, cur, end))
            cur = end

        err_q = ctx.Queue()
        procs = []
        seg_paths = []
        for s_i, f0, f1 in ranges:
            seg_p = str(tmp_dir / f"seg_{s_i:02d}.mp4")
            seg_paths.append(seg_p)
            p = ctx.Process(
                target=_shard_worker,
                args=(s_i, f0, f1, width, height, fps, v_args, seg_p, frame_fn, err_q),
            )
            p.start()
            procs.append(p)

        failures = []
        for _ in range(len(procs)):
            _, err_msg = err_q.get()
            if err_msg:
                failures.append(err_msg)
        for p in procs:
            p.join()
            if p.exitcode not in (0, None) and not failures:
                failures.append(f"shard process exited with code {p.exitcode}")

        if failures:
            raise RuntimeError("Sharded encode failed: " + " | ".join(failures))

        concat_list = tmp_dir / "concat.txt"
        concat_list.write_text(
            "".join(f"file '{sp}'\n" for sp in seg_paths),
            encoding="utf-8",
        )
        mux_cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_list),
            *audio_inputs_and_maps,
            "-c:v", "copy",
            *audio_enc_tail,
            str(out_mp4),
        ]
        res = subprocess.run(mux_cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Sharded concat/mux failed: {res.stderr.strip()[-400:]}")
        return True
    finally:
        if on_close is not None:
            on_close()
        shutil.rmtree(tmp_dir, ignore_errors=True)
