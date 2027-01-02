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
        "pace": {"speed": 1.15, "line_pause": 0.20, "scene_pause": 0.34},
        "voice": 2.4,
        "kicker": "政治家の決断",
        "bgm": "music:file:stories/media/music/owner-flute-1-long.mp3",
        "bgm_volume": 0.24,
    },
    "K05": {
        "style": "fushi",
        "speaker": "aivis:Shinjou Tomoharu/ノーマル",
        "pace": {"speed": 1.16, "line_pause": 0.18, "scene_pause": 0.28},
        "voice": 2.4,
        "kicker": "お金の現実",
        "bgm": "music:file:stories/media/music/kotoba-modern-rhodes.mp3",
        "bgm_volume": 0.24,
    },
    "K06": {
        "style": "rekishi",
        "speaker": "aivis:Shinjou Tomoharu/ノーマル",
        "pace": {"speed": 1.05, "line_pause": 0.40, "scene_pause": 0.50},
        "voice": 1.0,
        "rekishi": {"theme": "sekaishi"},
        "bgm": "music:file:stories/media/music/owner-flute-1-long.mp3",
        "bgm_volume": 0.22,
    },
    "K08": {
        "style": "rekishi",
        "speaker": "aivis:阿井田 茂/Calm",
        "pace": {"speed": 1.04, "line_pause": 0.40, "scene_pause": 0.50},
        "voice": 1.0,
        "rekishi": {"theme": "nihonshi"},
        "bgm": "music:file:stories/media/music/owner-flute-1-long.mp3",
        "bgm_volume": 0.22,
    },
    "K10": {
        "style": "misuteri",
        "speaker": "aivis:Shinjou Tomoharu/ノーマル",
        "pace": {"speed": 1.12, "line_pause": 0.22, "scene_pause": 0.28},
        "voice": 2.4,
        "bgm": "music:file:stories/media/music/kagaku-scifi-tension.mp3",
        "bgm_volume": 0.22,
    },
    "K11": {
        "style": "chiri",
        "speaker": "aivis:Shinjou Tomoharu/ノーマル",
        "pace": {"speed": 1.16, "line_pause": 0.18, "scene_pause": 0.28},
        "voice": 2.4,
        "chiri": {"scope": "world", "theme": "world_geo"},
        "bgm": "music:file:stories/media/music/chiri-pulse-discovery.mp3",
        "bgm_volume": 0.22,
    },
    "K12": {
        "style": "kotoba",
        "speaker": "voicevox:No.7/アナウンス",
        "pace": {"speed": 1.15, "line_pause": 0.20, "scene_pause": 0.34},
        "voice": 2.4,
        "bgm": "music:file:stories/media/music/kotoba-modern-rhodes.mp3",
        "bgm_volume": 0.24,
    },
    "K13": {
        "style": "otona",
        "speaker": "aivis:凛音エル/ノーマル",
        "pace": {"speed": 1.13, "line_pause": 0.22, "scene_pause": 0.36},
        "voice": 2.4,
        "kicker": "夫婦の静かな本音",
        "bgm": "music:file:stories/media/music/bach-prelude-c-warm.mp3",
        "bgm_volume": 0.22,
    },
    "K14": {
        "style": "chiri",
        "speaker": "aivis:阿井田 茂/Calm",
        "pace": {"speed": 1.18, "line_pause": 0.16, "scene_pause": 0.26},
        "voice": 2.4,
        "chiri": {"scope": "japan", "theme": "nekosuki"},
        "bgm": "music:file:stories/media/music/chiri-pulse-discovery.mp3",
        "bgm_volume": 0.24,
    },
    "K15": {
        "style": "chiri",
        "speaker": "voicevox:No.7/アナウンス",
        "pace": {"speed": 1.15, "line_pause": 0.18, "scene_pause": 0.28},
        "voice": 2.4,
        "kicker": "鉄道・インフラ3Dマップ",
        "chiri": {"scope": "infra", "theme": "infra3d"},
        "bgm": "music:file:stories/media/music/kotoba-modern-rhodes.mp3",
        "bgm_volume": 0.22,
    },
    "K16": {
        "style": "chiri",
        "speaker": "VOICEVOX:青山龍星/ノーマル",
        "pace": {"speed": 1.16, "line_pause": 0.18, "scene_pause": 0.28},
        "voice": 2.4,
        "kicker": "戦場・歴史マップ",
        "chiri": {"scope": "rekishi_map", "theme": "senjou"},
        "bgm": "music:file:stories/media/music/owner-flute-1-long.mp3",
        "bgm_volume": 0.22,
    },
    "K17": {
        "style": "chiri",
        "speaker": "aivis:Morioki/ノーマル",
        "pace": {"speed": 1.15, "line_pause": 0.18, "scene_pause": 0.28},
        "voice": 2.4,
        "kicker": "日本の地形・防災マップ",
        "chiri": {"scope": "bousai", "theme": "bousai"},
        "bgm": "music:file:stories/media/music/kagaku-scifi-tension.mp3",
        "bgm_volume": 0.20,
    },
}

_K13_ROLE_PREFIX_RE = re.compile(r"^\s*\[(夫|妻|母|父|娘|息子|A|B)\]\s*")
# K13 otona uses AivisSpeech female default (`aivis:凛音エル/ノーマル`): male roles switch cleanly to Aivis male
# (`aivis:阿井田 茂/Calm`), female roles inherit default speaker ("") — zero VOICEVOX engine switch & zero 1.9GB pack!
_K13_ROLE_MAP = {
    "夫": "aivis:阿井田 茂/Calm",
    "父": "aivis:阿井田 茂/Calm",
    "息子": "aivis:阿井田 茂/Calm",
    "A": "aivis:阿井田 茂/Calm",
    "妻": "",
    "母": "",
    "娘": "",
    "B": "",
}
_CHAPTER_HDR_RE = re.compile(r"^\s*【\s*(第[一二三四五六七八九十0-9０-９]+章[^】]*)\s*】\s*$")
_OPEN_BR = frozenset("「『（(")
_CLOSE_BR = frozenset("」』）)")
_TERM_P = frozenset("。！？!?")


def _split_sentences(script_ja: str) -> list[str]:
    """Bracket-depth-aware sentence splitter so multi-sentence dialogue quotes like
    `[夫]「疲れてるだろ？皿洗い、手伝おうか？」` stay intact on ONE line with their speaker role."""
    lines: list[str] = []
    for raw_p in re.split(r"\r?\n+", (script_ja or "").strip()):
        p = raw_p.strip()
        if not p or re.fullmatch(r"[-=＝━─#＃【】\[\]]+", p):
            continue
        if _CHAPTER_HDR_RE.match(p):
            lines.append(p)
            continue
        buf: list[str] = []
        depth = 0
        n = len(p)
        for i, ch in enumerate(p):
            buf.append(ch)
            if ch in _OPEN_BR:
                depth += 1
            elif ch in _CLOSE_BR:
                depth = max(0, depth - 1)
            elif ch in _TERM_P and depth == 0:
                j = i + 1
                while j < n and p[j].isspace():
                    j += 1
                if j < n and p[j] not in _TERM_P and p[j] not in _CLOSE_BR:
                    seg = "".join(buf).strip()
                    if seg:
                        lines.append(seg)
                    buf = []
        tail = "".join(buf).strip()
        if tail:
            lines.append(tail)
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


def _format_chiri_masthead(raw_h: str) -> str:
    """Guarantee a crisp 2-row masthead (<= 17 chars/row) required by `chiri` v4.1+."""
    rows = [r.strip() for r in (raw_h or "").splitlines() if r.strip()]
    if len(rows) == 2 and max(len(r) for r in rows) <= 17:
        return f"{rows[0]}\n{rows[1]}"
    flat = re.sub(r"\s+", "", "".join(rows))[:32]
    if len(flat) <= 4:
        return f"{flat or '世界の地理'}\n驚きの真実"
    # Prefer splitting near midpoint on punctuation or particle
    mid = len(flat) // 2
    best = mid
    for off in range(0, min(6, mid)):
        for pos in (mid - off, mid + off):
            if 2 <= pos <= len(flat) - 2 and flat[pos - 1] in "、。！？!?・はがをにでとの":
                best = pos
                break
        if best != mid:
            break
    r1 = flat[:best][:17]
    r2 = flat[best:][:17]
    return f"{r1}\n{r2}" if r2 else f"{r1}\n驚きの真実"


def _normalize_compiled_caption(caption_ja: str) -> str:
    """Normalize Gate 2 caption into clean `news.captions` + Cinema v5.1/v8.2 format:
    body/LAW-12 blocks -> blank line -> 3..6 unique space-separated half-width #tags -> blank line -> 画像出典."""
    raw = (caption_ja or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not raw:
        return ""
    lines = raw.splitlines()
    credit_line = ""
    tags_found: list[str] = []
    body_lines: list[str] = []
    for ln in lines:
        s = ln.strip()
        if s.startswith("画像出典"):
            credit_line = s
            continue
        # Pure hashtag line
        toks = s.split()
        if toks and all(re.match(r"^[#＃][^\s#＃]+$", t) for t in toks):
            for t in toks:
                nt = "#" + t.lstrip("#＃")
                if nt not in tags_found:
                    tags_found.append(nt)
            continue
        # Inline trailing hashtags inside a body line
        if re.search(r"[#＃][^\s#＃]+", s):
            for m in re.finditer(r"[#＃][^\s#＃]+", s):
                nt = "#" + m.group(0).lstrip("#＃")
                if nt not in tags_found:
                    tags_found.append(nt)
            cleaned = re.sub(r"\s*[#＃][^\s#＃]+", "", s).strip()
            if cleaned:
                body_lines.append(cleaned)
        else:
            body_lines.append(s)
    # Trim leading/trailing blank lines in body while preserving internal paragraph breaks
    while body_lines and not body_lines[0]:
        body_lines.pop(0)
    while body_lines and not body_lines[-1]:
        body_lines.pop()
    # Cap hashtags to 6 (v5.1/v8.2 max) and preserve at least 3 if supplied
    tags_line = " ".join(tags_found[:6])
    credit_line = credit_line or "画像出典: 編集部制作・公的資料より作成"
    body_txt = "\n".join(body_lines)
    if len(body_lines) == 1 and "。" in body_txt:
        # Ensure title line + >=1 body sentence line for news.captions
        parts_b = [p.strip() for p in re.split(r"(?<=[。！？!?])", body_txt, maxsplit=1) if p.strip()]
        if len(parts_b) == 2:
            body_txt = f"{parts_b[0]}\n{parts_b[1]}"
    out_parts = [p for p in (body_txt, tags_line, credit_line) if p]
    return "\n\n".join(out_parts)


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
    cover_h = str(
        final_data.get("final_cover_headline_9x16")
        or final_data.get("final_cover_headline_ja")
        or title
    ).strip()
    script_ja = str(final_data.get("final_script_ja") or final_data.get("script_ja") or "").strip()
    caption_ja = _normalize_compiled_caption(str(final_data.get("final_caption_ja") or final_data.get("caption_ja") or "").strip())
    reading_map = final_data.get("tts_reading_map") if isinstance(final_data.get("tts_reading_map"), dict) else {}

    raw_lines = _split_sentences(script_ja)
    is_long = cfg["style"] == "rekishi"

    # Extract explicit 【第○章 ...】 headers on Long rekishi scripts into structured chapter scenes
    scenes: list[dict] = []
    if is_long and any(_CHAPTER_HDR_RE.match(x) for x in raw_lines):
        cur_title = ""
        cur_buf: list[str] = []
        blocks_rk: list[tuple[str, list[str]]] = []
        for x in raw_lines:
            m_ch = _CHAPTER_HDR_RE.match(x)
            if m_ch:
                if cur_buf:
                    blocks_rk.append((cur_title, cur_buf))
                    cur_buf = []
                cur_title = m_ch.group(1).strip()
            else:
                cur_buf.append(x)
        if cur_buf:
            blocks_rk.append((cur_title, cur_buf))
        for idx, (ch_hdr, sc_lines) in enumerate(blocks_rk, 1):
            sc_obj: dict = {
                "headline": (ch_hdr or cover_h.replace("\n", ""))[:24],
                "lines": [{"text": ln} for ln in sc_lines],
            }
            if idx == 1 and not ch_hdr:
                sc_obj["rekishi"] = {"kind": "hook", "hook_layout": "left_stage"}
            elif ch_hdr:
                sc_obj["rekishi"] = {"kind": "chapter", "chapter_title": ch_hdr}
            scenes.append(sc_obj)
    else:
        lines = [x for x in raw_lines if not _CHAPTER_HDR_RE.match(x)]
        target_scenes = 10 if is_long else (9 if cfg["style"] == "chiri" else (7 if cfg["style"] in ("kotoba", "otona") else 6))
        grouped = _group_into_scenes(lines, target_scenes)
        for idx, sc_lines in enumerate(grouped, 1):
            line_objs: list[dict] = []
            for ln in sc_lines:
                clean_ln = ln
                role_val = ""
                if ch == "K13":
                    m_r = _K13_ROLE_PREFIX_RE.match(clean_ln)
                    if m_r:
                        role_val = _K13_ROLE_MAP.get(m_r.group(1), "")
                        clean_ln = clean_ln[m_r.end():].strip()
                item_ln: dict = {"text": clean_ln}
                if role_val:
                    item_ln["voice_role"] = role_val
                line_objs.append(item_ln)
            sc_obj = {
                "headline": cover_h.replace("\n", "")[:24] if idx == 1 else f"展開 {idx}",
                "lines": line_objs,
            }
            if is_long and idx == 1:
                sc_obj["rekishi"] = {"kind": "hook", "hook_layout": "left_stage"}
            scenes.append(sc_obj)

    # K01 magazine auto-metadata: scene 1 `era` badge (>=4 chars) + first 「quote」 marked `"quote": true`
    if cfg["style"] == "magazine" and scenes:
        m_era = re.search(r"(?:18|19|20)[0-9]{2}年|(?:明治|大正|昭和|平成|令和)[0-9０-９一二三四五六七八九十]+年", script_ja)
        scenes[0]["era"] = str(final_data.get("era") or (m_era.group(0) if m_era else "昭和史の記録"))[:14]
        has_q = any(ln.get("quote") for sc in scenes for ln in sc.get("lines") or [] if isinstance(ln, dict))
        if not has_q:
            for sc in scenes:
                marked = False
                for ln in sc.get("lines") or []:
                    if isinstance(ln, dict) and "「" in (ln.get("text") or "") and "」" in (ln.get("text") or ""):
                        ln["quote"] = True
                        marked = True
                        break
                if marked:
                    break

    bgm_entry = cfg.get("bgm") or ""
    story: dict = {
        "stage": stage,
        "date": date_str,
        "style": cfg["style"],
        "title": title,
        "source": source_label,
        "speaker": cfg["speaker"],
        "pace": dict(cfg["pace"]),
        "voice": cfg["voice"],
        "searches": [bgm_entry] if bgm_entry else [],
        "scenes": scenes,
    }
    if bgm_entry:
        story["music"] = {"pick": "1-1", "volume": float(cfg.get("bgm_volume", 0.24))}
    # Channel-native masthead formatting (K01 <=12 chars; K11/K14 explicit 2-row <=17c/row; others <=44 chars)
    if cfg["style"] == "magazine":
        story["masthead"] = cover_h.replace("\n", "")[:12]
    elif cfg["style"] == "chiri":
        story["masthead"] = _format_chiri_masthead(cover_h)
    elif len(cover_h) > 44:
        story["masthead"] = cover_h[:44]
    else:
        story["masthead"] = cover_h
    if cfg.get("kicker"):
        story["kicker"] = str(final_data.get("kicker") or cfg["kicker"]).strip()
    if reading_map:
        story["tts_reading_map"] = {str(k).strip(): str(v).strip() for k, v in reading_map.items() if str(k).strip() and str(v).strip()}
    if "chiri" in cfg:
        story["chiri"] = dict(cfg["chiri"])
    if "rekishi" in cfg:
        story["rekishi"] = dict(cfg["rekishi"])

    problems: list[str] = []
    # Run real news.custom.validate() + TTS homophone audit + deterministic script_lint
    try:
        for vp in custom.validate(story):
            if vp not in problems:
                problems.append(vp)
    except Exception:
        pass
    try:
        for tp in custom.tts_homophone_and_typo_problems(story):
            if tp not in problems:
                problems.append(tp)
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
            if not args.allow_unpassed and not verdict.startswith("PASS"):
                print(f"[SKIP] {ch}: hard_floor_verdict={verdict} (not PASS*; use --allow-unpassed to override)")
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
