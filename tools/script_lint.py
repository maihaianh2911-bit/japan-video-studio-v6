"""Tokyo Studio v8.1 — Deterministic Japanese Script Linter (`tools/script_lint.py`).

Zero-hallucination mathematical & linguistic audit for Gate 2 drafts, Phase 4 final rewrites,
and compiled `stories/*.json` files BEFORE spending Gate 3/Gate 4 Cloud render time:
  1. Exact char-budget & estimated spoken duration (`chars / cps` for Short vs Long 16:9).
  2. Hook punch check (0.0s first sentence length <= channel max, zero bloated textbook openers).
  3. Global + channel-specific AI cliché & childish hiragana-escape blacklist check.
  4. TTS homophone trap scanner (`巨大墓`, `人口は約`, `たった1つの道が`, `米〇〇大学`, `1国レベル`, etc.)
     plus coverage check against `data/tts_user_dict.json` & story `tts_reading_map`.
  5. Raw Latin/umlaut foreign-word check on spoken narration (e.g. K06 German/French words).
  6. Rhythmic cadence variety check (flags robotic uniform sentence lengths or excessive `……` pauses).
  7. Caption hygiene check (question CTA, hashtag count 4–6, zero `credits.txt` / cross-channel leak).

Usage:
  python tools/script_lint.py --channel K05 --script-file draft.txt --caption-file cap.txt
  python tools/script_lint.py --story stories/<slug>.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import statistics
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PLAYBOOKS_PATH = ROOT / "data" / "script_playbooks.json"
USER_DICT_PATH = ROOT / "data" / "tts_user_dict.json"

_SENT_SPLIT_RE = re.compile(r"(?<=[。！？!?])(?![」』）)])")
_TAG_RE = re.compile(r"[#＃][^\s#＃]+")
_RAW_UMLAUT_OR_FOREIGN_RE = re.compile(r"[äöüßÄÖÜéèêëàâçîïôûùñ]|[A-Za-z]{4,}")
_ALLOWED_LATIN_TOKENS = {
    "LINE", "SNS", "NHK", "NARA", "TikTok", "YouTube", "GDP", "EEZ", "NATO", "GHQ",
    "ICBM", "UN", "US", "UK", "EU", "NY", "GIS", "DEM", "FP1", "NISA", "iDeCo", "AI",
}
_ELLIPSIS_RE = re.compile(r"……+|\.\.\.+")
_SPEAKER_TAG_RE = re.compile(r"\[(?:夫|妻|母|父|娘|息子|A|B|ナレ|解説)\]")
_HIRAGANA_READING_RE = re.compile(r"^[ぁ-んー]+$")
_RIGID_LISTICLE_RE = re.compile(
    r"理由は(?:大きく)?[2-5２-５二三四五]つあります|まず[1１一]つ目は|[1１一]つ目は.{1,140}?[2２二]つ目は"
)
_GENERIC_COMMENT_BAIT_RE = re.compile(r"コメント(?:欄)?で(?:ぜひ)?教え")
_SERIOUS_POETIC_SAVE_TAIL_RE = re.compile(r"保存して(?:おいて|確認|見返し)")
_SPAM_HASHTAGS = frozenset({
    "#fyp", "#foryou", "#foryoupage", "#おすすめ", "#おすすめにのりたい",
    "#バズりたい", "#拡散希望", "#運営さん大好き", "#伸びろ",
})


def load_script_playbooks(path: Path = PLAYBOOKS_PATH) -> dict[str, Any]:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"global_anti_cliche_blacklist": [], "global_tts_trap_patterns": [], "channels": {}}


def load_tts_user_dict(path: Path = USER_DICT_PATH) -> dict[str, str]:
    if path.is_file():
        doc = json.loads(path.read_text(encoding="utf-8"))
        return dict(doc.get("readings") or {})
    return {}


def _clean_spoken_chars(text: str) -> str:
    s = _SPEAKER_TAG_RE.sub("", text or "")
    return re.sub(r"\s+", "", s)


def _split_sentences(text: str) -> list[str]:
    out: list[str] = []
    for raw_line in (text or "").splitlines():
        ln = _SPEAKER_TAG_RE.sub("", raw_line).strip()
        if not ln:
            continue
        for sent in _SENT_SPLIT_RE.split(ln):
            st = sent.strip()
            if st:
                out.append(st)
    return out


def lint_script(
    channel_id: str,
    script_ja: str,
    *,
    caption_ja: str = "",
    tts_reading_map: dict[str, str] | None = None,
    playbooks: dict[str, Any] | None = None,
    user_dict: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Run deterministic Gate 2 script quality, pacing, TTS-trap, and anti-cliché checks."""
    ch = (channel_id or "").strip().upper()
    pb = playbooks if playbooks is not None else load_script_playbooks()
    ch_cfg = (pb.get("channels") or {}).get(ch) or {}
    is_long = ch_cfg.get("format") == "long_16x9" or ch in ("K06", "K08")
    udict = user_dict if user_dict is not None else load_tts_user_dict()
    rmap = {str(k).strip(): str(v).strip() for k, v in (tts_reading_map or {}).items() if str(k).strip()}

    raw_text = (script_ja or "").strip()
    clean = _clean_spoken_chars(raw_text)
    char_count = len(clean)
    sentences = _split_sentences(raw_text)
    first_sent = sentences[0] if sentences else ""
    first_len = len(_clean_spoken_chars(first_sent))

    # Estimated spoken duration at channel pace (Shorts ~7.4 cps, Longs ~5.5 cps with chapter pauses)
    cps = 5.5 if is_long else 7.4
    est_dur_s = round(char_count / cps, 1) if char_count else 0.0

    errors: list[str] = []
    warnings: list[str] = []

    # 1. Character budget check
    min_c, max_c = ch_cfg.get("char_budget") or ([2050, 2320] if is_long else [455, 505])
    hard_lo = int(min_c * 0.88)
    hard_hi = int(max_c * 1.08)
    if char_count < hard_lo:
        errors.append(f"CHAR_COUNT_TOO_SHORT: {char_count} chars (target {min_c}-{max_c})")
    elif char_count < min_c:
        warnings.append(f"CHAR_COUNT_SLIGHTLY_SHORT: {char_count} chars (target {min_c}-{max_c})")
    if char_count > hard_hi:
        errors.append(f"CHAR_COUNT_BLOATED: {char_count} chars > {hard_hi} (target {min_c}-{max_c}; risks >74.5s Short bloat)")
    elif char_count > max_c:
        warnings.append(f"CHAR_COUNT_SLIGHTLY_LONG: {char_count} chars (target {min_c}-{max_c})")

    # 2. 0.0s Hook punch check
    hook_max = int(ch_cfg.get("hook_max_chars") or (48 if is_long else 38))
    if not first_sent:
        errors.append("HOOK_MISSING: script has no spoken sentences")
    elif first_len > hook_max + 10:
        errors.append(f"HOOK_TOO_LONG: first sentence is {first_len} chars (max {hook_max}; tighten 0.0s punch)")
    elif first_len > hook_max:
        warnings.append(f"HOOK_SLIGHTLY_LONG: first sentence is {first_len} chars (ideal <= {hook_max})")

    # 3. Anti-cliché & channel-banned phrases
    cliches_hit: list[str] = []
    for phrase in (pb.get("global_anti_cliche_blacklist") or []):
        if phrase and phrase in raw_text:
            cliches_hit.append(phrase)
    for phrase in (ch_cfg.get("banned_phrases") or []):
        if phrase and phrase in raw_text and phrase not in cliches_hit:
            cliches_hit.append(phrase)
    if cliches_hit:
        errors.append(f"BANNED_CLICHE_OR_TRAP: {', '.join(cliches_hit)}")

    # 3b. Tokyo Studio v8.2 Method D+ hard anti-listicle & channel-native closing guards
    if _RIGID_LISTICLE_RE.search(raw_text):
        errors.append("RIGID_LISTICLE_TEMPLATE: avoid mechanical '理由は3つあります／1つ目は…2つ目は…' AI template")
    serious_poetic = set(pb.get("serious_poetic_channels") or ["K01", "K06", "K08", "K12", "K13"])
    if _GENERIC_COMMENT_BAIT_RE.search(raw_text):
        # Matches news/custom.py SCRIPT_BAIT_BANNED across all channels so Gate 2 never passes a Gate 4 rejection
        errors.append("SPOKEN_COMMENT_BAIT_BANNED: remove generic 'コメントで教えて' from spoken narration (keep natural question or move to caption)")
    if ch in serious_poetic and _SERIOUS_POETIC_SAVE_TAIL_RE.search(raw_text):
        errors.append(f"SERIOUS_POETIC_CTA_LEAK ({ch}): remove imperative '保存しておいて' from spoken narration; close with program/cinematic resonance")

    # 4. TTS homophone trap scan (finditer so 2nd unprotected occurrence is never missed)
    tts_traps_hit: list[str] = []
    for item in (pb.get("global_tts_trap_patterns") or []):
        pat = item.get("pattern") or ""
        if not pat:
            continue
        for m in re.finditer(pat, raw_text):
            matched_tok = m.group(0)
            if matched_tok in rmap or matched_tok in udict:
                if "は約" not in matched_tok and "巨大墓" not in matched_tok:
                    continue
            hit_str = f"{matched_tok} -> {item.get('fix', '')}"
            if hit_str not in tts_traps_hit:
                tts_traps_hit.append(hit_str)
    if tts_traps_hit:
        errors.append(f"TTS_HOMOPHONE_TRAP: {'; '.join(tts_traps_hit)}")

    # Validate any supplied tts_reading_map values are pure Hiragana
    bad_readings = [
        f"{k}={v}" for k, v in rmap.items()
        if not _HIRAGANA_READING_RE.fullmatch(v)
    ]
    if bad_readings:
        errors.append(f"INVALID_TTS_READING_NON_HIRAGANA: {', '.join(bad_readings[:6])}")

    # 5. Raw foreign/umlaut tokens in spoken script
    foreign_hits: list[str] = []
    for m in _RAW_UMLAUT_OR_FOREIGN_RE.finditer(raw_text):
        tok = m.group(0)
        if tok in _ALLOWED_LATIN_TOKENS or tok in rmap or tok in udict:
            continue
        if tok not in foreign_hits:
            foreign_hits.append(tok)
    if foreign_hits:
        (errors if ch == "K06" else warnings).append(
            f"RAW_FOREIGN_TOKEN_IN_SPOKEN_SCRIPT: {', '.join(foreign_hits[:6])}"
        )

    # 6. Cadence & ellipsis discipline
    ellipsis_cnt = len(_ELLIPSIS_RE.findall(raw_text))
    if ch == "K13" and ellipsis_cnt > 4:
        warnings.append(f"K13_EXCESSIVE_ELLIPSIS: {ellipsis_cnt} occurrences (keep <= 4 to prevent robotic TTS drags)")
    sent_lens = [len(_clean_spoken_chars(s)) for s in sentences if len(_clean_spoken_chars(s)) >= 4]
    sent_std = round(statistics.pstdev(sent_lens), 1) if len(sent_lens) >= 4 else 0.0
    if len(sent_lens) >= 6 and sent_std < 3.2:
        warnings.append(f"MONOTONOUS_CADENCE: sentence length std={sent_std} chars (mix short punchy beats with medium narrative)")

    # 7. Caption checks (if provided)
    if caption_ja and caption_ja.strip():
        cap = caption_ja.strip()
        tags = _TAG_RE.findall(cap)
        if "credits.txt" in cap.lower():
            errors.append("CAPTION_LEAK_CREDITS_TXT")
        if ch == "K11" and ("あなたの県" in cap or "都道府県" in cap):
            errors.append("CAPTION_K11_WORLD_LEAK_PREFECTURE")
        if len(tags) < 3 or len(tags) > 5:
            warnings.append(f"CAPTION_HASHTAG_COUNT: {len(tags)} tags (ideal 4-5)")
        spam_found = [t for t in tags if t.replace("＃", "#").lower() in _SPAM_HASHTAGS]
        if spam_found:
            errors.append(f"CAPTION_SPAM_HASHTAG: {', '.join(spam_found)}")
        if "？" not in cap and "?" not in cap and "🌙" not in cap:
            warnings.append("CAPTION_MISSING_DEBATE_OR_EMOJI_CTA")

    # Compute deterministic hygiene score (0..10)
    score = 10.0 - 1.8 * len(errors) - 0.45 * len(warnings)
    score = round(max(1.0, min(10.0, score)), 2)

    return {
        "channel_id": ch,
        "format": "long_16x9" if is_long else "short_9x16",
        "char_count": char_count,
        "target_char_budget": [min_c, max_c],
        "est_duration_s": est_dur_s,
        "sentence_count": len(sentences),
        "first_sentence_chars": first_len,
        "sentence_len_std": sent_std,
        "errors": errors,
        "warnings": warnings,
        "lint_score": score,
        "pass": len(errors) == 0,
    }


def format_playbook_for_prompt(channel_id: str, playbooks: dict[str, Any] | None = None) -> str:
    """Format channel-specific narrative menu (non-rigid inspiration) & hard negative guardrails for Gate 2 writers."""
    ch = (channel_id or "").strip().upper()
    pb = playbooks if playbooks is not None else load_script_playbooks()
    cfg = (pb.get("channels") or {}).get(ch)
    if not cfg:
        return ""
    beats = "\n".join(f"  - {b}" for b in (cfg.get("retention_beats") or []))
    hooks = "\n".join(f"  - {h}" for h in (cfg.get("hook_archetypes") or []))
    banned = " / ".join(list(cfg.get("banned_phrases") or []) + list(pb.get("global_anti_cliche_blacklist") or []))
    return (
        f"\n【{ch} 演出方針（硬いテンプレ厳禁 — 企画ごとに最適な語り方を自由に設計せよ）】\n"
        f"- チャンネルの声色・空気感: {cfg.get('tone_ja', '')}\n"
        f"- 絶対ガードレール（ここだけ厳守）: 冒頭1文は原則{cfg.get('hook_max_chars', 38)}文字以内の瞬発力／AI常套句・地雷語禁止（{banned}）\n"
        f"- 構成リズムの参考例（※義務ではない！このネタに一番刺さる独自構成・時系列・対話・証言・逆算型を自由に選んでよい）:\n{beats}\n"
        f"- フック発想の参考例（コピー厳禁・ネタ固有の切り口を作れ）:\n{hooks}\n"
        f"- 余韻のヒント: {cfg.get('loop_ending_guidance', '')}\n"
    )


def _infer_channel_from_story(story: dict[str, Any]) -> str:
    st = str(story.get("style") or "").lower()
    if st == "magazine":
        return "K01"
    if st == "fushi":
        return "K05"
    if st == "misuteri":
        return "K10"
    if st == "kotoba":
        return "K12"
    if st == "otona":
        return "K13"
    if st == "chiri":
        sc_ch = str((story.get("chiri") or {}).get("scope") or "").strip().lower()
        return {"world": "K11", "infra": "K15", "rekishi_map": "K16", "bousai": "K17"}.get(sc_ch, "K14")
    if st == "rekishi":
        return "K06" if str((story.get("rekishi") or {}).get("theme") or "").lower() == "sekaishi" else "K08"
    return "K01"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--channel", default="", help="Channel ID (K01..K14)")
    ap.add_argument("--script-file", type=Path, help="Plain text Japanese script file")
    ap.add_argument("--caption-file", type=Path, help="Optional caption file")
    ap.add_argument("--story", type=Path, help="Compiled stories/<slug>.json file")
    args = ap.parse_args()

    if args.story and args.story.is_file():
        doc = json.loads(args.story.read_text(encoding="utf-8"))
        ch = args.channel or _infer_channel_from_story(doc)
        lines: list[str] = []
        for sc in doc.get("scenes") or []:
            for ln in sc.get("lines") or []:
                t = ln.get("text") if isinstance(ln, dict) else str(ln)
                if t:
                    lines.append(t.strip())
        script_txt = "\n".join(lines)
        cap_p = args.caption_file or (ROOT / "captions" / f"{args.story.stem}.txt")
        cap_txt = cap_p.read_text(encoding="utf-8") if cap_p.is_file() else ""
        res = lint_script(ch, script_txt, caption_ja=cap_txt, tts_reading_map=doc.get("tts_reading_map"))
    elif args.script_file and args.script_file.is_file():
        script_txt = args.script_file.read_text(encoding="utf-8")
        cap_txt = args.caption_file.read_text(encoding="utf-8") if (args.caption_file and args.caption_file.is_file()) else ""
        res = lint_script(args.channel or "K01", script_txt, caption_ja=cap_txt)
    else:
        ap.error("Provide --story <file.json> or --script-file <file.txt>")

    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
