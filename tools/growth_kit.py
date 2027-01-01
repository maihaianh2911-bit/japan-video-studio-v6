"""Tokyo Studio v8.1 — Japanese TikTok & YouTube Growth, SEO & 48h Analytics Kit (`tools/growth_kit.py`).

Dependency-light (Python 3.10+ stdlib only) growth operations, caption SEO auditor,
JST/Vietnam (ICT = JST - 2h) staggered publish scheduler, pinned-comment generator,
Gate 6 `truth_48h.json` intake template builder, and automated 48h KPI root-cause diagnostician.

Usage:
  python tools/growth_kit.py check-caption --channel K11 --file captions/sample.txt
  python tools/growth_kit.py schedule --date 2027-01-02 --out-md publish_checklist.md
  python tools/growth_kit.py intake-template --batch-id batch_2_2027_01_02 --date 2027-01-02 --out truth_48h.json
  python tools/growth_kit.py diagnose --truth truth_48h.json --out diagnosis.json
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAYBOOK_PATH = ROOT / "data" / "growth_seo_playbook.json"

ALL_CHANNELS: tuple[str, ...] = (
    "K01",
    "K05",
    "K10",
    "K11",
    "K12",
    "K13",
    "K14",
    "K08",
    "K06",
)

_JST = timezone(timedelta(hours=9))
_TAG_RE = re.compile(r"[#＃][^\s#＃]+")
_HHMM_RE = re.compile(r"^(\d{1,2}):(\d{2})$")
_DOW_EN: tuple[str, ...] = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_DOW_JA: tuple[str, ...] = ("月", "火", "水", "木", "金", "土", "日")


def _normalize_channel_id(raw: Any) -> str:
    """Normalize channel identifiers like 'k01', '1', 'kenh05', or slug strings to canonical 'Kxx'."""
    s = str(raw or "").strip().upper()
    if s in ALL_CHANNELS:
        return s
    if s.isdigit():
        cand = f"K{int(s):02d}"
        if cand in ALL_CHANNELS:
            return cand
    m = re.search(r"(?:^|[^A-Z0-9])(?:K|KENH)0?(\d{1,2})(?:$|[^A-Z0-9])", s)
    if m:
        cand = f"K{int(m.group(1)):02d}"
        if cand in ALL_CHANNELS:
            return cand
    return ""


def _require_channel_id(raw: Any, playbook: dict[str, Any]) -> str:
    ch = _normalize_channel_id(raw)
    channels = playbook.get("channels") or {}
    if not ch or ch not in channels:
        valid = ", ".join(sorted(channels.keys()) or ALL_CHANNELS)
        raise ValueError(f"Unknown channel_id {raw!r}; expected one of: {valid}")
    return ch


def _normalize_tag(tag: str) -> str:
    body = str(tag or "").strip().lstrip("#＃").strip().lower()
    return f"#{body}" if body else ""


def _shift_hhmm(hhmm: str, delta_minutes: int) -> str:
    m = _HHMM_RE.match(str(hhmm or "").strip())
    if not m:
        raise ValueError(f"Invalid HH:MM time string: {hhmm!r}")
    hour = int(m.group(1))
    minute = int(m.group(2))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError(f"Out-of-range HH:MM time string: {hhmm!r}")
    total = (hour * 60 + minute + delta_minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


def _jst_to_vn_hhmm(jst_hhmm: str) -> str:
    """Convert JST (UTC+9) HH:MM time to Vietnam ICT (UTC+7 = JST - 2h)."""
    return _shift_hhmm(jst_hhmm, -120)


def _jst_range_to_vn_range(jst_range: str) -> str:
    parts = re.split(r"[-–—〜~]", str(jst_range or "").strip())
    if len(parts) == 2 and _HHMM_RE.match(parts[0].strip()) and _HHMM_RE.match(parts[1].strip()):
        return f"{_jst_to_vn_hhmm(parts[0].strip())}-{_jst_to_vn_hhmm(parts[1].strip())}"
    return ""


def _parse_iso_date(date_str: str) -> datetime:
    s = str(date_str or "").strip()
    try:
        return datetime.strptime(s, "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"Invalid date_str {date_str!r}; expected YYYY-MM-DD") from exc


def load_growth_playbook(path: str | Path | None = None) -> dict[str, Any]:
    """Load `data/growth_seo_playbook.json` (or an explicit playbook path)."""
    target = Path(path) if path is not None else DEFAULT_PLAYBOOK_PATH
    if not target.is_file():
        raise FileNotFoundError(f"Growth SEO playbook not found at: {target}")
    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "channels" not in data:
        raise ValueError(f"Invalid growth playbook schema in: {target}")
    return data


def audit_caption_seo(
    channel_id: str,
    caption_text: str,
    *,
    playbook: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Audit a Japanese TikTok/YouTube caption for SEO structure, hashtag tiering, spam tags, and leaks.

    Returns:
      {
        "channel_id", "score_10", "hashtag_count", "hashtags",
        "has_question_cta", "banned_tags_found", "leaks_found",
        "warnings", "pass"
      }
    """
    pb = playbook if playbook is not None else load_growth_playbook()
    ch = _require_channel_id(channel_id, pb)
    ch_cfg = pb["channels"][ch]
    global_rules = pb.get("global_caption_rules") or {}
    tag_cfg = ch_cfg.get("hashtag_architecture") or {}
    cap_cfg = ch_cfg.get("caption_formula") or {}

    raw_text = str(caption_text or "").strip()
    hashtags = _TAG_RE.findall(raw_text)
    hashtag_count = len(hashtags)

    body_without_tags = _TAG_RE.sub("", raw_text)
    body_clean = re.sub(r"\s+", " ", body_without_tags).strip()

    warnings: list[str] = []
    banned_tags_found: list[str] = []
    leaks_found: list[str] = []
    score = 10.0

    # 1. Empty / thin caption body check
    if not raw_text:
        warnings.append("CAPTION_EMPTY: caption_text is empty")
        return {
            "channel_id": ch,
            "score_10": 0.0,
            "hashtag_count": 0,
            "hashtags": [],
            "has_question_cta": False,
            "banned_tags_found": [],
            "leaks_found": [],
            "warnings": warnings,
            "pass": False,
        }

    if len(body_clean) < 12:
        warnings.append(f"BODY_TOO_SHORT: non-hashtag caption body is only {len(body_clean)} chars")
        score -= 2.2

    max_total = int(cap_cfg.get("max_chars_total") or 260)
    if len(raw_text) > max_total:
        warnings.append(
            f"CAPTION_OVER_MAX_CHARS: {len(raw_text)} chars > {max_total} (tighten Bucket B note)"
        )
        score -= 0.7

    # 2. Hashtag count & duplicate check (ideal [4, 5]; <= 5 matches deliver_batch.ps1)
    min_tags, max_tags = tag_cfg.get("total_count") or global_rules.get("hashtag_count_range") or [4, 5]
    if hashtag_count == 0:
        warnings.append(f"HASHTAG_COUNT_ZERO: 0 hashtags found (target {min_tags}-{max_tags})")
        score -= 3.0
    elif hashtag_count < int(min_tags):
        warnings.append(
            f"HASHTAG_COUNT_LOW: {hashtag_count} hashtags (target {min_tags}-{max_tags} tiered tags)"
        )
        score -= 1.2 if hashtag_count <= 2 else 0.5
    elif hashtag_count > int(max_tags):
        warnings.append(
            f"HASHTAG_COUNT_OVER_LIMIT: {hashtag_count} hashtags > {max_tags} "
            "(deliver_batch.ps1 keeps first 5 & JP algorithm penalizes tag stuffing)"
        )
        score -= 1.8 if hashtag_count == int(max_tags) + 1 else 2.8

    norm_seen: set[str] = set()
    dup_tags: list[str] = []
    for tag in hashtags:
        nt = _normalize_tag(tag)
        if nt in norm_seen and tag not in dup_tags:
            dup_tags.append(tag)
        norm_seen.add(nt)
    if dup_tags:
        warnings.append(f"DUPLICATE_HASHTAGS: {', '.join(dup_tags)}")
        score -= 0.8

    # 3. Banned spam & cross-genre hashtags
    banned_pool: set[str] = set()
    for t in pb.get("global_banned_spam_tags") or []:
        nt = _normalize_tag(t)
        if nt:
            banned_pool.add(nt)
    for t in tag_cfg.get("banned_spam_tags") or []:
        nt = _normalize_tag(t)
        if nt:
            banned_pool.add(nt)

    for tag in hashtags:
        nt = _normalize_tag(tag)
        if nt in banned_pool and tag not in banned_tags_found:
            banned_tags_found.append(tag)
    if banned_tags_found:
        warnings.append(
            f"BANNED_SPAM_TAGS_FOUND: {', '.join(banned_tags_found)} "
            "(hurts JP niche classification & triggers spam penalty)"
        )
        score -= min(5.0, 2.5 * len(banned_tags_found))

    # 4. Forbidden cross-channel & internal bot leaks
    raw_lower = raw_text.lower()
    leak_candidates: list[str] = []
    for lk in global_rules.get("global_forbidden_leaks") or []:
        if lk and lk not in leak_candidates:
            leak_candidates.append(str(lk))
    for lk in cap_cfg.get("forbidden_leaks") or []:
        if lk and lk not in leak_candidates:
            leak_candidates.append(str(lk))

    for lk in leak_candidates:
        is_ascii = all(ord(c) < 128 for c in lk)
        matched = (lk.lower() in raw_lower) if is_ascii else (lk in raw_text)
        if matched and lk not in leaks_found:
            leaks_found.append(lk)
    if leaks_found:
        warnings.append(f"FORBIDDEN_LEAKS_FOUND: {', '.join(leaks_found)}")
        score -= min(6.0, 3.0 * len(leaks_found))

    # 5. Question / Debate / Empathy CTA check
    cta_markers = list(cap_cfg.get("required_cta_markers") or ["？", "?"])
    has_question_cta = any(m in body_without_tags for m in cta_markers)
    if not has_question_cta:
        warnings.append(
            f"MISSING_QUESTION_CTA: add a 1-focus debate/empathy question ending in "
            f"{' or '.join(cta_markers)} to drive comments"
        )
        score -= 1.6

    # 6. Niche hashtag alignment advisory (Tier 1 / Tier 2 grounding)
    if hashtag_count > 0:
        expected_anchor_tags = {
            _normalize_tag(t)
            for t in (list(tag_cfg.get("tier1_broad") or []) + list(tag_cfg.get("tier2_niche") or []))
            if _normalize_tag(t)
        }
        overlap = norm_seen & expected_anchor_tags
        if expected_anchor_tags and not overlap:
            warnings.append(
                f"LOW_NICHE_TAG_ALIGNMENT: consider including 1-2 core {ch} tags such as "
                f"{', '.join((tag_cfg.get('tier1_broad') or [])[:1] + (tag_cfg.get('tier2_niche') or [])[:2])}"
            )
            score -= 0.4

    score_10 = round(max(0.0, min(10.0, score)), 2)
    passed = (
        len(banned_tags_found) == 0
        and len(leaks_found) == 0
        and len(dup_tags) == 0
        and has_question_cta
        and 3 <= hashtag_count <= int(max_tags)
        and len(body_clean) >= 12
        and score_10 >= 7.0
    )

    return {
        "channel_id": ch,
        "score_10": score_10,
        "hashtag_count": hashtag_count,
        "hashtags": hashtags,
        "has_question_cta": has_question_cta,
        "banned_tags_found": banned_tags_found,
        "leaks_found": leaks_found,
        "warnings": warnings,
        "pass": passed,
    }


def generate_pinned_comment(
    channel_id: str,
    topic_title_ja: str = "",
    *,
    variant_index: int | None = None,
    playbook: dict[str, Any] | None = None,
) -> str:
    """Return a natural Japanese first-comment template to pin within 2 minutes of publishing."""
    pb = playbook if playbook is not None else load_growth_playbook()
    ch = _require_channel_id(channel_id, pb)
    templates = list((pb["channels"][ch].get("pinned_comment_templates") or []))
    if not templates:
        raise ValueError(f"No pinned_comment_templates configured for channel {ch}")

    clean_topic = re.sub(r"\s+", " ", str(topic_title_ja or "")).strip()
    if variant_index is not None:
        idx = int(variant_index) % len(templates)
    elif clean_topic:
        digest = hashlib.sha256(f"{ch}:{clean_topic}".encode("utf-8")).hexdigest()
        idx = int(digest[:8], 16) % len(templates)
    else:
        idx = 0

    tmpl = str(templates[idx])
    topic_prefix = f"【{clean_topic}】" if clean_topic else ""
    if "{topic_prefix}" in tmpl or "{topic}" in tmpl:
        rendered = tmpl.replace("{topic_prefix}", topic_prefix).replace(
            "{topic}", clean_topic or "今回の話"
        )
    else:
        rendered = f"{topic_prefix}{tmpl}" if topic_prefix else tmpl
    return rendered.strip()


def build_publish_schedule(
    date_str: str,
    items: list[dict[str, Any]] | None = None,
    *,
    playbook: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build an ordered 9-channel (or custom-item) publishing schedule sorted by JST time with VN (UTC+7) equivalents."""
    pb = playbook if playbook is not None else load_growth_playbook()
    dt = _parse_iso_date(date_str)
    dow_idx = dt.weekday()
    dow_en = _DOW_EN[dow_idx]
    dow_ja = _DOW_JA[dow_idx]

    source_items: list[dict[str, Any]]
    if items is None:
        source_items = [{"channel_id": ch} for ch in ALL_CHANNELS if ch in pb["channels"]]
    else:
        source_items = list(items)

    entries: list[dict[str, Any]] = []
    for raw_item in source_items:
        raw_ch = raw_item.get("channel_id") or raw_item.get("channel") or raw_item.get("slug")
        ch = _require_channel_id(raw_ch, pb)
        ch_cfg = pb["channels"][ch]
        default_slot = ch_cfg.get("default_publish_slot") or {}
        windows = ch_cfg.get("prime_windows_jst") or []

        raw_jst_time = str(
            raw_item.get("jst_time")
            or default_slot.get("jst_time")
            or (windows[0].get("recommended_jst") if windows else "20:00")
        ).strip()
        jst_time = _shift_hhmm(raw_jst_time, 0)
        vn_time = _jst_to_vn_hhmm(jst_time)

        matched_win = None
        for w in windows:
            if w.get("recommended_jst") == jst_time:
                matched_win = w
                break
        if matched_win is None and windows:
            matched_win = windows[0]

        jst_window = str((matched_win or {}).get("jst_range") or f"{jst_time}-{_shift_hhmm(jst_time, 60)}")
        vn_window = str((matched_win or {}).get("vn_range") or _jst_range_to_vn_range(jst_window))

        pin_window_min = int((pb.get("global_caption_rules") or {}).get("pinned_comment_window_minutes") or 2)
        pin_deadline_jst = _shift_hhmm(jst_time, pin_window_min)
        pin_deadline_vn = _jst_to_vn_hhmm(pin_deadline_jst)

        best_days = list(ch_cfg.get("best_days_of_week") or [])
        is_best_day = dow_en in best_days
        if is_best_day:
            day_advisory = f"Prime day ({dow_en}/{dow_ja}曜) for {ch}"
        elif ch_cfg.get("format") == "long_16x9":
            day_advisory = (
                f"Off-peak day ({dow_en}/{dow_ja}曜): Long 16:9 performs best on "
                f"{'/'.join(best_days)} — consider scheduling for Friday-Sunday evening."
            )
        else:
            day_advisory = f"Standard weekday ({dow_en}/{dow_ja}曜); top days are {'/'.join(best_days)}"

        title_ja = str(
            raw_item.get("topic_title_ja") or raw_item.get("title_ja") or raw_item.get("title") or ""
        ).strip()
        slug = str(raw_item.get("slug") or "").strip()
        caption_text = str(
            raw_item.get("caption_text")
            or raw_item.get("caption")
            or raw_item.get("final_caption_ja")
            or raw_item.get("caption_ja")
            or ""
        ).strip()

        caption_audit = audit_caption_seo(ch, caption_text, playbook=pb) if caption_text else None
        pinned_comment = generate_pinned_comment(ch, title_ja, playbook=pb)
        tag_arch = ch_cfg.get("hashtag_architecture") or {}
        cover_rules = ch_cfg.get("cover_ctr_rules") or {}

        entries.append({
            "order": 0,
            "channel_id": ch,
            "channel_name": ch_cfg.get("name", ch),
            "format": ch_cfg.get("format", "short_9x16"),
            "platforms": list(ch_cfg.get("platforms") or []),
            "slug": slug,
            "title_ja": title_ja,
            "jst_time": jst_time,
            "vn_time": vn_time,
            "jst_window": jst_window,
            "vn_window": vn_window,
            "window_label": default_slot.get("window_label") or (matched_win or {}).get("slot_name", ""),
            "pinned_comment_deadline_jst": pin_deadline_jst,
            "pinned_comment_deadline_vn": pin_deadline_vn,
            "best_days_of_week": best_days,
            "is_best_day": is_best_day,
            "day_advisory": day_advisory,
            "target_demographic_jp": ch_cfg.get("target_demographic_jp", ""),
            "recommended_hashtags": {
                "total_count": tag_arch.get("total_count", [4, 5]),
                "tier1_broad": list(tag_arch.get("tier1_broad") or []),
                "tier2_niche": list(tag_arch.get("tier2_niche") or []),
                "tier3_guidance": tag_arch.get("tier3_topic_specific_guidance", ""),
            },
            "caption_audit": caption_audit,
            "caption_pass": caption_audit["pass"] if caption_audit is not None else None,
            "pinned_comment": pinned_comment,
            "cover_ctr_summary": (
                f"<= {cover_rules.get('max_chars_headline', 18)}字 / "
                f">= {cover_rules.get('min_font_px', 70)}px — {cover_rules.get('visual_focus', '')}"
            ),
        })

    # Sort chronologically by JST time ascending, tie-break by canonical channel order
    ch_order = {c: i for i, c in enumerate(ALL_CHANNELS)}
    entries.sort(key=lambda e: (e["jst_time"], ch_order.get(e["channel_id"], 99), e["channel_id"]))
    for idx, entry in enumerate(entries, 1):
        entry["order"] = idx

    return {
        "version": str(pb.get("version") or "8.1"),
        "date": date_str,
        "day_of_week": dow_en,
        "day_of_week_ja": dow_ja,
        "timezone_note": "JST (UTC+9) / Vietnam ICT (UTC+7 = JST - 2h)",
        "total_items": len(entries),
        "entries": entries,
    }


def render_publish_schedule_md(schedule: dict[str, Any]) -> str:
    """Render an owner-ready Markdown publishing checklist with VN/JST times, SEO audit, and 2-min pinned comments."""
    date_str = str(schedule.get("date") or "")
    dow_en = str(schedule.get("day_of_week") or "")
    dow_ja = str(schedule.get("day_of_week_ja") or "")
    entries = list(schedule.get("entries") or [])

    lines: list[str] = [
        f"# Publish Checklist — {date_str} ({dow_en} / {dow_ja}曜)",
        "",
        f"> **Timezone:** `{schedule.get('timezone_note', 'JST (UTC+9) / Vietnam ICT (UTC+7 = JST - 2h)')}`  ",
        "> **2-Minute Rule:** Immediately after each upload goes live, post and **PIN** the channel's seed comment within **2 minutes** to break the 0-comment ice.",
        "",
        "## Quick-Glance Schedule (Sorted by JST / VN Time)",
        "",
        "| # | VN Time (ICT) | JST Time | Channel | Format | Day Fit | Caption SEO | Slug / Topic |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]

    for e in entries:
        day_badge = "PRIME" if e.get("is_best_day") else "STD"
        audit = e.get("caption_audit")
        if audit is None:
            seo_cell = "PENDING"
        else:
            seo_cell = f"{'PASS' if audit.get('pass') else 'FAIL'} ({audit.get('score_10')}/10)"
        topic_cell = e.get("title_ja") or e.get("slug") or "-"
        topic_cell = topic_cell.replace("|", "｜")
        lines.append(
            f"| {e.get('order', '')} | **{e.get('vn_time', '')}** | {e.get('jst_time', '')} "
            f"| **{e.get('channel_id', '')}** | `{e.get('format', '')}` | {day_badge} | {seo_cell} | {topic_cell} |"
        )

    lines.extend(["", "---", "", "## Step-by-Step Channel Execution Cards", ""])

    for e in entries:
        ch = e.get("channel_id", "")
        title_suffix = f" — {e['title_ja']}" if e.get("title_ja") else ""
        lines.append(
            f"### {e.get('order', '')}. {ch} @ **{e.get('vn_time', '')} VN** (`{e.get('jst_time', '')} JST`){title_suffix}"
        )
        if e.get("slug"):
            lines.append(f"- **Slug:** `{e['slug']}`")
        lines.append(
            f"- **Window:** `{e.get('vn_window', '')} VN` / `{e.get('jst_window', '')} JST` — {e.get('day_advisory', '')}"
        )
        lines.append(f"- **Target JP Audience:** {e.get('target_demographic_jp', '')}")
        lines.append(f"- [ ] Upload MP4 + verify 35% mobile cover: {e.get('cover_ctr_summary', '')}")

        audit = e.get("caption_audit")
        if audit is not None:
            status = "PASS" if audit.get("pass") else "FIX REQUIRED"
            lines.append(
                f"- [ ] Caption SEO (`{status}`, `{audit.get('score_10')}/10`, `{audit.get('hashtag_count')}` tags)"
            )
            for w in audit.get("warnings") or []:
                lines.append(f"  - Warning: {w}")
        else:
            rec_tags = e.get("recommended_hashtags") or {}
            t1 = " ".join((rec_tags.get("tier1_broad") or [])[:1])
            t2 = " ".join((rec_tags.get("tier2_niche") or [])[:2])
            lines.append(
                f"- [ ] Verify caption (`4-5` tiered tags, `0` spam tags like `#fyp`/`#おすすめ`, 1 question CTA). "
                f"Suggested anchors: `{t1} {t2}` + 1-2 topic tags"
            )

        lines.append(
            f"- [ ] **Pin First Comment by `{e.get('pinned_comment_deadline_vn', '')} VN` "
            f"(`{e.get('pinned_comment_deadline_jst', '')} JST`):**"
        )
        lines.append(f"  > {e.get('pinned_comment', '')}")
        lines.append("")

    lines.extend([
        "---",
        "",
        "## After 48 Hours — Gate 6 Self-Learning Loop",
        f"1. Generate intake file: `python tools/growth_kit.py intake-template --batch-id batch_{date_str.replace('-', '_')} --date {date_str} --out truth_48h.json`",
        "2. Fill 48h TikTok/YouTube Studio numbers, then run: `python tools/growth_kit.py diagnose --truth truth_48h.json`",
        "3. Calibrate 45-agent panel memory: `python tools/jp_panel_kit.py score-backtest --verdicts verdicts.json --truth truth_48h.json --update-memory`",
        "",
    ])
    return "\n".join(lines)


def build_truth_48h_template(
    batch_id: str,
    date_str: str,
    slugs_by_channel: dict[str, str] | None = None,
    *,
    playbook: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build an exact Gate 6 `truth_48h.json` template accepted by `tools/jp_panel_kit.py score-backtest --truth ... --update-memory`."""
    pb = playbook if playbook is not None else load_growth_playbook()
    _parse_iso_date(date_str)
    clean_batch = str(batch_id or "").strip()
    if not clean_batch:
        raise ValueError("batch_id must be a non-empty string")

    norm_slugs: dict[str, str] = {}
    for k, v in (slugs_by_channel or {}).items():
        ch = _normalize_channel_id(k)
        if ch:
            norm_slugs[ch] = str(v or "").strip()

    items: list[dict[str, Any]] = []
    for ch in ALL_CHANNELS:
        ch_cfg = (pb.get("channels") or {}).get(ch) or {}
        items.append({
            "cid": ch,
            "channel": ch,
            "format": ch_cfg.get("format", "long_16x9" if ch in ("K06", "K08") else "short_9x16"),
            "issue": None,
            "slug": norm_slugs.get(ch, ""),
            "actual": {
                "views": 0,
                "avg_watch_s": 0.0,
                "full_watch_pct": 0.0,
                "hold_3s_pct": 0.0,
                "likes": 0,
                "comments": 0,
                "shares": 0,
                "saves": 0,
                "follows": 0,
                "quality_flags": [],
                "rank_retention": None,
            },
        })

    return {
        "schema_version": str(pb.get("version") or "8.1"),
        "batch_id": clean_batch,
        "date": date_str,
        "label": f"{clean_batch} ({date_str}) — 48h Ground Truth",
        "items": items,
    }


def _extract_truth_rows(truth_doc: dict[str, Any]) -> list[dict[str, Any]]:
    """Support both Gate 6 `truth_48h.json` (`items` with `actual`) and `CALIBRATION-MEMORY.json` (`records`)."""
    if isinstance(truth_doc.get("items"), list):
        out: list[dict[str, Any]] = []
        for it in truth_doc["items"]:
            if not isinstance(it, dict):
                continue
            actual = it.get("actual") if isinstance(it.get("actual"), dict) else it
            out.append({
                "cid": str(it.get("cid") or it.get("channel") or ""),
                "channel": str(it.get("channel") or it.get("cid") or ""),
                "format": str(it.get("format") or ""),
                "slug": str(it.get("slug") or ""),
                "issue": it.get("issue"),
                "actual": actual,
            })
        return out
    if isinstance(truth_doc.get("records"), list):
        out = []
        for rec in truth_doc["records"]:
            if not isinstance(rec, dict):
                continue
            ch = str(rec.get("channel") or rec.get("cid") or "")
            out.append({
                "cid": ch,
                "channel": ch,
                "format": str(rec.get("format") or ""),
                "slug": str(rec.get("slug") or ""),
                "issue": rec.get("issue"),
                "actual": rec,
            })
        return out
    return []


def diagnose_48h_metrics(
    truth_doc: dict[str, Any],
    *,
    playbook: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run automated 48h KPI root-cause diagnosis on every channel in `truth_48h.json`.

    Flags exact primary bottleneck:
      - `AUDIO_OR_QUALITY_SUPPRESSION`
      - `HOOK_DROP`
      - `MID_DRAG`
      - `NO_COMMENT_CTA`
      - `BREAKOUT_WINNER`
      (plus `STEADY_OPTIMIZE` for healthy non-breakout items, and `PENDING_DATA` for unfilled rows)
    """
    pb = playbook if playbook is not None else load_growth_playbook()
    kpi_cfg = pb.get("kpi_benchmarks_48h") or {}
    matrix_by_code = {
        str(m.get("code")): m
        for m in (kpi_cfg.get("diagnostic_matrix") or [])
        if isinstance(m, dict) and m.get("code")
    }

    rows = _extract_truth_rows(truth_doc)
    diagnosed: list[dict[str, Any]] = []
    bottleneck_counts: dict[str, int] = {}
    hold_3s_vals: list[float] = []
    full_watch_vals: list[float] = []
    total_views = 0

    for row in rows:
        raw_ch = row.get("channel") or row.get("cid") or row.get("slug")
        ch = _normalize_channel_id(raw_ch) or str(raw_ch or "UNKNOWN").upper()
        ch_cfg = (pb.get("channels") or {}).get(ch) or {}
        fmt = row.get("format") or ch_cfg.get("format") or ("long_16x9" if ch in ("K06", "K08") else "short_9x16")
        is_long = fmt == "long_16x9"
        bench = kpi_cfg.get(fmt) or kpi_cfg.get("short_9x16") or {}

        actual = row.get("actual") or {}
        views = int(float(actual.get("views") or 0))
        avg_watch_s = float(actual.get("avg_watch_s") or 0.0)
        full_watch_pct = float(actual.get("full_watch_pct") or 0.0)
        hold_3s_pct = float(actual.get("hold_3s_pct") or 0.0)
        likes = int(float(actual.get("likes") or 0))
        comments = int(float(actual.get("comments") or 0))
        shares = int(float(actual.get("shares") or 0))
        saves = int(float(actual.get("saves") or 0))
        follows = int(float(actual.get("follows") or 0))
        quality_flags = [str(f).strip() for f in (actual.get("quality_flags") or []) if str(f).strip()]

        denom = float(views) if views > 0 else 0.0
        like_rate_pct = round(100.0 * likes / denom, 2) if denom else 0.0
        save_rate_pct = round(100.0 * saves / denom, 2) if denom else 0.0
        comment_rate_pct = round(100.0 * comments / denom, 2) if denom else 0.0
        share_rate_pct = round(100.0 * shares / denom, 2) if denom else 0.0

        h3_crit = float((bench.get("hold_3s_pct") or {}).get("critical_below", 55.0 if is_long else 50.0))
        h3_target = float((bench.get("hold_3s_pct") or {}).get("target", 68.0 if is_long else 62.0))
        aw_crit = float((bench.get("avg_watch_s") or {}).get("critical_below", 90.0 if is_long else 15.0))
        aw_target = float((bench.get("avg_watch_s") or {}).get("target", 150.0 if is_long else 22.0))
        fw_crit = float((bench.get("full_watch_pct") or {}).get("critical_below", 12.0 if is_long else 10.0))
        fw_target = float((bench.get("full_watch_pct") or {}).get("target", 22.0 if is_long else 18.0))
        like_target = float((bench.get("like_rate_pct") or {}).get("target", 4.0 if is_long else 3.5))
        save_target = float((bench.get("save_rate_pct") or {}).get("target", 2.0 if is_long else 1.2))
        cmt_crit = float((bench.get("comment_rate_pct") or {}).get("critical_below", 0.15 if is_long else 0.1))
        cmt_target = float((bench.get("comment_rate_pct") or {}).get("target", 0.4 if is_long else 0.3))
        supp_ceiling = int(bench.get("views_suppression_ceiling") or 250)
        breakout_views = int(bench.get("views_breakout_min") or (2500 if is_long else 3000))

        secondary_signals: list[str] = []
        benchmark_gaps: list[str] = []

        is_pending = (
            views == 0
            and avg_watch_s == 0.0
            and full_watch_pct == 0.0
            and hold_3s_pct == 0.0
            and not quality_flags
        )

        if is_pending:
            bottleneck = "PENDING_DATA"
            severity = "INFO"
            root_cause = "48h metrics have not been populated yet."
            actions = ["Enter 48h TikTok/YouTube Studio metrics into truth_48h.json and re-run diagnose."]
        else:
            total_views += views
            if hold_3s_pct > 0.0:
                hold_3s_vals.append(hold_3s_pct)
            if full_watch_pct > 0.0 or views > 0:
                full_watch_vals.append(full_watch_pct)

            if hold_3s_pct > 0.0 and hold_3s_pct < h3_target:
                benchmark_gaps.append(f"hold_3s {hold_3s_pct:.1f}% < target {h3_target:.1f}%")
            if avg_watch_s < aw_target:
                benchmark_gaps.append(f"avg_watch {avg_watch_s:.1f}s < target {aw_target:.1f}s")
            if full_watch_pct < fw_target:
                benchmark_gaps.append(f"full_watch {full_watch_pct:.1f}% < target {fw_target:.1f}%")
            if views >= 50 and save_rate_pct < save_target:
                benchmark_gaps.append(f"save_rate {save_rate_pct:.2f}% < target {save_target:.2f}%")
            if views >= 50 and comment_rate_pct < cmt_target:
                benchmark_gaps.append(f"comment_rate {comment_rate_pct:.2f}% < target {cmt_target:.2f}%")

            retention_high_for_supp = (
                (full_watch_pct >= 12.0 or avg_watch_s >= 90.0 or (hold_3s_pct >= 58.0 and avg_watch_s >= 75.0))
                if is_long
                else (full_watch_pct >= 11.0 or avg_watch_s >= 14.0 or (hold_3s_pct >= 55.0 and avg_watch_s >= 12.0))
            )
            has_suppression = bool(quality_flags) or (0 < views < supp_ceiling and retention_high_for_supp)
            has_hook_drop = (
                (hold_3s_pct > 0.0 and hold_3s_pct < h3_crit)
                or (hold_3s_pct == 0.0 and avg_watch_s < (35.0 if is_long else 8.0))
            )
            has_mid_drag = (avg_watch_s < aw_crit) or (full_watch_pct < fw_crit)
            has_no_comment_cta = (
                (full_watch_pct >= 18.0 or avg_watch_s >= (120.0 if is_long else 18.0))
                and (comments == 0 or comment_rate_pct < cmt_crit)
            )
            strong_eng = (
                save_rate_pct >= save_target
                or comment_rate_pct >= cmt_target
                or like_rate_pct >= like_target
            )
            is_breakout = (
                not quality_flags
                and (
                    (views >= breakout_views and avg_watch_s >= aw_crit and (comments > 0 or "comments" not in actual))
                    or (
                        views >= (800 if is_long else 1000)
                        and (hold_3s_pct == 0.0 or hold_3s_pct >= h3_target)
                        and avg_watch_s >= aw_target
                        and full_watch_pct >= fw_target
                        and comments > 0
                        and strong_eng
                    )
                )
            )

            if has_suppression:
                bottleneck = "AUDIO_OR_QUALITY_SUPPRESSION"
                if has_hook_drop:
                    secondary_signals.append("SECONDARY_HOOK_DROP")
                if quality_flags:
                    secondary_signals.append(f"PLATFORM_FLAGS:{','.join(quality_flags)}")
            elif has_hook_drop:
                bottleneck = "HOOK_DROP"
                if has_mid_drag:
                    secondary_signals.append("SECONDARY_MID_DRAG")
                if like_rate_pct >= like_target and views >= 50:
                    secondary_signals.append(
                        f"HIGH_RESONANCE_BURIED_BY_HOOK (like_rate={like_rate_pct:.2f}%)"
                    )
            elif has_mid_drag:
                bottleneck = "MID_DRAG"
                if comments == 0 and views >= 100:
                    secondary_signals.append("ZERO_COMMENTS")
            elif is_breakout:
                bottleneck = "BREAKOUT_WINNER"
                if save_rate_pct < save_target:
                    secondary_signals.append("OPPORTUNITY_BOOST_SAVE_NOTE")
                if comment_rate_pct < cmt_target:
                    secondary_signals.append("LOW_COMMENT_VELOCITY")
            elif has_no_comment_cta:
                bottleneck = "NO_COMMENT_CTA"
                if save_rate_pct < save_target and views >= 100:
                    secondary_signals.append("LOW_SAVE_RATE")
            else:
                bottleneck = "STEADY_OPTIMIZE"
                if save_rate_pct < save_target:
                    secondary_signals.append("LOW_SAVE_RATE")
                if comment_rate_pct < cmt_target:
                    secondary_signals.append("LOW_COMMENT_VELOCITY")

            rule = matrix_by_code.get(bottleneck)
            if rule:
                severity = str(rule.get("severity") or "MEDIUM")
                root_cause = str(rule.get("root_cause") or "")
                actions = list(rule.get("exact_fixes") or [])
            else:
                severity = "LOW"
                root_cause = (
                    "Solid baseline retention and active comments without quality flags, "
                    "but below breakout view/save thresholds."
                )
                actions = [
                    "Sharpen 0.0s paradox hook and tighten loop-ending connection to push full_watch_pct toward breakout tier.",
                    "Strengthen Bucket B save-worthy takeaway in caption and test channel's secondary prime JST slot.",
                ]

            if ch == "K13" and "HIGH_RESONANCE_BURIED_BY_HOOK" in " ".join(secondary_signals):
                actions.insert(
                    0,
                    "Preserve emotional theme (strong like rate!), fix Scene-1 text clutter & warm 35mm brightness (luma >= 95).",
                )
            if ch in ("K06", "K08") and bottleneck in ("HOOK_DROP", "MID_DRAG"):
                actions.append(
                    "Verify vertical cover_9x16.png 35% mobile contrast and publish during Fri/Sat/Sun 19:30-22:00 JST prime window."
                )

        bottleneck_counts[bottleneck] = bottleneck_counts.get(bottleneck, 0) + 1
        rec_pin = generate_pinned_comment(ch, playbook=pb) if ch in (pb.get("channels") or {}) else ""

        diagnosed.append({
            "cid": row.get("cid") or ch,
            "channel_id": ch,
            "format": fmt,
            "slug": row.get("slug", ""),
            "bottleneck": bottleneck,
            "severity": severity,
            "root_cause": root_cause,
            "secondary_signals": secondary_signals,
            "metrics": {
                "views": views,
                "hold_3s_pct": hold_3s_pct,
                "avg_watch_s": avg_watch_s,
                "full_watch_pct": full_watch_pct,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "saves": saves,
                "follows": follows,
                "like_rate_pct": like_rate_pct,
                "save_rate_pct": save_rate_pct,
                "comment_rate_pct": comment_rate_pct,
                "share_rate_pct": share_rate_pct,
                "quality_flags": quality_flags,
            },
            "benchmark_gaps": benchmark_gaps,
            "next_batch_actions": actions,
            "recommended_pinned_comment": rec_pin,
        })

    # Build top-level prioritized next-batch action plan
    priority_actions: list[str] = []
    if bottleneck_counts.get("AUDIO_OR_QUALITY_SUPPRESSION", 0) > 0:
        sup_chs = [d["channel_id"] for d in diagnosed if d["bottleneck"] == "AUDIO_OR_QUALITY_SUPPRESSION"]
        priority_actions.append(
            f"[P0 AUDIO/QUALITY] Fix audio SNR05>=13dB / quality flags on {', '.join(sup_chs)} before next upload."
        )
    if bottleneck_counts.get("HOOK_DROP", 0) > 0:
        hk_chs = [d["channel_id"] for d in diagnosed if d["bottleneck"] == "HOOK_DROP"]
        priority_actions.append(
            f"[P1 HOOK/COVER] Overhaul 0-3s hook, Frame-0 motion & 35% mobile covers on {', '.join(hk_chs)}."
        )
    if bottleneck_counts.get("MID_DRAG", 0) > 0:
        md_chs = [d["channel_id"] for d in diagnosed if d["bottleneck"] == "MID_DRAG"]
        priority_actions.append(
            f"[P1 PACING] Enforce Bucket A/B split (60-66s) and 10-15s visual beats on {', '.join(md_chs)}."
        )
    if bottleneck_counts.get("NO_COMMENT_CTA", 0) > 0:
        nc_chs = [d["channel_id"] for d in diagnosed if d["bottleneck"] == "NO_COMMENT_CTA"]
        priority_actions.append(
            f"[P2 COMMENT SEEDING] Enforce 1-focus question CTA + 2-minute pinned comment on {', '.join(nc_chs)}."
        )
    if bottleneck_counts.get("BREAKOUT_WINNER", 0) > 0:
        bw_chs = [d["channel_id"] for d in diagnosed if d["bottleneck"] == "BREAKOUT_WINNER"]
        priority_actions.append(
            f"[SCALE WINNER] Clone hook structure & queue Part 2 sister topics for {', '.join(bw_chs)}."
        )

    diagnosed_count = sum(1 for d in diagnosed if d["bottleneck"] != "PENDING_DATA")
    return {
        "batch_id": str(truth_doc.get("batch_id") or ""),
        "date": str(truth_doc.get("date") or ""),
        "summary": {
            "total_channels": len(diagnosed),
            "diagnosed_channels": diagnosed_count,
            "total_views": total_views,
            "avg_hold_3s_pct": round(sum(hold_3s_vals) / len(hold_3s_vals), 1) if hold_3s_vals else 0.0,
            "avg_full_watch_pct": round(sum(full_watch_vals) / len(full_watch_vals), 1) if full_watch_vals else 0.0,
            "bottleneck_counts": bottleneck_counts,
            "breakout_channels": [d["channel_id"] for d in diagnosed if d["bottleneck"] == "BREAKOUT_WINNER"],
            "critical_channels": [
                d["channel_id"] for d in diagnosed if d["severity"] in ("CRITICAL", "HIGH")
            ],
        },
        "channels": diagnosed,
        "next_batch_priority_actions": priority_actions,
    }


def render_diagnosis_md(diagnosis: dict[str, Any]) -> str:
    """Render a compact Markdown report from `diagnose_48h_metrics` output."""
    s = diagnosis.get("summary") or {}
    lines: list[str] = [
        f"# 48h KPI Diagnosis — `{diagnosis.get('batch_id', '')}` ({diagnosis.get('date', '')})",
        "",
        f"- **Diagnosed:** {s.get('diagnosed_channels', 0)}/{s.get('total_channels', 0)} channels | "
        f"**Total Views:** {s.get('total_views', 0):,} | "
        f"**Avg 3s Hold:** {s.get('avg_hold_3s_pct', 0.0)}% | "
        f"**Avg Full Watch:** {s.get('avg_full_watch_pct', 0.0)}%",
        "",
        "| Channel | Format | Views | 3s Hold | Avg Watch | Full % | Save % | Cmt % | Bottleneck |",
        "| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for c in diagnosis.get("channels") or []:
        m = c.get("metrics") or {}
        lines.append(
            f"| **{c.get('channel_id', '')}** | `{c.get('format', '')}` | {m.get('views', 0):,} "
            f"| {m.get('hold_3s_pct', 0.0):.1f}% | {m.get('avg_watch_s', 0.0):.1f}s "
            f"| {m.get('full_watch_pct', 0.0):.1f}% | {m.get('save_rate_pct', 0.0):.2f}% "
            f"| {m.get('comment_rate_pct', 0.0):.2f}% | `{c.get('bottleneck', '')}` |"
        )
    if diagnosis.get("next_batch_priority_actions"):
        lines.extend(["", "## Next-Batch Priority Actions", ""])
        for act in diagnosis["next_batch_priority_actions"]:
            lines.append(f"- {act}")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI subcommands
# ---------------------------------------------------------------------------

def _cmd_check_caption(args: argparse.Namespace) -> int:
    pb = load_growth_playbook(args.playbook) if args.playbook else load_growth_playbook()
    if args.file:
        caption_text = Path(args.file).read_text(encoding="utf-8")
    elif args.text is not None:
        caption_text = args.text
    else:
        raise SystemExit("Provide either --file <caption.txt> or --text <caption_text>")
    res = audit_caption_seo(args.channel, caption_text, playbook=pb)
    payload = json.dumps(res, ensure_ascii=False, indent=2)
    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if res["pass"] else 1


def _cmd_schedule(args: argparse.Namespace) -> int:
    pb = load_growth_playbook(args.playbook) if args.playbook else load_growth_playbook()
    date_str = args.date or datetime.now(_JST).strftime("%Y-%m-%d")
    items: list[dict[str, Any]] | None = None
    if args.items:
        raw = json.loads(Path(args.items).read_text(encoding="utf-8"))
        items = raw.get("items", raw) if isinstance(raw, dict) else raw
    sched = build_publish_schedule(date_str, items=items, playbook=pb)
    md_text = render_publish_schedule_md(sched)
    json_text = json.dumps(sched, ensure_ascii=False, indent=2) + "\n"
    if args.out_json:
        out_j = Path(args.out_json)
        out_j.parent.mkdir(parents=True, exist_ok=True)
        out_j.write_text(json_text, encoding="utf-8")
    if args.out_md:
        out_m = Path(args.out_md)
        out_m.parent.mkdir(parents=True, exist_ok=True)
        out_m.write_text(md_text, encoding="utf-8")
    print(json_text if args.format == "json" else md_text)
    return 0


def _cmd_intake_template(args: argparse.Namespace) -> int:
    pb = load_growth_playbook(args.playbook) if args.playbook else load_growth_playbook()
    slugs_map: dict[str, str] = {}
    if args.slugs:
        raw = json.loads(Path(args.slugs).read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            for k, v in raw.items():
                slugs_map[str(k)] = str(v)
    for pair in args.slug or []:
        if "=" not in pair:
            raise SystemExit(f"Invalid --slug entry {pair!r}; expected CHANNEL=slug")
        k, v = pair.split("=", 1)
        slugs_map[k.strip()] = v.strip()
    doc = build_truth_48h_template(
        args.batch_id,
        args.date,
        slugs_by_channel=slugs_map or None,
        playbook=pb,
    )
    payload = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(payload, encoding="utf-8")
        print(f"Wrote Gate 6 truth_48h template ({len(doc['items'])} channels) -> {out_p}")
    else:
        print(payload)
    return 0


def _cmd_diagnose(args: argparse.Namespace) -> int:
    pb = load_growth_playbook(args.playbook) if args.playbook else load_growth_playbook()
    truth_doc = json.loads(Path(args.truth).read_text(encoding="utf-8"))
    diag = diagnose_48h_metrics(truth_doc, playbook=pb)
    payload = json.dumps(diag, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out_p = Path(args.out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(payload, encoding="utf-8")
    if args.md_out:
        md_p = Path(args.md_out)
        md_p.parent.mkdir(parents=True, exist_ok=True)
        md_p.write_text(render_diagnosis_md(diag), encoding="utf-8")
    print(payload)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Tokyo Studio v8.1 — Japanese TikTok & YouTube Growth, SEO & 48h Analytics Kit"
    )
    parser.add_argument(
        "--playbook",
        default="",
        help="Optional explicit path to growth_seo_playbook.json",
    )
    sub_common = argparse.ArgumentParser(add_help=False)
    sub_common.add_argument(
        "--playbook",
        default=argparse.SUPPRESS,
        help="Optional explicit path to growth_seo_playbook.json",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cc = sub.add_parser(
        "check-caption",
        parents=[sub_common],
        help="Audit Japanese caption SEO, hashtags (4-5), spam tags, and leaks",
    )
    p_cc.add_argument("--channel", required=True, help="Channel ID (e.g. K01, K05, K10..K14, K08, K06)")
    p_cc.add_argument("--text", default=None, help="Inline Japanese caption text")
    p_cc.add_argument("--file", default="", help="Path to caption .txt file")
    p_cc.add_argument("--json-out", default="", help="Optional path to write JSON audit output")
    p_cc.set_defaults(func=_cmd_check_caption)

    p_sc = sub.add_parser(
        "schedule",
        parents=[sub_common],
        help="Build JST + Vietnam (UTC+7) staggered publishing schedule & checklist",
    )
    p_sc.add_argument("--date", default="", help="Publish date YYYY-MM-DD (defaults to today JST)")
    p_sc.add_argument("--items", default="", help="Optional JSON file with channel/slug/title/caption items")
    p_sc.add_argument("--out-json", default="", help="Optional path to write schedule JSON")
    p_sc.add_argument("--out-md", default="", help="Optional path to write Markdown checklist")
    p_sc.add_argument("--format", choices=["md", "json"], default="md", help="Stdout format (default: md)")
    p_sc.set_defaults(func=_cmd_schedule)

    p_it = sub.add_parser(
        "intake-template",
        parents=[sub_common],
        help="Generate Gate 6 truth_48h.json template for score-backtest",
    )
    p_it.add_argument("--batch-id", required=True, help="Batch ID (e.g. batch_2_2027_01_02)")
    p_it.add_argument("--date", required=True, help="Publish date YYYY-MM-DD")
    p_it.add_argument("--slugs", default="", help="Optional JSON file mapping channel_id -> slug")
    p_it.add_argument("--slug", action="append", default=[], help="Repeatable CHANNEL=slug override")
    p_it.add_argument("--out", default="", help="Optional output path for truth_48h.json")
    p_it.set_defaults(func=_cmd_intake_template)

    p_dg = sub.add_parser(
        "diagnose",
        parents=[sub_common],
        help="Diagnose 48h KPI bottlenecks & next-batch actions from truth_48h.json",
    )
    p_dg.add_argument("--truth", required=True, help="Path to truth_48h.json")
    p_dg.add_argument("--out", default="", help="Optional path to write diagnosis JSON")
    p_dg.add_argument("--md-out", default="", help="Optional path to write diagnosis Markdown")
    p_dg.set_defaults(func=_cmd_diagnose)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
