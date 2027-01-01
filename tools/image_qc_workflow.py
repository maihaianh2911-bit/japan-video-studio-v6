"""Tokyo Studio v7.0 — Gate 3 Pre-Render Image & Cultural Accuracy QC Workflow (`tools/image_qc_workflow.py`).

Executed via the Antigravity `run_workflow` tool BEFORE spending Cloud render time (`stage: "render"`).
Reads a spec JSON prepared by `tools/jp_panel_kit.py prepare-image-qc` and runs each channel's
Dedicated Specialist Director against `find/sheet_*.jpg` or AI art contact sheets in gentle
micro-batches (`max_concurrent=2`, `resume=True`) to catch anachronisms, broken AI Japanese text,
Western interiors, face drift, or unusable shots before rendering MP4.

Args:
  spec_path (str, required): Path to Gate 3 spec JSON prepared by `jp_panel_kit.py prepare-image-qc`.
  out_path (str, required): Path where structured Gate 3 image QC verdicts will be written.
  director_model (str, optional): Model tier for Specialist Directors (default: "inherit").
  max_concurrent (int, optional): Max simultaneous image QC agents (default: 2).
  resume (bool, optional): Skip channels already completed in out_path checkpoint (default: True).
  max_seconds (int, optional): Outer wall-clock safety cap in seconds (default: 1200).
"""
import json
import os
import time
from pathlib import Path

spec_path = Path(args["spec_path"])
out_path = Path(args["out_path"])
director_model = args.get("director_model", "inherit")
max_concurrent = max(1, int(args.get("max_concurrent", 2)))
resume = bool(args.get("resume", True))
max_seconds = int(args.get("max_seconds", 1200))
WORKFLOW_START = time.monotonic()

spec = json.loads(spec_path.read_text(encoding="utf-8"))
all_jobs = spec.get("jobs") or []


def _job_key(job):
    jid = str(job.get("job_id") or "").strip()
    if jid:
        return jid
    ch = str(job["channel_id"])
    sp = str(job.get("sheet_path") or "")
    return f"{ch}:{Path(sp).name}" if sp else ch


# Ensure every job in all_jobs has a distinct key even if an older spec lacked job_id
_seen_keys = {}
for _j in all_jobs:
    _base = _job_key(_j)
    _cnt = _seen_keys.get(_base, 0) + 1
    _seen_keys[_base] = _cnt
    _j["_key"] = _base if _cnt == 1 else f"{_base}#{_cnt}"

# Fail fast if any target sheet image is missing or empty before spending agent turns
_missing_sheets = []
for _j in all_jobs:
    if "sheet_paths" in _j and _j["sheet_paths"] is not None:
        _raw_paths = _j["sheet_paths"]
        _paths = [str(p).strip() for p in (_raw_paths if isinstance(_raw_paths, list) else [_raw_paths]) if str(p).strip()]
    else:
        _sp = str(_j.get("sheet_path") or "").strip()
        _paths = [_sp] if _sp else []
    if not _paths:
        _missing_sheets.append(f"{_j['_key']}: no sheet_path/sheet_paths specified")
        continue
    for _p in _paths:
        if not Path(_p).is_file():
            _missing_sheets.append(f"{_j['_key']}: {_p}")
if _missing_sheets:
    raise FileNotFoundError("Gate 3 sheet file(s) missing before workflow start: " + "; ".join(_missing_sheets))

results = {}
errors = []

if resume and out_path.is_file():
    try:
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        results = prev.get("results") or {}
        errors = list(prev.get("errors") or [])
        log(f"Resumed Gate 3 checkpoint from {out_path} ({len(results)} sheet job(s) done).")
    except Exception as exc:
        backup = out_path.with_name(f"{out_path.name}.corrupt.{int(time.time())}")
        try:
            backup.write_bytes(out_path.read_bytes())
        except Exception:
            pass
        raise RuntimeError(f"Gate 3 checkpoint {out_path} is corrupt (backed up to {backup}): {exc}") from exc

_ch_counts = {}
for _j in all_jobs:
    _ch_counts[_j["channel_id"]] = _ch_counts.get(_j["channel_id"], 0) + 1

_rerun_set = {
    str(c).strip().upper()
    for c in (args.get("rerun_channels") or args.get("channel_ids") or [])
    if str(c).strip()
}


def _sheet_sig(job) -> str:
    """Compute mtime_ns+size fingerprint of all sheet images so regenerating a rejected sheet auto-invalidates cache."""
    if "sheet_paths" in job and job["sheet_paths"] is not None:
        raw_p = job["sheet_paths"]
        paths = [str(p).strip() for p in (raw_p if isinstance(raw_p, list) else [raw_p]) if str(p).strip()]
    else:
        sp = str(job.get("sheet_path") or "").strip()
        paths = [sp] if sp else []
    bits = []
    for p_str in sorted(paths):
        try:
            st = Path(p_str).stat()
            bits.append(f"{Path(p_str).name}:{st.st_size}:{st.st_mtime_ns}")
        except OSError:
            bits.append(f"{Path(p_str).name}:missing")
    return "|".join(bits)


def _resolved_result(job):
    val = results.get(job["_key"])
    if isinstance(val, dict):
        return val
    # Backward compatibility with single-sheet legacy checkpoints keyed by bare channel_id
    if _ch_counts.get(job["channel_id"], 0) == 1:
        legacy = results.get(job["channel_id"])
        if isinstance(legacy, dict):
            return legacy
    return None


def _is_done(job):
    if _rerun_set and str(job.get("channel_id") or "").strip().upper() in _rerun_set:
        return False
    prev = _resolved_result(job)
    if prev is None:
        return False
    prev_sig = prev.get("_sheet_sig")
    if prev_sig and prev_sig != _sheet_sig(job):
        return False
    return True


pending = [j for j in all_jobs if not _is_done(j)]
log(f"Gate 3 Image QC: {len(pending)} pending / {len(all_jobs)} total (max_concurrent={max_concurrent})")


def flush():
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(f"{out_path.name}.{os.getpid()}.{time.time_ns()}.tmp")
    tmp_path.write_text(
        json.dumps({"spec_path": str(spec_path), "results": results, "errors": errors}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    os.replace(tmp_path, out_path)


async def run_one(job):
    ch = job["channel_id"]
    jkey = job["_key"]
    for attempt in range(2):
        attempt_start = time.monotonic()
        try:
            res = await with_budget(
                lambda: agent(
                    prompt=job["prompt"],
                    schema=job["schema"],
                    role=job["role"] if attempt == 0 else f"{job['role']} (Retry)",
                    model=director_model,
                ),
                max_seconds=300,
            )
            if not isinstance(res, dict):
                raise ValueError(f"Gate 3 {jkey} returned non-dict verdict")
            res["channel_id"] = ch
            res["_sheet_sig"] = _sheet_sig(job)
            results[jkey] = res
            errors[:] = [
                e for e in errors
                if e.get("job_id") != jkey
                and not (e.get("job_id") is None and e.get("channel_id") == ch and _ch_counts.get(ch, 0) == 1)
            ]
            flush()
            return {"ok": True, "job_id": jkey, "channel_id": ch, "verdict": res.get("verdict")}
        except BudgetExceeded:
            if (time.monotonic() - WORKFLOW_START) >= max_seconds - 15 or (time.monotonic() - attempt_start) < 290:
                raise
            if attempt == 0:
                log(f"WARN Gate 3 {jkey} timed out, retrying once...")
                continue
            errors[:] = [
                e for e in errors
                if e.get("job_id") != jkey and not (e.get("job_id") is None and e.get("channel_id") == ch)
            ]
            errors.append({"job_id": jkey, "channel_id": ch, "error": "timeout"})
            flush()
            return {"ok": False, "job_id": jkey, "channel_id": ch, "error": "timeout"}
        except Exception as exc:
            log(f"WARN Gate 3 {jkey} attempt {attempt + 1} failed: {exc}")
            if attempt == 1:
                errors[:] = [
                    e for e in errors
                    if e.get("job_id") != jkey and not (e.get("job_id") is None and e.get("channel_id") == ch)
                ]
                errors.append({"job_id": jkey, "channel_id": ch, "error": str(exc)})
                flush()
                return {"ok": False, "job_id": jkey, "channel_id": ch, "error": str(exc)}


async def execute_all(scope):
    if not pending:
        log("All Gate 3 image audits already completed in checkpoint.")
        return []
    phase(f"Gate 3 — Pre-Render Image & Cultural Accuracy QC (max_concurrent={max_concurrent})")
    chunks = [pending[i : i + max_concurrent] for i in range(0, len(pending), max_concurrent)]
    nested = await pipeline(
        chunks,
        lambda batch: parallel(batch, run_one) if len(batch) > 1 else run_one(batch[0]),
    )
    outcomes = []
    for item in nested:
        if isinstance(item, list):
            outcomes.extend(item)
        else:
            outcomes.append(item)
    log("Gate 3 total tokens:", tokens_used(scope))
    return outcomes


try:
    all_outcomes = await with_budget(
        execute_all,
        max_agents=max(4, len(pending) * 2 + 2),
        max_seconds=max_seconds,
    )
except BudgetExceeded:
    log("WARN outer Gate 3 budget reached — partial checkpoint preserved cleanly.")
finally:
    # Prune stale legacy bare-channel errors once all active jobs for that channel succeeded
    for _ch in set(_ch_counts.keys()):
        if all(_is_done(_j) for _j in all_jobs if _j["channel_id"] == _ch):
            errors[:] = [e for e in errors if not (e.get("job_id") is None and e.get("channel_id") == _ch)]
    flush()

active_results = {j["_key"]: _resolved_result(j) for j in all_jobs if _resolved_result(j) is not None}
must_regen = [
    k for k, r in sorted(active_results.items())
    if r.get("must_regenerate_before_render") or str(r.get("verdict") or "").upper() in ("REVISE", "KILL")
]
active_job_ids = {j["_key"] for j in all_jobs}
active_errors = [e for e in errors if (e.get("job_id") in active_job_ids) or (e.get("job_id") is None and e.get("channel_id") in _ch_counts)]
log(f"Gate 3 complete: {len(active_results)}/{len(all_jobs)} audited, must_regenerate={must_regen}")
print(json.dumps({"completed": len(active_results), "total": len(all_jobs), "must_regenerate": must_regen, "errors": len(active_errors)}))
