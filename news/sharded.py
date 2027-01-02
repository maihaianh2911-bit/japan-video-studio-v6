"""Cinema v8.0 — 4-Core Sharded Parallel Video Encoder + 2-Pass Linear EBU R128 Mux (`news/sharded.py`).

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

import json
import multiprocessing as mp
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import tempfile
from typing import Callable

from PIL import Image


_LOUDNORM_RE = re.compile(r"loudnorm=I=(-?\d+(?:\.\d+)?):TP=(-?\d+(?:\.\d+)?):LRA=(\d+(?:\.\d+)?)")


def _upgrade_mux_loudnorm_2pass(mux_cmd: list[str]) -> list[str]:
    """Run a fast audio-only Pass-1 EBU R128 measurement and upgrade the final `loudnorm=` stage to true
    2-pass `linear=true` broadcast mastering (zero dynamic AGC pumping on pauses, ~0.8s overhead, 0 video cost).
    Falls back cleanly to the original 1-pass command if audio is silent or unmeasurable."""
    if os.environ.get("NEWS_LOUDNORM_2PASS", "1") == "0":
        return mux_cmd
    target_idx = -1
    for i in range(len(mux_cmd) - 1):
        if mux_cmd[i] in ("-filter_complex", "-af") and _LOUDNORM_RE.search(mux_cmd[i + 1]):
            target_idx = i + 1
            break
    if target_idx < 0:
        return mux_cmd

    is_fc = mux_cmd[target_idx - 1] == "-filter_complex"
    orig_graph = mux_cmd[target_idx]
    matches = list(_LOUDNORM_RE.finditer(orig_graph))
    if not matches:
        return mux_cmd
    # Upgrade ONLY the final master loudnorm (never the earlier BGM-bed loudnorm)
    last_m = matches[-1]
    t_i, t_tp, t_lra = last_m.group(1), last_m.group(2), last_m.group(3)
    measure_filter = f"loudnorm=I={t_i}:TP={t_tp}:LRA={t_lra}:print_format=json"
    pass1_graph = orig_graph[: last_m.start()] + measure_filter + orig_graph[last_m.end() :]

    # Build audio-only Pass-1 command (drop video concat input 0? Keep input 0 with -vn so stream indices 1:a, 2:a stay identical!)
    pass1_cmd: list[str] = ["ffmpeg", "-hide_banner", "-loglevel", "info", "-y"]
    i = 0
    # Copy from first input onward up to `-c:v`, replacing the filter graph with pass1_graph and stripping video maps
    while i < len(mux_cmd):
        tok = mux_cmd[i]
        if tok == "ffmpeg":
            i += 1
            continue
        if tok in ("-hide_banner", "-y"):
            i += 1
            continue
        if tok == "-loglevel":
            i += 2
            continue
        if tok == "-c:v":
            break
        if tok == "-map" and i + 1 < len(mux_cmd) and ":v" in mux_cmd[i + 1]:
            i += 2
            continue
        if i == target_idx:
            pass1_cmd.append(pass1_graph)
            i += 1
            continue
        pass1_cmd.append(tok)
        i += 1
    if not is_fc:
        # Plain `-af` voice-only mode: pass1_graph sits after `-c:v` in mux_cmd; map audio input 1:a explicitly
        pass1_cmd.extend(["-map", "1:a", "-vn", "-af", pass1_graph, "-f", "null", "-"])
    else:
        pass1_cmd.extend(["-vn", "-f", "null", "-"])

    try:
        proc = subprocess.run(pass1_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        stderr = proc.stderr or ""
        # Find the LAST JSON block emitted by loudnorm=print_format=json
        j_start = stderr.rfind("{")
        j_end = stderr.rfind("}")
        if proc.returncode != 0 or j_start < 0 or j_end <= j_start:
            return mux_cmd
        stats = json.loads(stderr[j_start : j_end + 1])
        m_i = float(stats["input_i"])
        m_tp = float(stats["input_tp"])
        m_lra = float(stats["input_lra"])
        m_th = float(stats["input_thresh"])
        m_off = float(stats["target_offset"])
        if any(abs(v) > 90.0 or v != v for v in (m_i, m_tp, m_lra, m_th, m_off)):
            return mux_cmd
        if m_i < -55.0:  # silent synthetic WAV (e.g. unit test)
            return mux_cmd
        # Cinema v8.3.3: Use exact Pass-1 measured linear EBU R128 gain (`volume=dB:precision=float`) followed by the
        # existing downstream `alimiter=limit=0.80` instead of FFmpeg 6.1 `loudnorm=...:linear=true`, whose 3.0s
        # internal ring buffer can fall back to dynamic mode when `measured_TP + offset > target_TP` and replay
        # ~1.0-1.2s of speech 3s before EOF (truncating the final word via `-shortest`).
        gain_db = max(-14.0, min(14.0, float(t_i) - m_i))
        excess_tp = max(0.0, (m_tp + gain_db) - (-1.94))
        gain_db = max(-14.0, min(14.0, gain_db + min(0.28, excess_tp * 0.08)))
        linear_filter = f"volume={gain_db:.2f}dB:precision=float"
        upgraded = list(mux_cmd)
        upgraded[target_idx] = orig_graph[: last_m.start()] + linear_filter + orig_graph[last_m.end() :]
        return upgraded
    except Exception:
        return mux_cmd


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
        gop = int(fps * 2)
        closed_gop_args = (
            [
                "-g", str(gop), "-keyint_min", str(gop), "-sc_threshold", "0",
                "-x264-params", f"open-gop=0:scenecut=0:keyint={gop}:min-keyint={gop}",
            ]
            if "libx264" in v_clean
            else ["-g", str(gop)]
        )
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24",
            "-video_size", f"{width}x{height}", "-framerate", str(fps), "-i", "-",
            *v_clean,
            *closed_gop_args, "-threads", "2",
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

        failures: list[str] = []
        reported: set[int] = set()
        while len(reported) < len(procs):
            try:
                s_done, err_msg = err_q.get(timeout=0.5)
                reported.add(int(s_done))
                if err_msg:
                    failures.append(err_msg)
            except queue.Empty:
                if not any(p.is_alive() for p in procs):
                    # Drain any messages put right before exit
                    while True:
                        try:
                            s_done, err_msg = err_q.get_nowait()
                            reported.add(int(s_done))
                            if err_msg:
                                failures.append(err_msg)
                        except queue.Empty:
                            break
                    break
        for idx_p, p in enumerate(procs):
            p.join(timeout=5.0)
            if p.exitcode not in (0, None) and idx_p not in reported:
                failures.append(f"shard {idx_p} died unexpectedly (exitcode={p.exitcode})")
            elif p.exitcode not in (0, None) and not failures:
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
        mux_cmd = _upgrade_mux_loudnorm_2pass(mux_cmd)
        res = subprocess.run(mux_cmd, capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(f"Sharded concat/mux failed: {res.stderr.strip()[-400:]}")
        return True
    finally:
        if on_close is not None:
            on_close()
        shutil.rmtree(tmp_dir, ignore_errors=True)
