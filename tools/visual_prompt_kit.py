"""Tokyo Studio v8.1 — 9-Channel Visual Prompt Compiler, Consistency Lock & Gate 3 Safety Auditor.

Grounded in `data/visual_prompt_bible.json`, `docs/CALIBRATION-MEMORY.json`, and the live
layout/safe-zone geometry of `news/render.py`, `news/fushi.py`, `news/misuteri.py`,
`news/kotoba.py`, `news/chiri.py`, and `news/rekishi.py`.

Exports (imported by `tools/jp_panel_kit.py` and tested by `tools/tokyo_studio_test.py`):
  - `load_visual_bible(path=None) -> dict`
  - `get_channel_visual_spec(channel_id: str) -> dict`
  - `build_character_sheet(channel_id: str, characters: list[dict], setting_en: str = "") -> str`
  - `compile_shot_prompt(channel_id: str, shot_action_en: str, *, shot_index: int = 0,
        is_cover: bool = False, character_sheet: str = "", mouth_avoid: bool = False) -> dict`
  - `compile_story_shotlist(story: dict, channel_id: str = "") -> list[dict]`
  - `format_gate3_visual_rules(channel_id: str) -> str`
  - `audit_prompt_safety(channel_id: str, prompt_text: str) -> list[str]`

CLI usage:
  python tools/visual_prompt_kit.py show --channel K13
  python tools/visual_prompt_kit.py compile-story --story stories/foo.json --out prompts.json
  python tools/visual_prompt_kit.py audit-prompt --channel K10 --prompt "..."
  python tools/visual_prompt_kit.py gate3-rules --channel K13
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BIBLE_PATH = ROOT / "data" / "visual_prompt_bible.json"
VALID_CHANNELS = ("K01", "K05", "K10", "K11", "K12", "K13", "K14", "K08", "K06")

_NEGATION_WINDOW_RE = re.compile(
    r"(?:\b(?:no|not|never|zero|without|avoid|avoiding|ban|banned|forbid|forbidden|don't|do\s+not|excluding|free\s+of)\b"
    r"|なし|禁止|厳禁|避け|入れない|不要)",
    re.IGNORECASE,
)

_INLINE_NEG_SPLIT_RE = re.compile(
    r"(?im)(?:^|[\n;|.]\s*|\s+)(?:negative(?:\s+prompt|\s+shield)?)\s*[:=]"
    r"|(?:^|[\n;|.]\s*)forbidden\s*[:=]|\s--no\s+"
)

_HAS_INLINE_SHIELD_RE = re.compile(
    r"(?:\b(?:no\s+(?:text|watermark|watermarks|garbled|kanji|logos?|extra\s+fingers|ai[- ]generated|western|terracotta|front[- ]facing|subtitles?)"
    r"|zero\s+(?:text|watermarks?|synthetic|ai|subtitles?)"
    r"|without\s+(?:text|watermarks?|subtitles?|garbled)"
    r"|negative\s+prompt|--no)\b"
    r"|文字なし|透かしなし|文字入れ禁止|禁止)",
    re.IGNORECASE,
)

_TEXT_IN_IMAGE_RE = re.compile(
    r"(?:\b(?:add|render|write|draw|include|put|display|overlay|burn(?:ed)?[- ]in|with)\s+"
    r"(?:bold\s+|large\s+|japanese\s+|kanji\s+|big\s+|glowing\s+)?"
    r"(?:text|subtitle|subtitles|caption|captions|title|headline|typography|kanji|speech\s+bubble|dialogue\s+bubble|speech\s+balloon|text\s+overlay|banner\s+text|logo|watermark)\b"
    r"|\b(?:text|sign|banner|poster|screen|board|words?)\s+(?:saying|reading)\b"
    r"|\b(?:text\s+overlay\w*|subtitle\s+overlay\w*|caption\s+overlay\w*|speech\s+bubble\w*|dialogue\s+bubble\w*"
    r"|speech\s+balloon\w*|title\s+text|banner\s+text|headline\s+text|burned[- ]in\s+(?:subtitle\w*|text|caption\w*)"
    r"|readable\s+(?:kanji|japanese\s+text|text)|glowing\s+kanji|kanji\s+overlay\w*|text\s+subtitle)\b"
    r"|文字を入れ|字幕を入れ|テロップを入れ|吹き出しセリフ|タイトル文字を描)",
    re.IGNORECASE,
)

_AI_GEN_ARCHIVAL_VIOLATION_RE = re.compile(
    r"(?:\b(?:ai[- ]generated|generate\s+(?:an?\s+)?(?:image|portrait|face|photo|illustration|scene|painting)"
    r"|photorealistic\s+(?:render|ai|portrait|face)|hyperrealistic|midjourney|stable\s+diffusion"
    r"|dall[- ]?e|flux\s+pro|nano\s+banana|octane\s+render|unreal\s+engine|3d\s+render"
    r"|digital\s+(?:painting|illustration|art)|anime\s+style|concept\s+art|cgi\s+portrait|synthetic\s+(?:face|portrait|art))\b"
    r"|AI生成|AIで描|イラスト生成|リアルな顔をAI)",
    re.IGNORECASE,
)

_PORTRAIT_OR_PERSON_RE = re.compile(
    r"(?:\b(?:close[- ]up\s+(?:face|portrait)|portrait\s+of|face\s+of|headshot|politician|prime\s+minister|samurai|soldier|commander|leader|emperor)\b"
    r"|肖像|顔アップ|政治家|首相|武将)",
    re.IGNORECASE,
)

_ARCHIVAL_GROUNDING_RE = re.compile(
    r"(?:\b(?:archival|real\s+photo(?:graph)?|historical\s+photo(?:graph)?|press\s+photo(?:graph)?|public[- ]domain"
    r"|wikimedia|ndl|nara|bundesarchiv|library\s+of\s+congress|imperial\s+war\s+museum|museum"
    r"|ukiyo[- ]e|woodblock|albumen|folding\s+screen|byobu|primary[- ]source|documentary\s+photograph)\b"
    r"|資料写真|古写真|実写|一次資料|浮世絵|屏風絵|報道写真)",
    re.IGNORECASE,
)

_JAPANESE_INTERIOR_CUE_RE = re.compile(
    r"(?:\b(?:japanese|japan|tokyo|kyoto|osaka|tatami|shoji|genkan|fusuma|ldk|washitsu|engawa|kotatsu"
    r"|yunomi|hojicha|matcha|miso|chopsticks|hashi|shinkansen|futon|bento|konbini|izakaya|torii|sakura"
    r"|showa|heisei|ozu|kore[- ]eda)\b"
    r"|日本|東京|和室|玄関|畳|障子|襖|食卓|湯呑|味噌汁|箸|団地|アパート|マンション)",
    re.IGNORECASE,
)

_WESTERN_INTERIOR_DRIFT_RE = re.compile(
    r"(?:\b(?:granite\s+(?:kitchen\s+)?island|kitchen\s+island|brick\s+fireplace|left[- ]hand[- ]drive"
    r"|american\s+suburb\w*|western\s+(?:kitchen|house|home)|thanksgiving|double[- ]door\s+(?:fridge|refrigerator)|shoes\s+indoors)\b"
    r"|欧米キッチン|欧米風キッチン|左ハンドル|土足)",
    re.IGNORECASE,
)

_K13_DIALOGUE_RE = re.compile(
    r"(?:\b(?:dialogue|speaking|talking|conversation|arguing|argument|whispering|asking|replying|answering|saying|chatting|husband\s+and\s+wife|married\s+couple)\b"
    r"|会話|セリフ|言い合|夫婦|「|『)",
    re.IGNORECASE,
)

_K13_MOUTH_AVOID_RE = re.compile(
    r"(?:\b(?:over[- ]the[- ]shoulder|ots|from\s+behind|back\s+view|rear\s+(?:three[- ]quarter\s+)?view"
    r"|silhouette|side[- ]profile|looking\s+away|averted"
    r"|mouth\s+(?:hidden|obscured|out\s+of\s+frame|concealed|completely\s+out\s+of\s+frame)"
    r"|no\s+(?:visible\s+)?(?:front[- ]facing\s+)?(?:talking\s+)?(?:mouth|lips)"
    r"|hands?\s+(?:washing|holding|pausing|on|pouring|resting|close[- ]up)"
    r"|close[- ]up\s+of\s+(?:weathered\s+)?(?:japanese\s+)?(?:hands?|teacup|tea\s+cup|yunomi|dish|teapot|key|chopsticks)"
    r"|detail\s+shot\s+of\s+(?:a\s+)?(?:hand|hands|teacup|teapot|dish|key)"
    r"|rising\s+steam|tea\s+steam|steam\s+curling|pillow\s+shot)\b"
    r"|肩越し|後ろ姿|手元|湯気|シルエット|横顔|口元回避)",
    re.IGNORECASE,
)

_K13_FRONT_MOUTH_RE = re.compile(
    r"(?:\b(?:front[- ]facing\s+(?:close[- ]up|portrait|face|mouth|lips)|talking\s+(?:directly\s+)?to\s+camera"
    r"|looking\s+(?:directly\s+)?at\s+camera\s+(?:speaking|talking|smiling)|open\s+mouth|lips\s+moving"
    r"|mouth\s+close[- ]up|staring\s+into\s+camera)\b"
    r"|正面.{0,8}口元|カメラ目線.{0,8}話)",
    re.IGNORECASE,
)

_K13_DARK_GLOOM_RE = re.compile(
    r"(?:\b(?:pitch[- ]?black|murky\s+dark|gloomy\s+dark|dark\s+depressing|horror\s+shadow\w*|underexposed|low[- ]key\s+noir|dim\s+dark\s+room)\b"
    r"|真っ暗|陰鬱|暗室)",
    re.IGNORECASE,
)

_K10_ANACHRONISM_RE = re.compile(
    r"(?:\b(?:terracotta\s+warrior\w*|terracotta\s+army|bingmayong|qin\s+dynasty"
    r"|chinese\s+(?:pagoda|temple|dragon|tomb|emperor)|egyptian\s+pyramid\w*|alien\s+laser\w*|sci[- ]fi\s+portal\w*)\b"
    r"|兵馬俑|中華建築)",
    re.IGNORECASE,
)

_K10_CRUSHED_DARK_RE = re.compile(
    r"(?:\b(?:pitch[- ]?black|completely\s+dark|totally\s+dark|crushed\s+black|crushed\s+shadows|almost\s+black)\b"
    r"|真っ黒|黒潰れ)",
    re.IGNORECASE,
)

_K05_DRIFT_RE = re.compile(
    r"(?:\b(?:photorealistic|3d\s+pixar|unreal\s+engine|us\s+dollar\w*|dollar\s+bills?|dollar\s+sign|wall\s+street|white\s+text\s+on\s+white)\b"
    r"|ドル紙幣|白背景に白文字)",
    re.IGNORECASE,
)

_MAP_AI_FAKE_RE = re.compile(
    r"(?:\b(?:generate\s+(?:a\s+)?(?:world\s+|japan\s+)?map|ai[- ]generated\s+map|draw\s+(?:a\s+)?map\s+with\s+labels|fantasy\s+map|illustrated\s+cartography)\b"
    r"|地図をAIで生成)",
    re.IGNORECASE,
)

_K11_DOMESTIC_LEAK_RE = re.compile(r"(?:あなたの県では|47都道府県|都道府県ランキング)")

_K12_FABLE_RE = re.compile(
    r"(?:\b(?:talking\s+cat|little\s+sheep|animal\s+fable|fairytale\s+bakery)\b"
    r"|一匹の子羊|ある街のパン屋|昔あるところに|むかしむかし)",
    re.IGNORECASE,
)


def normalize_channel_id(raw: Any) -> str:
    """Normalize channel identifier (e.g. 'k13', '13', 'kenh13', '2027-01-02-kenh13-slug') to 'K13'."""
    s = str(raw or "").strip().upper()
    if s in VALID_CHANNELS:
        return s
    if s.isdigit():
        cand = f"K{int(s):02d}"
        if cand in VALID_CHANNELS:
            return cand
    m = re.search(r"(?:^|[^A-Z0-9])(?:K|KENH)0?(\d{1,2})(?:$|[^A-Z0-9])", s)
    if m:
        cand = f"K{int(m.group(1)):02d}"
        if cand in VALID_CHANNELS:
            return cand
    return ""


def infer_channel_from_story(story: dict[str, Any]) -> str:
    """Infer one of the 9 channel IDs from a `stories/<slug>.json` dict."""
    for probe in (story.get("channel_id"), story.get("channel"), story.get("slug")):
        norm = normalize_channel_id(probe)
        if norm:
            return norm
    style = str(story.get("style") or "").strip().lower()
    if style == "magazine":
        return "K01"
    if style == "fushi":
        return "K05"
    if style == "misuteri":
        return "K10"
    if style == "kotoba":
        return "K12"
    if style == "otona":
        return "K13"
    if style == "chiri":
        chiri_cfg = story.get("chiri") if isinstance(story.get("chiri"), dict) else {}
        scope = str(chiri_cfg.get("scope") or story.get("scope") or "japan").strip().lower()
        return "K11" if scope == "world" else "K14"
    if style == "rekishi":
        rk_cfg = story.get("rekishi") if isinstance(story.get("rekishi"), dict) else {}
        theme = str(rk_cfg.get("theme") or story.get("theme") or "nihonshi").strip().lower()
        return "K06" if theme == "sekaishi" else "K08"
    return ""


def load_visual_bible(path: str | Path | None = None) -> dict[str, Any]:
    """Load `data/visual_prompt_bible.json` (or custom path) and validate channel structure."""
    target = Path(path) if path else DEFAULT_BIBLE_PATH
    if not target.is_file():
        raise FileNotFoundError(f"Visual prompt bible not found: {target}")
    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("channels"), dict):
        raise ValueError(f"Invalid visual prompt bible structure in {target}")
    return data


def get_channel_visual_spec(
    channel_id: str,
    *,
    bible: dict[str, Any] | None = None,
    path: str | Path | None = None,
) -> dict[str, Any]:
    """Return the complete visual specification dict for one of the 9 channels."""
    ch = normalize_channel_id(channel_id)
    loaded = bible if bible is not None else load_visual_bible(path)
    channels = loaded.get("channels") or {}
    if not ch or ch not in channels:
        raise ValueError(f"Unknown channel_id: {channel_id!r} (valid: {', '.join(VALID_CHANNELS)})")
    spec = dict(channels[ch])
    spec["channel_id"] = ch
    return spec


def _format_safe_zone_note(spec: dict[str, Any], *, is_cover: bool = False) -> str:
    """Build a crisp, exact pixel safe-zone directive grounded in the channel's renderer geometry."""
    ch = spec["channel_id"]
    sz = spec.get("safe_zones") or {}
    rail_x = sz.get("tiktok_right_rail_x", 920)
    focus = sz.get("subject_focus_zone") or {}
    fx = focus.get("x", [140, 880])
    fy = focus.get("y", [260, 1120])

    if ch in ("K08", "K06"):
        if is_cover:
            cz = sz.get("cover_9x16_portrait_zone") or {}
            return (
                f"9:16 vertical cover_9x16.png (1080x1920); human portrait in y=0..1360 with eyes in y=220..620; "
                f"top emblem y=132, kicker pill y={cz.get('kicker_y', 1096)}, hero title y={cz.get('hero_title_y', 1316)}, "
                f"TikTok right rail x>={rail_x}"
            )
        sub = sz.get("subtitle_band") or {}
        sub_y = sub.get("y", [830, 1054])
        tb = sz.get("title_band") or {}
        st = tb.get("top_right_stamp") or {"x": [1480, 1864], "y": [40, 120]}
        return (
            f"16:9 widescreen (1920x1080); keep faces/subjects in x={fx[0]}..{fx[1]}, y={fy[0]}..{fy[1]} "
            f"above Furigana subtitle bar y={sub_y[0]}..{sub_y[1]} and clear of top-right chrono stamp "
            f"x={st['x'][0]}..{st['x'][1]}, y={st['y'][0]}..{st['y'][1]}"
        )

    if ch == "K05":
        if is_cover:
            cb = sz.get("cover_art_box") or {}
            cx = cb.get("x", [84, 996])
            cy = cb.get("y", [774, 1638])
            csize = cb.get("size", [912, 864])
            return (
                f"9:16 white cover (1080x1920); top black/crimson title y=200..752; framed cover art box "
                f"{csize[0]}x{csize[1]} at x={cx[0]}..{cx[1]}, y={cy[0]}..{cy[1]}; TikTok right rail x>={rail_x}; "
                f"center hero ironic motif inside inner 80% square-safe zone"
            )
        tb = sz.get("title_band") or {}
        sub = sz.get("subtitle_band") or {}
        return (
            f"9:16 (1080x1920); law banner y_center={tb.get('y_center', 215)} (y=144..300); subtitle band "
            f"y_center={sub.get('y_center', 1325)} (y=1210..1456); TikTok right rail x>={rail_x}; "
            f"keep faces/props in x={fx[0]}..{fx[1]}, y={fy[0]}..{fy[1]}"
        )

    if ch == "K10":
        tb = sz.get("title_band") or {}
        sub = sz.get("subtitle_band") or {}
        cover_y = focus.get("cover_clear_y", [240, 700])
        if is_cover:
            return (
                f"9:16 (1080x1920); Scene-0 crimson title + ruby y=760..910 (band y={tb.get('y', [710, 960])[0]}..{tb.get('y', [710, 960])[1]}); "
                f"subtitle band y=1250..1345; TikTok right rail x>={rail_x}; frame primary mystery subject in "
                f"x={fx[0]}..{fx[1]}, y={cover_y[0]}..{cover_y[1]}"
            )
        return (
            f"9:16 (1080x1920); subtitle band y=1250..1345 (y_center={sub.get('y_center', 1286)}, max y=1454); "
            f"TikTok right rail x>={rail_x}; keep relic/subject in x={fx[0]}..{fx[1]}, y={fy[0]}..{fy[1]}"
        )

    if ch == "K12":
        sub = sz.get("subtitle_band") or {}
        return (
            f"9:16 (1080x1920); face-clear lower subtitle band y=1120..1440 (y_center={sub.get('y_center', 1280)}); "
            f"TikTok right rail x>={rail_x}; keep character eyes/faces strictly in x={fx[0]}..{fx[1]}, y={fy[0]}..{fy[1]}"
        )

    if ch == "K13":
        sub = sz.get("subtitle_band") or {}
        return (
            f"9:16 (1080x1920); Scene-0 Washi top card y=194..370; glass subtitle card y_center={sub.get('y_center_body', 1384)} "
            f"(closing y_center={sub.get('y_center_closing', 1228)} above Washi pill y=1374..1438); "
            f"TikTok right rail x>={rail_x}; keep subjects/hands in x={fx[0]}..{fx[1]}, y={fy[0]}..{fy[1]}"
        )

    if ch == "K01":
        ps = sz.get("photo_stage") or {}
        sub = sz.get("subtitle_band") or {}
        return (
            f"9:16 (1080x1920); upper archival photo stage y=0..{ps.get('y', [0, 1120])[1]}; top-left crimson kicker (48,190); "
            f"warm paper subtitle band y=1200..1480 (y_center={sub.get('y_center', 1336)}); TikTok right rail x>={rail_x}; "
            f"keep historical face/eyes in x={fx[0]}..{fx[1]}, y={fy[0]}..{fy[1]}"
        )

    if ch in ("K11", "K14"):
        card = sz.get("inset_photo_card") or {}
        ls = card.get("landscape_size", [724, 520])
        return (
            f"9:16 (1080x1920); 2-row top headline y=190..355 + turn ribbon y=402; inset photo card "
            f"{ls[0]}x{ls[1]} centered at (540,{card.get('y_center', 836)}); subtitle band y=1140..1435 (credit y=1418); "
            f"TikTok right rail x>={rail_x}; keep active map/card subject in x={fx[0]}..{fx[1]}, y={fy[0]}..{fy[1]}"
        )

    return f"Keep subject inside x={fx[0]}..{fx[1]}, y={fy[0]}..{fy[1]}; TikTok right rail x>={rail_x}"


def build_character_sheet(
    channel_id: str,
    characters: list[dict[str, Any]],
    setting_en: str = "",
    *,
    bible: dict[str, Any] | None = None,
) -> str:
    """Build a deterministic verbatim character/wardrobe/interior consistency lock string across shots."""
    spec = get_channel_visual_spec(channel_id, bible=bible)
    ch = spec["channel_id"]
    tpl = spec.get("character_consistency_template") or {}

    parts: list[str] = []
    if characters:
        for idx, char in enumerate(characters, 1):
            if not isinstance(char, dict):
                txt = str(char).strip()
                if txt:
                    parts.append(f"Character {idx}: {txt}")
                continue
            label = str(
                char.get("role") or char.get("name") or char.get("label") or f"Character {idx}"
            ).strip()
            details: list[str] = []
            age_gender = " ".join(
                str(v).strip() for v in (char.get("age"), char.get("gender")) if v is not None and str(v).strip()
            )
            if age_gender:
                details.append(age_gender)
            for key in ("anchor", "appearance", "face", "hair", "description", "desc", "visual"):
                val = str(char.get(key) or "").strip()
                if val and val not in details:
                    details.append(val)
            wardrobe = str(char.get("wardrobe") or char.get("clothing") or char.get("outfit") or "").strip()
            if wardrobe:
                details.append(f"wardrobe locked: {wardrobe}")
            notes = str(char.get("notes") or char.get("expression") or "").strip()
            if notes:
                details.append(notes)
            if details:
                parts.append(f"{label} ({', '.join(details)})")
            else:
                parts.append(label)
    else:
        for k, tag in (
            ("protagonist_anchor", "Protagonist"),
            ("co_lead_anchor", "Co-lead"),
            ("wardrobe_lock", "Wardrobe Lock"),
        ):
            val = str(tpl.get(k) or "").strip()
            if val and not val.lower().startswith("not applicable"):
                parts.append(f"{tag}: {val}")

    clean_setting = (setting_en or "").strip()
    interior_default = str(tpl.get("interior_lock") or "").strip()
    if clean_setting:
        if ch in ("K12", "K13") and not _JAPANESE_INTERIOR_CUE_RE.search(clean_setting) and interior_default:
            parts.append(f"Interior Lock: {clean_setting} (authentic Japanese home context: {interior_default})")
        else:
            parts.append(f"Interior Lock: {clean_setting}")
    elif interior_default:
        parts.append(f"Interior Lock: {interior_default}")

    lighting_default = str(tpl.get("lighting_lock") or "").strip()
    if lighting_default:
        parts.append(f"Lighting Lock: {lighting_default}")

    return f"CONSISTENCY LOCK [{ch}] (repeat verbatim across every shot): " + "; ".join(parts)


def _dedup_join(items: list[str]) -> str:
    seen: set[str] = set()
    out: list[str] = []
    for raw in items:
        s = str(raw or "").strip()
        key = s.lower()
        if s and key not in seen:
            seen.add(key)
            out.append(s)
    return ", ".join(out)


def compile_shot_prompt(
    channel_id: str,
    shot_action_en: str,
    *,
    shot_index: int = 0,
    is_cover: bool = False,
    character_sheet: str = "",
    mouth_avoid: bool = False,
    bible: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compile a production-ready positive/negative visual prompt + safe-zone & camera-move brief for one shot."""
    loaded = bible if bible is not None else load_visual_bible()
    spec = get_channel_visual_spec(channel_id, bible=loaded)
    ch = spec["channel_id"]
    mode = str(spec.get("media_source_mode") or "")
    idx = int(shot_index)

    aspect_ratio = (
        str(spec.get("cover_aspect_ratio") or spec["aspect_ratio"])
        if is_cover
        else str(spec["aspect_ratio"])
    )
    moves = spec.get("recommended_moves") or ["push-in", "pull-back", "pan-right", "pan-left"]
    recommended_move = (
        str(spec.get("cover_move") or "push-in")
        if is_cover
        else str(moves[abs(idx) % len(moves)])
    )
    safe_zone_note = _format_safe_zone_note(spec, is_cover=is_cover)

    global_neg = list(loaded.get("global_negative_prompt_shield") or [])
    ch_neg = list(spec.get("negative_prompt_shield") or [])
    negative_prompt = _dedup_join(ch_neg + global_neg)

    clean_action = (shot_action_en or "").strip() or "Primary visual storytelling beat matching narration"
    clean_sheet = (character_sheet or "").strip()
    master_prefix = str(spec.get("master_style_prefix") or "").strip()
    tpl = spec.get("character_consistency_template") or {}

    segments: list[str] = []
    if mode == "archival_real_only":
        segments.append(
            "[ARCHIVAL_REAL_ONLY] Real public-domain archival photograph or museum-authenticated primary historical plate."
        )
        segments.append(master_prefix)
        segments.append(f"Target archival subject / CLIP wish: {clean_action}.")
        if clean_sheet:
            segments.append(clean_sheet)
        if is_cover:
            segments.append(
                "Cover selection priority: sharp real close-up human historical portrait or iconic decisive moment "
                "immediately readable at 35% mobile thumbnail scale (never a cluttered map or tiny crowd)."
            )
        arch = spec.get("archival_search_templates") or {}
        pref_ar = arch.get("cover_portrait_aspect_ratio") if (is_cover and arch.get("cover_portrait_aspect_ratio")) else arch.get("preferred_aspect_ratio")
        min_px = arch.get("min_short_side_px", 720)
        if isinstance(pref_ar, list) and len(pref_ar) == 2:
            segments.append(f"Archival technical target: aspect ratio {pref_ar[0]}-{pref_ar[1]}, min short side >= {min_px}px.")
        segments.append(f"Safe-zone framing: {safe_zone_note}.")
        segments.append("Zero synthetic art, zero watermarks, zero burned-in text overlays.")
    elif mode == "map_plus_inset_real":
        segments.append(
            "[MAP_PLUS_INSET_REAL] Real clear-daylight geographic documentary photograph for chiri.py inset photo card "
            "(all map polygons and borders are rendered mathematically by news/chiri.py)."
        )
        segments.append(master_prefix)
        segments.append(f"Target geographic landmark / CLIP wish: {clean_action}.")
        if clean_sheet:
            segments.append(clean_sheet)
        if is_cover:
            segments.append(
                "Scene-0 rule: keep Frame 0 (0.0s-3.5s) on live moving chiri.py map polygons; deploy inset photo card cleanly on body beats."
            )
        segments.append(f"Safe-zone framing: {safe_zone_note}.")
        segments.append("Zero AI-generated maps, zero watermarks, zero text overlays.")
    else:
        segments.append(master_prefix)
        if clean_sheet:
            segments.append(clean_sheet)
        elif ch in ("K12", "K13"):
            interior_lock = str(tpl.get("interior_lock") or "").strip()
            lighting_lock = str(tpl.get("lighting_lock") or "").strip()
            if interior_lock and not _JAPANESE_INTERIOR_CUE_RE.search(clean_action):
                segments.append(f"Authentic Japanese setting: {interior_lock}.")
            if lighting_lock:
                segments.append(f"Lighting standard: {lighting_lock}.")
        segments.append(f"Shot action: {clean_action}.")

        eff_mouth_avoid = bool(mouth_avoid) or (ch == "K13" and bool(_K13_DIALOGUE_RE.search(clean_action)))
        if ch == "K13" and eff_mouth_avoid:
            mouth_lib = spec.get("mouth_avoidance_shots") or []
            if mouth_lib:
                chosen_ma = str(mouth_lib[abs(idx) % len(mouth_lib)])
                segments.append(f"Mandatory Ozu/Kore-eda mouth-avoidance framing: {chosen_ma}.")

        if is_cover:
            if ch == "K05":
                segments.append(
                    "Cover framing: single unmistakable ironic satirical metaphor centered inside the 912x864 framed cover art box, "
                    "bold high-contrast silhouette readable at 35% mobile thumbnail scale."
                )
            elif ch == "K10":
                segments.append(
                    "Cover framing: iconic mystery relic/site anchored cleanly in upper-middle y=240..700 above the y=760..910 crimson title band."
                )
            else:
                segments.append(
                    "Cover framing: immediate 0.0s emotional visual hook with crisp subject separation and clean breathing room in the lower subtitle zone."
                )

        segments.append(f"Composition & safe zone: {safe_zone_note}.")
        segments.append(
            f"Full-bleed {aspect_ratio} vertical framing, zero text overlays, zero garbled kanji, zero watermarks inside the image."
        )

    positive_prompt = " ".join(s.rstrip() for s in segments if s and s.strip())
    return {
        "channel_id": ch,
        "shot_index": idx,
        "aspect_ratio": aspect_ratio,
        "positive_prompt": positive_prompt,
        "negative_prompt": negative_prompt,
        "safe_zone_note": safe_zone_note,
        "recommended_move": recommended_move,
        "media_source_mode": mode,
        "is_cover": bool(is_cover),
    }


def _extract_search_wish(pick_str: str, searches: list[Any]) -> str:
    m = re.match(r"^([1-9][0-9]*)-([1-9][0-9]*)$", str(pick_str or "").strip())
    if not m:
        return ""
    s_num = int(m.group(1))
    if not (1 <= s_num <= len(searches)):
        return ""
    entry = str(searches[s_num - 1] or "").strip()
    if "=>" in entry:
        return entry.split("=>", 1)[1].strip()
    return entry


def _fallback_action_from_scene(ch: str, spec: dict[str, Any], headline: str, era: str, value: str, spoken_ja: str, note: str) -> str:
    mode = str(spec.get("media_source_mode") or "")
    snippet = spoken_ja[:72].strip()
    ctx_bits = [b for b in (era, headline, value, note) if b]
    ctx = " | ".join(ctx_bits) if ctx_bits else snippet or ch

    if mode == "archival_real_only":
        return f"Real public-domain archival historical photograph or museum plate illustrating ({ctx}); narration context: {snippet}"
    if mode == "map_plus_inset_real":
        return f"Daylight real documentary geographic landmark photograph for chiri.py inset card matching ({ctx}); narration context: {snippet}"
    if ch == "K05":
        return f"Japanese salaryman satirical ink-and-watercolor visual metaphor illustrating ({ctx}); narration context: {snippet}"
    if ch == "K10":
        return f"Atmospheric Japanese historical mystery landmark or ancient archaeological relic scene for ({ctx}); narration context: {snippet}"
    if ch == "K12":
        return f"Quiet contemporary Japanese evening apartment watercolor-anime emotional moment illustrating ({ctx}); narration context: {snippet}"
    if ch == "K13":
        return f"Authentic middle-aged Japanese married couple everyday home moment illustrating ({ctx}); narration context: {snippet}"
    return f"Visual beat illustrating ({ctx}); narration context: {snippet}"


def compile_story_shotlist(
    story: dict[str, Any],
    channel_id: str = "",
    *,
    bible: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Compile any `stories/<slug>.json` dict into a full shot-by-shot visual production brief."""
    loaded = bible if bible is not None else load_visual_bible()
    ch = normalize_channel_id(channel_id) if channel_id else infer_channel_from_story(story)
    if not ch:
        raise ValueError("Unable to determine channel_id from story; pass channel_id explicitly (e.g. 'K13').")
    spec = get_channel_visual_spec(ch, bible=loaded)
    mode = str(spec.get("media_source_mode") or "")

    # Story-level verbatim character & interior consistency lock
    raw_char_sheet = story.get("character_sheet")
    if isinstance(raw_char_sheet, str) and raw_char_sheet.strip():
        char_sheet = raw_char_sheet.strip()
    else:
        raw_chars = story.get("characters") or story.get("visual_characters") or []
        chars_list = raw_chars if isinstance(raw_chars, list) else []
        setting_en = str(story.get("setting_en") or "").strip()
        if chars_list or setting_en or mode in ("ai_caricature", "ai_watercolor_anime", "ai_35mm_photoreal"):
            char_sheet = build_character_sheet(ch, chars_list, setting_en=setting_en, bible=loaded)
        else:
            char_sheet = ""

    searches = story.get("searches") if isinstance(story.get("searches"), list) else []
    raw_scenes = [sc for sc in (story.get("scenes") or []) if isinstance(sc, dict)]
    if not raw_scenes:
        fallback_title = str(story.get("masthead") or story.get("title") or ch).strip()
        raw_scenes = [{"headline": fallback_title, "lines": [{"text": fallback_title}]}]

    arch_tpl = spec.get("archival_search_templates") or {}
    arch_hint = str(arch_tpl.get("wikimedia_wiki") or arch_tpl.get("commons_english") or "").strip()

    shotlist: list[dict[str, Any]] = []
    global_shot_idx = 0

    for s_idx, sc in enumerate(raw_scenes):
        headline = str(sc.get("headline") or "").strip()
        era = str(sc.get("era") or "").strip()
        value = str(sc.get("value") or "").strip()
        raw_lines = sc.get("lines") if isinstance(sc.get("lines"), list) else []
        line_texts: list[str] = []
        has_voice_switch = False
        for ln in raw_lines:
            if isinstance(ln, dict):
                t = str(ln.get("text") or "").strip()
                if t:
                    line_texts.append(t)
                if ln.get("voice_role") or ln.get("voice") or ln.get("who"):
                    has_voice_switch = True
            elif isinstance(ln, str) and ln.strip():
                line_texts.append(ln.strip())
        spoken_joined = " ".join(line_texts).strip()
        has_dialogue = (
            has_voice_switch
            or any(tok in spoken_joined for tok in ("「", "」", "『", "』", "[夫]", "[妻]"))
            or bool(_K13_DIALOGUE_RE.search(spoken_joined))
        )

        # Normalize explicit per-scene shots / photos / photo picks
        shot_entries: list[dict[str, Any]] = []
        if isinstance(sc.get("shots"), list) and sc["shots"]:
            for item in sc["shots"]:
                shot_entries.append(item if isinstance(item, dict) else {"action_en": str(item)})
        else:
            raw_photos = sc.get("photos") if sc.get("photos") is not None else sc.get("photo")
            if isinstance(raw_photos, list) and raw_photos:
                for item in raw_photos:
                    shot_entries.append(item if isinstance(item, dict) else {"pick": str(item)})
            elif isinstance(raw_photos, dict):
                shot_entries.append(raw_photos)
            elif isinstance(raw_photos, str) and raw_photos.strip():
                shot_entries.append({"pick": raw_photos.strip()})
            else:
                shot_entries.append({})

        for sh in shot_entries:
            action_en = str(
                sh.get("prompt_en")
                or sh.get("action_en")
                or sh.get("visual_en")
                or sh.get("wish")
                or ""
            ).strip()
            if not action_en and sh.get("pick"):
                action_en = _extract_search_wish(str(sh["pick"]), searches)
            note = str(sh.get("note") or "").strip()
            if not action_en:
                action_en = _fallback_action_from_scene(ch, spec, headline, era, value, spoken_joined, note)

            if "mouth_avoid" in sh and sh["mouth_avoid"] is not None:
                eff_mouth_avoid = bool(sh["mouth_avoid"])
            elif "mouth_avoid" in sc and sc["mouth_avoid"] is not None:
                eff_mouth_avoid = bool(sc["mouth_avoid"])
            else:
                eff_mouth_avoid = ch == "K13"

            is_cover = bool(sh.get("is_cover")) if ("is_cover" in sh) else (global_shot_idx == 0)
            compiled = compile_shot_prompt(
                ch,
                action_en,
                shot_index=global_shot_idx,
                is_cover=is_cover,
                character_sheet=char_sheet,
                mouth_avoid=eff_mouth_avoid,
                bible=loaded,
            )
            if isinstance(sh.get("move"), str) and sh["move"].strip():
                compiled["recommended_move"] = sh["move"].strip()

            compiled["scene_index"] = s_idx
            compiled["scene_headline"] = headline
            compiled["spoken_text_ja"] = spoken_joined
            compiled["has_dialogue"] = bool(has_dialogue)
            compiled["mouth_avoid"] = eff_mouth_avoid
            if arch_hint:
                compiled["archival_search_hint"] = arch_hint
            compiled["safety_warnings"] = audit_prompt_safety(
                ch,
                compiled["positive_prompt"],
                negative_prompt=compiled["negative_prompt"],
                is_dialogue=eff_mouth_avoid if ch == "K13" else None,
                bible=loaded,
            )
            shotlist.append(compiled)
            global_shot_idx += 1

    return shotlist


def format_gate3_visual_rules(
    channel_id: str,
    *,
    bible: dict[str, Any] | None = None,
) -> str:
    """Format a concise bilingual/Japanese Gate 3 Director visual audit checklist ready for `jp_panel_kit.py`."""
    loaded = bible if bible is not None else load_visual_bible()
    spec = get_channel_visual_spec(channel_id, bible=loaded)
    ch = spec["channel_id"]
    res = spec.get("resolution") or [1080, 1920]
    luma = spec.get("target_luma_range") or [80, 170]
    cov_ar = spec.get("cover_aspect_ratio") or spec["aspect_ratio"]
    safe_body = _format_safe_zone_note(spec, is_cover=False)
    safe_cover = _format_safe_zone_note(spec, is_cover=True)

    lines: list[str] = [
        f"【Gate 3 チャンネル固有ビジュアル規約 ({ch} / {spec.get('genre_jp', '')})】",
        f"- 素材モード: `{spec['media_source_mode']}` ｜ 画角: `{spec['aspect_ratio']}` ({res[0]}x{res[1]}) / カバー: `{cov_ar}` ｜ 目標輝度: mean_luma {luma[0]}〜{luma[1]}",
        f"- セーフゾーン(本編): {safe_body}",
    ]
    if safe_cover != safe_body:
        lines.append(f"- セーフゾーン(カバー): {safe_cover}")

    framing = list(spec.get("framing_rules") or [])[:3]
    if framing:
        lines.append("- 必須構図・撮影ルール:")
        for fr in framing:
            lines.append(f"  * {fr}")

    red_flags = list(spec.get("gate3_visual_red_flags") or [])
    if red_flags:
        lines.append("- Gate 3 即リジェクト赤信号（1項目でも該当時は `must_regenerate_before_render=true`）:")
        for idx, rf in enumerate(red_flags, 1):
            lines.append(f"  {idx}. {rf}")

    shields = list(spec.get("negative_prompt_shield") or [])[:4]
    if shields:
        lines.append("- 厳禁ネガティブシールド: " + " / ".join(shields))

    return "\n".join(lines)


def _find_unnegated_match(pattern: re.Pattern[str], text: str) -> str | None:
    """Return the first matched snippet in `text` that is NOT negated earlier in the same clause."""
    for m in pattern.finditer(text):
        raw_prefix = text[max(0, m.start() - 36) : m.start()]
        clause_prefix = re.split(r"[,;.\n!?()、。]", raw_prefix)[-1]
        if _NEGATION_WINDOW_RE.search(clause_prefix):
            continue
        return m.group(0).strip()
    return None


def audit_prompt_safety(
    channel_id: str,
    prompt_text: str,
    *,
    negative_prompt: str = "",
    is_dialogue: bool | None = None,
    bible: dict[str, Any] | None = None,
) -> list[str]:
    """Audit a visual prompt for channel-specific safety, consistency, cultural, and formatting hazards."""
    loaded = bible if bible is not None else load_visual_bible()
    spec = get_channel_visual_spec(channel_id, bible=loaded)
    ch = spec["channel_id"]
    mode = str(spec.get("media_source_mode") or "")

    raw_text = (prompt_text or "").strip()
    if not raw_text:
        return [f"EMPTY_PROMPT ({ch}): Visual prompt text is empty."]

    warnings: list[str] = []
    if len(raw_text) < 15:
        warnings.append(f"TOO_SHORT_PROMPT ({ch}): Prompt is too short ({len(raw_text)} chars) to lock style/composition safely.")

    split_m = _INLINE_NEG_SPLIT_RE.search(raw_text)
    if split_m:
        positive_part = raw_text[: split_m.start()].strip()
        inline_negative = raw_text[split_m.end() :].strip()
    else:
        positive_part = raw_text
        inline_negative = ""

    effective_negative = "\n".join(p for p in (inline_negative, (negative_prompt or "").strip()) if p).strip()

    # 1. Missing negative shield guard
    if not effective_negative and not _HAS_INLINE_SHIELD_RE.search(positive_part):
        warnings.append(
            f"MISSING_NEGATIVE_SHIELD ({ch}): Prompt lacks explicit negative guardrails "
            f"(add channel negative_prompt_shield blocking garbled kanji, watermarks, text overlays, and era/culture errors)."
        )

    # 2. Accidental text-in-image instructions
    txt_hit = _find_unnegated_match(_TEXT_IN_IMAGE_RE, positive_part)
    if txt_hit:
        warnings.append(
            f"TEXT_IN_IMAGE_RISK ({ch}): Positive prompt requests text/typography inside the image ({txt_hit!r}); "
            f"remove in-image text instructions because news/*.py renders all titles/subtitles cleanly."
        )

    # 3. Archival-only channels (K01, K06, K08): block AI-generated faces / synthetic illustrations
    if mode == "archival_real_only":
        ai_hit = _find_unnegated_match(_AI_GEN_ARCHIVAL_VIOLATION_RE, positive_part)
        if ai_hit:
            warnings.append(
                f"ARCHIVAL_ONLY_VIOLATION ({ch}): Channel {ch} is archival_real_only — never use AI-generated faces "
                f"or synthetic illustrations (found {ai_hit!r}); source real Wikimedia/NDL/NARA archival plates."
            )
        if _PORTRAIT_OR_PERSON_RE.search(positive_part) and not _ARCHIVAL_GROUNDING_RE.search(positive_part):
            warnings.append(
                f"MISSING_ARCHIVAL_GROUNDING ({ch}): Person/portrait brief on real-archive channel {ch} must explicitly "
                f"specify real archival photograph or museum plate (Wikimedia/NDL/NARA) to prevent AI face generation."
            )

    # 4. K12 & K13: mandatory Japanese interior/cultural grounding & anti-Western-drift shield
    if ch in ("K12", "K13"):
        if not _JAPANESE_INTERIOR_CUE_RE.search(positive_part):
            warnings.append(
                f"MISSING_JAPANESE_INTERIOR_CUE ({ch}): Prompt lacks Japanese interior/setting cues "
                f"(e.g. Japanese apartment, Tokyo LDK, genkan, stainless-steel sink, yunomi teacup, tatami/shoji), "
                f"risking Western suburban house AI drift."
            )
        west_hit = _find_unnegated_match(_WESTERN_INTERIOR_DRIFT_RE, positive_part)
        if west_hit:
            warnings.append(
                f"WESTERN_INTERIOR_DRIFT ({ch}): Unnegated Western interior/vehicle cue ({west_hit!r}) detected in Japanese story prompt."
            )

    # 5. K13: mandatory mouth-avoidance on dialogue + direct front-mouth block + LAW-04 warm luma guard
    if ch == "K13":
        front_hit = _find_unnegated_match(_K13_FRONT_MOUTH_RE, positive_part)
        if front_hit:
            warnings.append(
                f"DIRECT_FRONT_MOUTH_RISK_K13: Front-facing speaking/mouth close-up ({front_hit!r}) causes uncanny static-lip "
                f"valley during K13 dialogue; switch to Ozu/Kore-eda over-the-shoulder, hands, tea steam, silhouette, or averted side-profile."
            )
        dialogue_active = (is_dialogue is True) or (is_dialogue is None and bool(_K13_DIALOGUE_RE.search(positive_part)))
        if dialogue_active and not _K13_MOUTH_AVOID_RE.search(positive_part):
            warnings.append(
                "MISSING_MOUTH_AVOIDANCE_K13: K13 dialogue/couple prompt lacks mandatory Ozu/Kore-eda mouth-avoidance framing "
                "(over-the-shoulder, hands on dish/cup/key, warm rising tea steam, window silhouette, or averted side-profile)."
            )
        dark_hit = _find_unnegated_match(_K13_DARK_GLOOM_RE, positive_part)
        if dark_hit:
            warnings.append(
                f"DARK_GLOOM_LUMA_RISK_K13: Murky/gloomy lighting ({dark_hit!r}) violates LAW-04; "
                f"enforce warm sunlit Kodak Portra 35mm exposure (mean_luma >= 105)."
            )

    # 6. K10: cultural anachronism (Chinese Terracotta Warriors) & crushed-black shadows
    if ch == "K10":
        anach_hit = _find_unnegated_match(_K10_ANACHRONISM_RE, positive_part)
        if anach_hit:
            warnings.append(
                f"CULTURAL_ANACHRONISM_K10: Forbidden cultural anachronism ({anach_hit!r}) detected — "
                f"never depict Chinese Terracotta Warriors/Chinese roofs for Japanese Kofun/Haniwa or Shinto sites."
            )
        crushed_hit = _find_unnegated_match(_K10_CRUSHED_DARK_RE, positive_part)
        if crushed_hit:
            warnings.append(
                f"CRUSHED_DARK_LUMA_K10: Pitch-black darkness ({crushed_hit!r}) crushes detail on mobile; "
                f"require crisp moonlit blue-slate/amber rim light with visible midtone detail (mean_luma 68-115)."
            )

    # 7. K05: caricature style & Japanese Yen currency lock
    if ch == "K05":
        k05_hit = _find_unnegated_match(_K05_DRIFT_RE, positive_part)
        if k05_hit:
            warnings.append(
                f"STYLE_OR_CURRENCY_DRIFT_K05: Off-brand style or foreign currency cue ({k05_hit!r}) detected on K05 satirical caricature channel."
            )

    # 8. K11 & K14: mathematical chiri.py cartography lock & K11 world-scope leak guard
    if ch in ("K11", "K14"):
        map_hit = _find_unnegated_match(_MAP_AI_FAKE_RE, positive_part)
        if map_hit:
            warnings.append(
                f"AI_FAKE_MAP_RISK ({ch}): Cartography must be rendered mathematically by news/chiri.py ({map_hit!r}); "
                f"use real daylight documentary photos for inset cards only."
            )
    if ch == "K11":
        dom_hit = _find_unnegated_match(_K11_DOMESTIC_LEAK_RE, positive_part)
        if dom_hit:
            warnings.append(
                f"SCOPE_MIXUP_K11: Japan prefecture template phrase ({dom_hit!r}) leaked into K11 world-map prompt (LAW-06)."
            )

    # 9. K12: banned animal-fable motif guard
    if ch == "K12":
        fab_hit = _find_unnegated_match(_K12_FABLE_RE, positive_part)
        if fab_hit:
            warnings.append(
                f"FABLE_MOTIF_BAN_K12: Banned animal-fable motif ({fab_hit!r}) detected; "
                f"open directly in realistic modern Japanese everyday life."
            )

    return warnings


# ---------------------------------------------------------------------------
# CLI Entrypoints
# ---------------------------------------------------------------------------

def _cmd_show(args: argparse.Namespace) -> int:
    spec = get_channel_visual_spec(args.channel)
    if args.rules_only:
        print(format_gate3_visual_rules(spec["channel_id"]))
        return 0
    print(json.dumps(spec, ensure_ascii=False, indent=2))
    return 0


def _cmd_compile_story(args: argparse.Namespace) -> int:
    story_path = Path(args.story)
    if not story_path.is_file():
        raise FileNotFoundError(f"Story file not found: {story_path}")
    story = json.loads(story_path.read_text(encoding="utf-8"))
    if "slug" not in story:
        story = dict(story, slug=story_path.stem)
    shotlist = compile_story_shotlist(story, channel_id=args.channel or "")
    payload = {
        "story_path": str(story_path),
        "channel_id": shotlist[0]["channel_id"] if shotlist else normalize_channel_id(args.channel),
        "shot_count": len(shotlist),
        "shots": shotlist,
    }
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        print(f"Compiled {len(shotlist)} visual shot brief(s) [{payload['channel_id']}] -> {out_path}")
    else:
        print(rendered, end="")
    return 0


def _cmd_audit_prompt(args: argparse.Namespace) -> int:
    ch = normalize_channel_id(args.channel)
    if not ch:
        raise ValueError(f"Unknown channel_id: {args.channel!r}")
    warnings = audit_prompt_safety(
        ch,
        args.prompt,
        negative_prompt=args.negative or "",
        is_dialogue=True if args.dialogue else None,
    )
    res = {
        "channel_id": ch,
        "ok": len(warnings) == 0,
        "warning_count": len(warnings),
        "warnings": warnings,
    }
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if args.strict and warnings:
        return 1
    return 0


def _cmd_gate3_rules(args: argparse.Namespace) -> int:
    print(format_gate3_visual_rules(args.channel))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Tokyo Studio v8.1 — 9-Channel Visual Prompt Compiler & Gate 3 Safety Auditor"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_show = sub.add_parser("show", help="Show the complete visual prompt bible spec for a channel")
    p_show.add_argument("--channel", required=True, help="Channel ID (K01, K05, K10, K11, K12, K13, K14, K08, K06)")
    p_show.add_argument("--rules-only", action="store_true", help="Print formatted Gate 3 Director visual rules instead of raw JSON")
    p_show.set_defaults(func=_cmd_show)

    p_cs = sub.add_parser("compile-story", help="Compile a stories/<slug>.json into a shot-by-shot visual brief JSON")
    p_cs.add_argument("--story", required=True, help="Path to stories/<slug>.json")
    p_cs.add_argument("--channel", default="", help="Optional channel ID override (auto-inferred if omitted)")
    p_cs.add_argument("--out", default="", help="Output JSON path (prints to stdout if omitted)")
    p_cs.set_defaults(func=_cmd_compile_story)

    p_ap = sub.add_parser("audit-prompt", help="Audit a visual prompt against channel safety and consistency rules")
    p_ap.add_argument("--channel", required=True, help="Channel ID (e.g. K10, K13, K01)")
    p_ap.add_argument("--prompt", required=True, help="Visual prompt text to audit")
    p_ap.add_argument("--negative", default="", help="Optional separate negative prompt text")
    p_ap.add_argument("--dialogue", action="store_true", help="Force dialogue mouth-avoidance check (K13)")
    p_ap.add_argument("--strict", action="store_true", help="Exit with code 1 when any safety warning is found")
    p_ap.set_defaults(func=_cmd_audit_prompt)

    p_g3 = sub.add_parser("gate3-rules", help="Print concise Japanese/bilingual Gate 3 visual checklist for a channel")
    p_g3.add_argument("--channel", required=True, help="Channel ID")
    p_g3.set_defaults(func=_cmd_gate3_rules)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
