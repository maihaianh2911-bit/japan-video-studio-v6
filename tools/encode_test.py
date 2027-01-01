"""Cinema v8.1 Active-Channel FFmpeg Encode Smoke Test (`tools/encode_test.py`).

Encodes 3 seconds of real 1080x1920 @ 60fps (9:16 Short CapCut-Smooth) and 1920x1080 @ 30fps (16:9 Long)
video across ALL 7 active Cinema engine styles powering the 9 self-built Content Channels (`magazine, fushi,
misuteri, chiri, kotoba, otona, rekishi`) with Stereo M/S Broadcast -14.5 LUFS audio mixing and `cover.jpg`.

Usage: python tools/encode_test.py stories/mau-boj.json <find folder> <out folder>
"""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import wave

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from news.custom import Music, load_story  # noqa: E402
from news.motion import short_fps  # noqa: E402
from news.render import caption_chunks, encode, use_keywords, use_style  # noqa: E402
from news.voice import Caption  # noqa: E402

SECONDS, RATE = 3.0, 24000

ALL_STYLES = (
    "magazine",   # K01
    "fushi",      # K05
    "misuteri",   # K10
    "chiri",      # K11 & K14
    "kotoba",     # K12
    "otona",      # K13
    "rekishi",    # K08 (Long-01) & K06 (Long-02)
)


def _encode_one(args: tuple[str, str, str, str]) -> str:
    name, story_s, pictures_s, out_s = args
    story, pictures, out = Path(story_s), Path(pictures_s), Path(out_s)
    release, beats, photos = load_story(story, pictures)
    beats = beats[:2]
    half = SECONDS / len(beats)
    intervals = [(index * half, (index + 1) * half) for index in range(len(beats))]
    captions = [Caption(start, end, caption_chunks(beat.lines[0])[0]) for beat, (start, end) in zip(beats, intervals)]
    use_keywords(release.keywords)

    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    tone = folder / "tone.ogg"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=330:duration=2",
         "-c:a", "libvorbis", str(tone)],
        check=True,
    )
    scene_beats = [replace(beats[0], quotes=(0,), era="2005年"), *beats[1:]]
    scene_release = replace(release, music=Music(str(tone), "Test tone.ogg", "", "", ""))

    if name == "fushi":
        scene_beats = [
            replace(beats[0], quotes=(), value="年収850万円の罠"),
            replace(beats[1], quotes=(), value="第1の罠：手取り減"),
        ]
        scene_release = replace(
            scene_release,
            masthead="昇給100万円なのに\n[手取りが消える理由]",
            kicker="年収850万円の罠",
            extra={"scene_fushis": [None, None], "line_yellows": [(), ()], "line_strongs": [(), ()]},
        )
    elif name == "misuteri":
        scene_beats = [replace(beats[0], quotes=()), replace(beats[1], quotes=())]
        scene_release = replace(
            scene_release,
            masthead="国の禁足地\n仁徳天皇陵",
            extra={"scene_misuteris": [{"lead": "国の禁足地", "title": "仁徳天皇陵"}, {"lead": "明治5年", "title": "黄金の甲冑"}]},
        )
    elif name == "chiri":
        scene_release = replace(
            scene_release,
            kicker="日本の地図ミステリー",
            masthead="岩手県の広さは\n1都3県よりデカい？",
            extra={"chiri": None, "scene_maps": [None, None]},
        )
    elif name in ("kotoba", "otona"):
        scene_beats = [scene_beats[0], replace(scene_beats[1], value="1つ目", evidence="心の余白")]
        scene_release = replace(scene_release, masthead="優しい人ほど突然いなくなる", kicker="大人の人間関係")
    elif name == "rekishi":
        scene_release = replace(
            scene_release,
            kicker="幕末ドキュメント",
            masthead="新選組",
            extra={
                "rekishi": {"theme": "nihonshi", "topic": "新選組", "years": "1863–1869"},
                "scene_rekishis": [{"kind": "hook"}, {"stamp": "1863年 京都"}],
                "line_rubies": [(), ()],
            },
        )

    wav = folder / "silence.wav"
    with wave.open(str(wav), "wb") as silence:
        silence.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        silence.writeframes(bytes(2 * int(SECONDS * RATE)))
    use_style(name)
    encode(scene_beats, scene_release, photos, False, intervals, captions, wav, folder)
    wav.unlink()
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,codec_type,width,height,r_frame_rate:"
         "format=duration", "-of", "json", str(folder / "video.mp4")],
        check=True, capture_output=True,
    ).stdout)
    video = next(stream for stream in probe["streams"] if stream["codec_type"] == "video")
    audio = next(stream for stream in probe["streams"] if stream["codec_type"] == "audio")
    found = (video["width"], video["height"], video["r_frame_rate"], video["codec_name"], audio["codec_name"])
    duration = float(probe["format"]["duration"])
    exp_dims = (1920, 1080) if name == "rekishi" else (1080, 1920)
    exp_fps = "30/1" if name == "rekishi" else f"{short_fps()}/1"
    if found != (*exp_dims, exp_fps, "h264", "aac") or not SECONDS - 0.3 <= duration <= SECONDS + 0.3:
        raise RuntimeError(f"error: encode test ({name}): unexpected video {found} (expected {exp_fps}), {duration:.2f} s")
    if not (folder / "cover.jpg").is_file() and name != "rekishi":
        raise RuntimeError(f"error: encode test ({name}): missing cover.jpg")
    return f"encode test ({name}): OK ({exp_fps}), {duration:.2f} s, {(folder / 'video.mp4').stat().st_size // 1000} kB"


def main():
    story_s, pictures_s, out_s = sys.argv[1], sys.argv[2], sys.argv[3]
    workers = max(1, min(4, os.cpu_count() or 2))
    tasks = [(name, story_s, pictures_s, out_s) for name in ALL_STYLES]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for msg in pool.map(_encode_one, tasks):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
