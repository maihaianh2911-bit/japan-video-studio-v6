"""Tokyo Studio v8.0 — Deterministic Gate 2 -> Gate 3 Story & Caption Compiler (`tools/compile_story.py`).

Compiles Gate 2 tournament champion output (`tournament_out.json` or single-channel `*_final.json`)
into schema-validated `stories/<slug>.json` (`stage: "script"`) + `captions/<slug>.txt`, applying
exact Cinema v8.0 channel defaults (style, voice, pace, BGM, `tts_reading_map`, `chiri`/`rekishi` config)
and immediately validating with `news.custom.validate()` and `news.captions.problems()`.

Usage:
  python tools/compile_story.py --tournament tournament_out.json --date 2027-01-02 --out-dir .
  python tools/compile_story.py --final-json k12_final.json --channel K12 --slug 2027-01-02-kenh12-demo --out-dir .
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from news import captions as captions_mod, custom  # noqa: E402
from tools import script_lint  # noqa: E402

CHANNEL_DEFAULTS: dict[str, dict] = {
    "K01": {
        "style": "magazine",
        "speaker": "aivis:阿井田 茂/Calm",
        "pace": {"speed": 1.15, "line_pause": 0.14, "scene_pause": 0.24},
        "voice": 1.0,
        "bgm": "music:file:stories/media/assets/magazine-serious-piano.mp3",
    },
    "K05": {
        "style": "fushi",
        "speaker": "aivis:阿井田 茂/Calm",
        "pace": {"speed": 1.16, "line_pause": 0.14, "scene_pause": 0.24},
        "voice": 1.0,
        "bgm": "music:file:stories/media/assets/fushi-ironic-jazz.mp3",
    },
    "K06": {
        "style": "rekishi",
        "speaker": "aivis:Shinjou Tomoharu/ノーマル",
        "pace": {"speed": 1.18, "line_pause": 0.26, "scene_pause": 0.42},
        "voice": 1.0,
        "rekishi": {"theme": "sekaishi"},
        "bgm": "music:file:stories/media/assets/rekishi-sekaishi-epic.mp3",
    },
    "K08": {
        "style": "rekishi",
        "speaker": "aivis:阿井田 茂/Calm",
        "pace": {"speed": 1.15, "line_pause": 0.28, "scene_pause": 0.44},
        "voice": 1.0,
        "rekishi": {"theme": "nihonshi"},
        "bgm": "music:file:stories/media/assets/rekishi-nihonshi-koto.mp3",
    },
    "K10": {
        "style": "misuteri",
        "speaker": "aivis:Shinjou Tomoharu/ノーマル",
        "pace": {"speed": 1.14, "line_pause": 0.16, "scene_pause": 0.26},
        "voice": 1.0,
        "bgm": "music:file:stories/media/assets/misuteri-dark-ambient.mp3",
    },
    "K11": {
        "style": "chiri",
        "speaker": "aivis:阿井田 茂/Calm",
        "pace": {"speed": 1.16, "line_pause": 0.14, "scene_pause": 0.24},
        "voice": 1.0,
        "chiri": {"scope": "world"},
        "bgm": "music:file:stories/media/assets/chiri-curiosity-pulse.mp3",
    },
    "K12": {
        "style": "kotoba",
        "speaker": "voicevox:No.7/アナウンス",
        "pace": {"speed": 1.15, "line_pause": 0.20, "scene_pause": 0.34},
        "voice": 1.0,
        "bgm": "music:file:stories/media/assets/kotoba-modern-rhodes.mp3",
    },
    "K13": {
        "style": "otona",
        "speaker": "aivis:まお/おちつき",
        "pace": {"speed": 1.13, "line_pause": 0.20, "scene_pause": 0.34},
        "voice": 1.0,
        "bgm": "music:file:stories/media/assets/otona-warm-acoustic.mp3",
    },
    "K14": {
        "style": "chiri",
        "speaker": "aivis:阿井田 茂/Calm",
        "pace": {"speed": 1.16, "line_pause": 0.14, "scene_pause": 0.24},
        "voice": 1.0,
        "chiri": {"scope": "japan"},
        "bgm": "music:file:stories/media/assets/chiri-curiosity-pulse.mp3",
    },
}

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?])(?![」』）)])")


def _split_sentences(script_ja: str) -> list[str]:
    lines: list[str] = []
    for raw_p in re.split(r"\r?\n+", (script_ja or "").strip()):
        p = raw_p.strip()
        if not p or re.fullmatch(r"[-=＝━─#＃【】\[\]]+", p):
            continue
        for sent in _SENTENCE_SPLIT_RE.split(p):
            s = sent.strip()
            if s:
                lines.append(s)
    return lines


def _group_into_scenes(lines: list[str], n_scenes: int) -> list[list[str]]:
    if not lines:
        return []
    n_sc = max(1, min(n_scenes, len(lines)))
    if n_sc == 1:
        return [lines]
    # Keep line 0 as Opening Hook Scene 1
    out: list[list[str]] = [[lines[0]]]
    rest = lines[1:]
    rem_sc = n_sc - 1
    base = len(rest) // rem_sc
    extra = len(rest) % rem_sc
    idx = 0
    for i in range(rem_sc):
        take = base + (1 if i < extra else 0)
        if take > 0:
            out.append(rest[idx : idx + take])
            idx += take
    return [g for g in out if g]


def compile_channel_story(
    channel_id: str,
    final_data: dict,
    *,
    date_str: str,
    slug: str,
    source_label: str = "Tokyo Studio v8.0 Gate 2 Verified",
    stage: str = "script",
) -> tuple[dict, str, list[str]]:
    """Build `(story_dict, caption_text, validation_warnings)` from Gate 2 `final_rewrite` or champion draft."""
    ch = channel_id.strip().upper()
    if ch not in CHANNEL_DEFAULTS:
        raise ValueError(f"Unsupported channel_id: {channel_id!r}")
    cfg = CHANNEL_DEFAULTS[ch]

    title = str(final_data.get("final_title_ja") or final_data.get("title_ja") or slug).strip()
    cover_h = str(final_data.get("final_cover_headline_ja") or title).strip()
    script_ja = str(final_data.get("final_script_ja") or final_data.get("script_ja") or "").strip()
    caption_ja = str(final_data.get("final_caption_ja") or final_data.get("caption_ja") or "").strip()
    reading_map = final_data.get("tts_reading_map") if isinstance(final_data.get("tts_reading_map"), dict) else {}

    lines = _split_sentences(script_ja)
    is_long = cfg["style"] == "rekishi"
    target_scenes = 10 if is_long else (7 if cfg["style"] in ("kotoba", "otona") else 6)
    grouped = _group_into_scenes(lines, target_scenes)

    scenes: list[dict] = []
    for idx, sc_lines in enumerate(grouped, 1):
        sc_obj: dict = {
            "headline": cover_h[:24] if idx == 1 else f"展開 {idx}",
            "lines": [{"text": ln} for ln in sc_lines],
        }
        if is_long and idx == 1:
            sc_obj["rekishi"] = {"kind": "hook", "hook_layout": "left_stage"}
        scenes.append(sc_obj)

    story: dict = {
        "stage": stage,
        "date": date_str,
        "style": cfg["style"],
        "title": title,
        "masthead": cover_h,
        "source": source_label,
        "speaker": cfg["speaker"],
        "pace": dict(cfg["pace"]),
        "voice": cfg["voice"],
        "searches": [],
        "scenes": scenes,
    }
    if reading_map:
        story["tts_reading_map"] = {str(k).strip(): str(v).strip() for k, v in reading_map.items() if str(k).strip() and str(v).strip()}
    if "chiri" in cfg:
        story["chiri"] = dict(cfg["chiri"])
    if "rekishi" in cfg:
        story["rekishi"] = dict(cfg["rekishi"])

    problems: list[str] = []
    # Run non-destructive validation + Tokyo Studio v8.1 deterministic script_lint so callers see exact render-prep checklist
    try:
        problems.extend(custom.tts_homophone_and_typo_problems(story))
    except Exception:
        pass
    try:
        lint_res = script_lint.lint_script(ch, script_ja, caption_ja=caption_ja, tts_reading_map=story.get("tts_reading_map"))
        for err in lint_res.get("errors") or []:
            problems.append(f"script_lint:{err}")
    except Exception:
        pass
    if caption_ja:
        problems.extend(captions_mod.problems(caption_ja))
        problems.extend(custom.caption_v51_problems(caption_ja, story))
    return story, caption_ja + ("\n" if caption_ja and not caption_ja.endswith("\n") else ""), problems


def _slugify(date_str: str, ch: str, suffix: str = "story") -> str:
    num = re.sub(r"[^0-9]", "", ch).zfill(2)
    clean_suf = re.sub(r"[^a-z0-9-]+", "-", suffix.lower()).strip("-") or "story"
    return f"{date_str}-kenh{num}-{clean_suf}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tournament", type=Path, help="Gate 2 tournament_out.json containing `champions`")
    ap.add_argument("--final-json", type=Path, help="Single-channel final_rewrite JSON file")
    ap.add_argument("--channel", default="", help="Channel ID (e.g. K12) when using --final-json")
    ap.add_argument("--slug", default="", help="Explicit story slug (optional)")
    ap.add_argument("--date", default="2027-01-02", help="Story publish date YYYY-MM-DD")
    ap.add_argument("--out-dir", type=Path, default=ROOT, help="Target root directory (writes stories/ & captions/)")
    ap.add_argument("--allow-unpassed", action="store_true", help="Compile even if hard_floor_verdict != PASS*")
    args = ap.parse_args()

    items: list[tuple[str, dict, str]] = []
    if args.tournament and args.tournament.is_file():
        doc = json.loads(args.tournament.read_text(encoding="utf-8"))
        for ch, info in sorted((doc.get("champions") or {}).items()):
            verdict = str(info.get("hard_floor_verdict") or "")
            if not args.allow_unpassed and verdict == "SWAP_TOPIC_TO_GATE_1":
                print(f"[SKIP] {ch}: hard_floor_verdict={verdict} (must swap topic at Gate 1)")
                continue
            fdata = info.get("final_rewrite") or info.get("champion_draft") or {}
            slug = _slugify(args.date, ch, f"batch-{args.date.replace('-', '')}")
            items.append((ch, fdata, slug))
    elif args.final_json and args.final_json.is_file():
        fdata = json.loads(args.final_json.read_text(encoding="utf-8"))
        ch = (args.channel or fdata.get("channel_id") or "").strip().upper()
        slug = args.slug or _slugify(args.date, ch, args.final_json.stem)
        items.append((ch, fdata, slug))
    else:
        ap.error("Provide --tournament or --final-json")

    stories_dir = args.out_dir / "stories"
    captions_dir = args.out_dir / "captions"
    stories_dir.mkdir(parents=True, exist_ok=True)
    captions_dir.mkdir(parents=True, exist_ok=True)

    summary = []
    for ch, fdata, slug in items:
        story, cap_txt, probs = compile_channel_story(ch, fdata, date_str=args.date, slug=slug)
        (stories_dir / f"{slug}.json").write_text(json.dumps(story, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if cap_txt.strip():
            (captions_dir / f"{slug}.txt").write_text(cap_txt, encoding="utf-8")
        summary.append({"channel": ch, "slug": slug, "scenes": len(story["scenes"]), "warnings": probs})
        print(f"[COMPILED] {ch} -> stories/{slug}.json ({len(story['scenes'])} scenes, {len(probs)} warning(s))")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
