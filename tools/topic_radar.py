"""Tokyo Studio v8.0 — Deterministic Gate 1 Topic Dedup & Brief Prep CLI (`tools/topic_radar.py`).

Audits candidate Japanese video topics against `DA-LAM.md` and all existing `stories/*.json` titles/slugs
using character-bigram Jaccard + Japanese content-token overlap to guarantee 0% duplicate topics BEFORE
spending Gate 2 tournament compute, and outputs a clean `topics.json` ready for `jp_panel_kit.py prepare-tournament`.

Usage:
  python tools/topic_radar.py --candidates raw_topics.json --out topics.json
  python tools/topic_radar.py --from-bank data/viral_topic_bank.json --pick-batch 1 --out topics.json
  python tools/topic_radar.py --check "沖縄返還 密約 佐藤栄作" --channel K01
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
_NON_JA_RE = re.compile(r"[^\u3040-\u30ff\u4e00-\u9fff々]+")
_YEAR_PREFIX_RE = re.compile(r"[0-9０-９一二三四五六七八九十百千]+(?:年間?|か月|ヶ月|ヵ月|月|日|世紀|年代)")
_KW_RE = re.compile(r"[一-龥々]{2,}|[ァ-ヴー]{3,}")


def _norm_ja(text: str) -> str:
    cleaned = _YEAR_PREFIX_RE.sub("", (text or "").strip())
    return _NON_JA_RE.sub("", cleaned)


def _bigrams(text: str) -> set[str]:
    s = _norm_ja(text)
    if len(s) < 2:
        return {s} if s else set()
    return {s[i : i + 2] for i in range(len(s) - 1)}


def _keywords(text: str) -> set[str]:
    cleaned = _YEAR_PREFIX_RE.sub(" ", text or "")
    return {m.group(0).lower() for m in _KW_RE.finditer(cleaned) if len(m.group(0)) >= 2}


def load_existing_topics(root: Path = ROOT) -> list[dict[str, str]]:
    """Collect all historical topic titles from `DA-LAM.md` and `stories/*.json`."""
    records: list[dict[str, str]] = []
    dalam = root / "DA-LAM.md"
    if dalam.is_file():
        cur_ch = ""
        for ln in dalam.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = ln.strip()
            if not s:
                continue
            if s.startswith("#"):
                m_hdr = re.search(r"K(?:ênh|enh)?\s*0?(\d{1,2})\b", s, re.I)
                if m_hdr:
                    cur_ch = f"K{int(m_hdr.group(1)):02d}"
                continue
            # Parse ONLY markdown table data rows (skip headers/separators & prose descriptions)
            if not s.startswith("|") or set(s) <= {"-", "|", ":", " "}:
                continue
            cols = [c.strip() for c in s.strip("|").split("|")]
            if len(cols) < 2 or cols[0].lower() in ("#", "stt", "ngày", "date", "kênh", "channel", "---"):
                continue
            if all(re.fullmatch(r":?-+:?", c or "-") for c in cols):
                continue
            # Detect channel tag in row first, else fall back to current section heading
            m_ch = re.search(r"\bK(\d{2})\b|kenh(\d{2})", s, re.I)
            ch = f"K{(m_ch.group(1) or m_ch.group(2))}" if m_ch else cur_ch
            # Keep Japanese title columns & slug, skip Vietnamese prose descriptions when present
            ja_parts = [c for c in cols if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", c)]
            title_clean = " ".join(ja_parts) if ja_parts else " ".join(cols[:2])
            if title_clean.strip():
                records.append({"source": "DA-LAM.md", "channel": ch, "title": title_clean.strip()})
    stories_dir = root / "stories"
    if stories_dir.is_dir():
        for sp in sorted(stories_dir.glob("*.json")):
            if sp.stem.startswith("mau-"):
                continue
            try:
                d = json.loads(sp.read_text(encoding="utf-8"))
            except Exception:
                continue
            m_ch = re.search(r"(?:kenh|k)(\d{2})", sp.stem, re.I)
            ch = f"K{m_ch.group(1)}" if m_ch else ""
            title = f"{d.get('title', '')} {d.get('masthead', '')} {sp.stem}".strip()
            records.append({"source": sp.name, "channel": ch, "title": title})
    return records


def topic_similarity(candidate: str, existing: str) -> float:
    """Combined Japanese character-bigram Jaccard & key-compound overlap in [0.0, 1.0]."""
    bg_a, bg_b = _bigrams(candidate), _bigrams(existing)
    jacc = (len(bg_a & bg_b) / len(bg_a | bg_b)) if (bg_a and bg_b) else 0.0
    kw_a, kw_b = _keywords(candidate), _keywords(existing)
    kw_ov = (len(kw_a & kw_b) / max(1, min(len(kw_a), len(kw_b)))) if (kw_a and kw_b) else 0.0
    return round(max(jacc, 0.60 * kw_ov + 0.40 * jacc), 3)


def audit_candidates(
    candidates: list[dict],
    existing: list[dict[str, str]] | None = None,
    *,
    threshold: float = 0.42,
    root: Path = ROOT,
) -> dict:
    """Check candidate topics against historical archive; return accepted + rejected duplicates."""
    hist = existing if existing is not None else load_existing_topics(root)
    accepted: list[dict] = []
    rejected: list[dict] = []
    for item in candidates:
        ch = str(item.get("channel_id") or item.get("channel") or "").strip().upper()
        brief = str(item.get("topic_brief") or item.get("title") or "").strip()
        best_sim = 0.0
        best_hit: dict | None = None
        for rec in hist:
            # Give slight extra scrutiny when matching within the same channel
            sim = topic_similarity(brief, rec["title"])
            if ch and rec.get("channel") and rec["channel"] == ch:
                sim = min(1.0, round(sim * 1.12, 3))
            if sim > best_sim:
                best_sim = sim
                best_hit = rec
        if best_sim >= threshold and best_hit is not None:
            rejected.append({
                "channel_id": ch,
                "topic_brief": brief,
                "similarity": best_sim,
                "matched_source": best_hit["source"],
                "matched_title": best_hit["title"][:120],
            })
        else:
            clean_item = dict(item)
            if ch:
                clean_item["channel_id"] = ch
            clean_item["topic_brief"] = brief
            clean_item["max_historical_similarity"] = best_sim
            accepted.append(clean_item)
    return {
        "threshold": threshold,
        "accepted_count": len(accepted),
        "rejected_count": len(rejected),
        "accepted": accepted,
        "rejected": rejected,
    }


def pick_batch_from_bank(
    bank_path: Path,
    batch_priority: int = 1,
    *,
    channels: list[str] | None = None,
    threshold: float = 0.42,
    root: Path = ROOT,
) -> dict:
    """Pick 1 non-duplicate topic per channel from `data/viral_topic_bank.json` prioritized by `batch_priority`.

    If the primary priority item for a channel collides with `DA-LAM.md` / `stories/*.json`, automatically
    falls back to the next highest-priority unused topic in that channel!
    """
    raw_doc = json.loads(bank_path.read_text(encoding="utf-8"))
    all_items = raw_doc if isinstance(raw_doc, list) else (raw_doc.get("topics") or [])
    hist = load_existing_topics(root)
    target_chs = [c.strip().upper() for c in (channels or ["K01", "K05", "K10", "K11", "K12", "K13", "K14", "K08", "K06"])]

    by_ch: dict[str, list[dict]] = {}
    for it in all_items:
        ch = str(it.get("channel_id") or "").strip().upper()
        if ch:
            by_ch.setdefault(ch, []).append(it)

    selected: list[dict] = []
    skipped_dups: list[dict] = []
    missing_channels: list[str] = []
    for ch in target_chs:
        pool = by_ch.get(ch) or []
        # Sort forward-first: exact batch_priority -> next higher unused priorities (p > batch_priority) -> earlier fallback
        pool_sorted = sorted(
            pool,
            key=lambda x: (
                0 if int(x.get("batch_priority", 99)) >= int(batch_priority) else 1,
                (int(x.get("batch_priority", 99)) - int(batch_priority))
                if int(x.get("batch_priority", 99)) >= int(batch_priority)
                else (int(batch_priority) - int(x.get("batch_priority", 99))),
                -float(x.get("viral_score_est", 0.0)),
            ),
        )
        picked = None
        for cand in pool_sorted:
            probe_txt = f"{cand.get('title_ja', '')} {cand.get('topic_brief', '')}".strip()
            res = audit_candidates([{"channel_id": ch, "topic_brief": probe_txt}], existing=hist, threshold=threshold, root=root)
            if res["accepted_count"] == 1:
                picked = dict(cand)
                picked["channel_id"] = ch
                picked["max_historical_similarity"] = res["accepted"][0]["max_historical_similarity"]
                break
            skipped_dups.append(res["rejected"][0])
        if picked is not None:
            selected.append(picked)
        else:
            missing_channels.append(ch)
    return {
        "bank_path": str(bank_path),
        "batch_priority": int(batch_priority),
        "selected_count": len(selected),
        "missing_channels": missing_channels,
        "skipped_duplicates_count": len(skipped_dups),
        "topics": selected,
        "skipped_duplicates": skipped_dups,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--candidates", type=Path, help="JSON list of {channel_id, topic_brief, fact_pack?}")
    ap.add_argument("--from-bank", type=Path, help="Pick 1 clean topic per channel from data/viral_topic_bank.json")
    ap.add_argument("--pick-batch", type=int, default=1, help="Target batch_priority (1..10) when using --from-bank")
    ap.add_argument("--check", default="", help="Quick single-topic duplicate check string")
    ap.add_argument("--channel", default="", help="Optional channel ID for --check")
    ap.add_argument("--threshold", type=float, default=0.42, help="Duplicate similarity cutoff (default: 0.42)")
    ap.add_argument("--out", type=Path, help="Optional output path for clean topics.json (accepted list)")
    args = ap.parse_args()

    if args.check:
        res = audit_candidates([{"channel_id": args.channel, "topic_brief": args.check}], threshold=args.threshold)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 1 if res["rejected_count"] > 0 else 0

    if args.from_bank:
        if not args.from_bank.is_file():
            raise FileNotFoundError(f"Topic bank file not found: {args.from_bank}")
        picked = pick_batch_from_bank(args.from_bank, batch_priority=args.pick_batch, threshold=args.threshold)
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(picked["topics"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(picked, ensure_ascii=False, indent=2))
        return 0 if not picked["missing_channels"] else 1

    if not args.candidates or not args.candidates.is_file():
        ap.error("Provide --candidates <file.json>, --from-bank <bank.json>, or --check <topic>")
    raw = json.loads(args.candidates.read_text(encoding="utf-8"))
    cand_list = raw if isinstance(raw, list) else (raw.get("topics") or raw.get("candidates") or [])
    res = audit_candidates(cand_list, threshold=args.threshold)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res["accepted"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 1 if res["rejected_count"] > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
