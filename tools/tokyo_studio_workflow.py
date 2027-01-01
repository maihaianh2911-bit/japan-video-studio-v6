"""Tokyo Studio v6.5 — Gentle Throttled Multi-Agent Workflow (`tools/tokyo_studio_workflow.py`).

Executed via the Antigravity `run_workflow` tool. Reads a zero-leakage jobs JSON prepared by
`tools/jp_panel_kit.py prepare-blind-jobs` and evaluates completely isolated Japanese Audience
Persona agents + Channel Specialist Directors in gentle, bounded micro-batches with automatic
disk checkpointing and resume support — preserving 100% blind isolation and scoring accuracy
while keeping local RAM/CPU usage low on 16 GB / 4-core machines.

Args:
  jobs_path (str, required): Absolute path to jobs JSON prepared by jp_panel_kit.py.
  out_path (str, required): Absolute path where structured verdicts JSON will be written.
  persona_model (str, optional): Model tier for Japanese audience personas (default: "inherit").
  director_model (str, optional): Model tier for Specialist Directors (default: "inherit").
  max_concurrent (int, optional): Max simultaneous Short 9:16 agents (default: 2).
  long_max_concurrent (int, optional): Max simultaneous Long 16:9 agents (default: 1).
  candidate_ids (list[str], optional): Optional subset of candidate_ids to run in this wave.
  tier (str, optional): "all" | "director_only" | "personas_only" | "triage" (default: "triage").
      In "triage" mode (Two-Tier Director Triage), runs Specialist Directors FIRST and launches
      Japanese Audience Personas ONLY for Director-approved candidates (>=7.5 Short / >=7.8 Long, 0 critical_flags).
  triage_min_director_score (float, optional): Override Director floor for triage survival.
  resume (bool, optional): Skip jobs already completed in out_path checkpoint (default: True).
  max_seconds (int, optional): Wall-clock safety cap in seconds (default: 3600).
  per_agent_seconds (int, optional): Per-agent wall-clock cap in seconds (default: 600).
"""
import asyncio
import json
import os
import time
from pathlib import Path

jobs_path = Path(args["jobs_path"])
out_path = Path(args["out_path"])
persona_model = args.get("persona_model", "inherit")
director_model = args.get("director_model", "inherit")
max_concurrent = max(1, int(args.get("max_concurrent", 2)))
long_max_concurrent = max(1, int(args.get("long_max_concurrent", 1)))
tier = str(args.get("tier", "triage")).strip().lower()
triage_min_override = args.get("triage_min_director_score")
candidate_filter = {str(x).strip().upper() for x in (args.get("candidate_ids") or []) if str(x).strip()}
rerun_filter = {str(x).strip().upper() for x in (args.get("rerun_candidates") or args.get("force_candidates") or []) if str(x).strip()}
resume = bool(args.get("resume", True))
max_seconds = int(args.get("max_seconds", 3600))
per_agent_seconds = int(args.get("per_agent_seconds", 600))

WORKFLOW_START = time.monotonic()
FLUSH_LOCK = asyncio.Lock()

doc = json.loads(jobs_path.read_text(encoding="utf-8"))
all_jobs = doc["jobs"]

# Cloud-to-Local Path Rebase (Tokyo Studio v8.3.1):
# When `blind_jobs.json` was prepared on a Cloud Linux runner (`/home/runner/work/.../packets`) and downloaded
# alongside `packets/` on a local Windows/macOS host, rewrite embedded prompt media paths automatically so
# subagent `read_file` calls resolve cleanly without manual path surgery.
_recorded_pkts = str(doc.get("packets_dir") or "").strip()
_local_pkts_dir = (jobs_path.parent / "packets").resolve()
if _recorded_pkts and _local_pkts_dir.is_dir() and not Path(_recorded_pkts).is_dir():
    _local_pkts_posix = str(_local_pkts_dir).replace("\\", "/")
    _recorded_posix = _recorded_pkts.replace("\\", "/")
    for _j in all_jobs:
        _pr = _j.get("prompt") or ""
        if _recorded_pkts in _pr:
            _pr = _pr.replace(_recorded_pkts, _local_pkts_posix)
        if _recorded_posix in _pr:
            _pr = _pr.replace(_recorded_posix, _local_pkts_posix)
        _j["prompt"] = _pr
    log(f"Rebased Cloud runner packets_dir ({_recorded_pkts}) -> local {_local_pkts_posix}")

objective = dict(doc.get("objective", {}))
format_map = dict(doc.get("format_map", {}))
channel_map = dict(doc.get("channel_map", {}))
panel_mode = str(doc.get("panel_mode") or "full")
expected_personas = int(doc.get("expected_personas") or (2 if panel_mode == "lean" else 4))
calibration_notes_applied = bool(doc.get("calibration_notes_applied", False))
triage_rejected = {}

raw = {}
errors = []


def _matches_filter(cid, ch, filt):
    if not filt:
        return True
    return str(cid).strip().upper() in filt or str(ch or "").strip().upper() in filt


def _obj_sig(obj):
    if not isinstance(obj, dict):
        return None
    eb = obj.get("ebur128") or {}
    pcm = obj.get("pcm_audio") or {}
    mot = obj.get("motion") or {}
    cov = obj.get("cover_mobile35") or {}
    pac = obj.get("pacing") or {}
    return (
        obj.get("duration_s"),
        eb.get("integrated_lufs"),
        eb.get("true_peak_dbtp"),
        pcm.get("speech_to_bed_snr_db"),
        mot.get("delta_0_06s"),
        mot.get("delta_0_14s"),
        mot.get("frame0_mean_luma"),
        mot.get("mid_mean_luma"),
        cov.get("mean_luma"),
        cov.get("white_void_ratio"),
        cov.get("mobile35_edge_energy"),
        cov.get("mobile35_contrast_std"),
        pac.get("script_chars"),
        tuple(obj.get("caption_issues") or ()),
        tuple(obj.get("auto_flags") or ()),
    )


# Always preserve non-selected candidates when re-auditing a subset (even if resume=False)
should_load_prev = out_path.is_file() and (resume or bool(candidate_filter) or bool(rerun_filter))
if should_load_prev:
    try:
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        raw = prev.get("raw") or {}
        errors = list(prev.get("errors") or [])
        prev_obj = prev.get("objective") or {}
        prev_ch_map = prev.get("channel_map") or {}
        for k, v in prev_obj.items():
            objective.setdefault(k, v)
        for k, v in (prev.get("format_map") or {}).items():
            format_map.setdefault(k, v)
        for k, v in prev_ch_map.items():
            channel_map.setdefault(k, v)
        if not calibration_notes_applied and prev.get("calibration_notes_applied"):
            calibration_notes_applied = True

        # Invalidate selected candidates if explicitly forced (rerun_candidates or subset resume=False),
        # if channel routing changed, OR if the candidate's audio/visual/cover/caption telemetry changed.
        invalidated = []
        for cid in list(raw.keys()):
            ch = channel_map.get(cid, "")
            explicit_clear = (not resume and bool(candidate_filter) and _matches_filter(cid, ch, candidate_filter)) or (
                bool(rerun_filter) and _matches_filter(cid, ch, rerun_filter)
            )
            ch_changed = (
                cid in doc.get("channel_map", {})
                and cid in prev_ch_map
                and doc["channel_map"][cid] != prev_ch_map[cid]
            )
            obj_changed = (
                cid in doc.get("objective", {})
                and cid in prev_obj
                and _obj_sig(doc["objective"][cid]) != _obj_sig(prev_obj[cid])
            )
            if explicit_clear or ch_changed or obj_changed:
                raw.pop(cid, None)
                errors = [e for e in errors if e.get("candidate_id") != cid]
                invalidated.append(cid)
        if invalidated:
            log(f"Invalidated prior verdicts for re-audit: {sorted(invalidated)} (preserved {len(raw)} other candidate(s)).")
        log(f"Loaded checkpoint from {out_path} ({len(raw)} candidate(s) retained).")
    except Exception as exc:
        backup = out_path.with_name(f"{out_path.name}.corrupt.{int(time.time())}")
        try:
            backup.write_bytes(out_path.read_bytes())
        except Exception:
            pass
        raise RuntimeError(f"Gate 5 checkpoint {out_path} is corrupt (backed up to {backup}): {exc}") from exc


def _is_done(job):
    bucket = raw.get(job["candidate_id"])
    if not bucket:
        return False
    if job["kind"] == "director":
        d = bucket.get("director")
        return isinstance(d, dict) and d.get("persona_id") == job["persona_id"]
    done_pids = {p.get("persona_id") for p in bucket.get("personas", []) if isinstance(p, dict)}
    return job["persona_id"] in done_pids


selected_jobs = [
    j for j in all_jobs
    if _matches_filter(j["candidate_id"], j.get("channel_id") or channel_map.get(j["candidate_id"], ""), candidate_filter)
]
selection_warning = ""
if candidate_filter and not selected_jobs:
    avail = sorted({f"{j['candidate_id']}({j.get('channel_id', '?')})" for j in all_jobs})
    selection_warning = f"candidate_ids filter {sorted(candidate_filter)} matched 0 jobs! Available: {avail}"
    log(f"WARN {selection_warning}")

pending_jobs = [j for j in selected_jobs if not _is_done(j)]
skipped_count = len(selected_jobs) - len(pending_jobs)

log(
    f"Selected {len(selected_jobs)} jobs ({len(pending_jobs)} pending, {skipped_count} resumed/skipped) | "
    f"throttle: short={max_concurrent}, long={long_max_concurrent}"
)


def flush_checkpoint_sync():
    payload = {
        "jobs_path": str(jobs_path),
        "panel_mode": panel_mode,
        "expected_personas": expected_personas,
        "tier": tier,
        "triage_rejected": triage_rejected,
        "calibration_notes_applied": calibration_notes_applied,
        "objective": objective,
        "format_map": format_map,
        "channel_map": channel_map,
        "raw": raw,
        "errors": errors,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(f"{out_path.name}.{os.getpid()}.{time.time_ns()}.tmp")
    tmp_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, out_path)


async def flush_checkpoint():
    async with FLUSH_LOCK:
        flush_checkpoint_sync()


def _is_long_candidate(cid, job_list):
    dur = float((objective.get(cid) or {}).get("duration_s") or 0.0)
    if dur >= 120.0:
        return True
    if format_map.get(cid) == "long_16x9":
        return True
    return any(j.get("channel_id") in ("K06", "K08") for j in job_list)


def _build_chunks(job_list):
    by_cid = {}
    order = []
    for j in job_list:
        cid = j["candidate_id"]
        if cid not in by_cid:
            by_cid[cid] = []
            order.append(cid)
        by_cid[cid].append(j)
    chunks = []
    for cid in order:
        cjobs = by_cid[cid]
        width = long_max_concurrent if _is_long_candidate(cid, cjobs) else max_concurrent
        for i in range(0, len(cjobs), width):
            chunks.append((cid, cjobs[i : i + width], width))
    return chunks


async def run_single_judge(job):
    model_tier = director_model if job["kind"] == "director" else persona_model
    cid = job["candidate_id"]
    pid = job["persona_id"]
    prompt = (
        job["prompt"]
        + "\n\n【実行上の注意】read_file の呼び出しは並列実行して時間を短縮し、確認完了後は必ず `finish` ツールに厳密な JSON を渡して完了せよ。"
    )
    for attempt in range(2):
        try:
            res = await with_budget(
                lambda: agent(
                    prompt=prompt,
                    schema=job["schema"],
                    role=job["role"] if attempt == 0 else f"{job['role']} (Retry)",
                    model=model_tier,
                ),
                max_seconds=per_agent_seconds,
            )
            if not isinstance(res, dict):
                raise ValueError(f"Agent {cid}/{pid} returned non-dict verdict")
            res["candidate_id"] = cid
            res["persona_id"] = pid
            async with FLUSH_LOCK:
                bucket = raw.setdefault(cid, {"personas": [], "director": None})
                if job["kind"] == "director":
                    bucket["director"] = res
                else:
                    bucket["personas"] = [
                        p for p in bucket.get("personas", [])
                        if not (isinstance(p, dict) and p.get("persona_id") == pid)
                    ]
                    bucket["personas"].append(res)
                errors[:] = [
                    e for e in errors
                    if not (e.get("candidate_id") == cid and e.get("persona_id") == pid)
                ]
                flush_checkpoint_sync()
            return {"ok": True, "candidate_id": cid, "persona_id": pid}
        except BudgetExceeded:
            if (time.monotonic() - WORKFLOW_START) >= max_seconds - 15:
                raise
            if attempt == 0:
                log(f"WARN {job['role']} timed out at {per_agent_seconds}s, retrying once...")
                continue
            async with FLUSH_LOCK:
                errors[:] = [
                    e for e in errors
                    if not (e.get("candidate_id") == cid and e.get("persona_id") == pid)
                ]
                errors.append({"candidate_id": cid, "persona_id": pid, "error": f"timeout>{per_agent_seconds}s"})
                flush_checkpoint_sync()
            return {"ok": False, "candidate_id": cid, "persona_id": pid, "error": "timeout"}
        except Exception as exc:
            log(f"WARN {job['role']} attempt {attempt + 1} failed: {exc}")
            if attempt == 1:
                async with FLUSH_LOCK:
                    errors[:] = [
                        e for e in errors
                        if not (e.get("candidate_id") == cid and e.get("persona_id") == pid)
                    ]
                    errors.append({"candidate_id": cid, "persona_id": pid, "error": str(exc)})
                    flush_checkpoint_sync()
                return {"ok": False, "candidate_id": cid, "persona_id": pid, "error": str(exc)}


async def run_chunk(chunk_info):
    cid, chunk_jobs, width = chunk_info
    phase(f"{cid} — Gentle Blind Audit ({len(chunk_jobs)} agent(s), max_concurrent={width})")
    if len(chunk_jobs) == 1:
        return [await run_single_judge(chunk_jobs[0])]
    return await parallel(chunk_jobs, run_single_judge)


def _director_passed_triage(cid):
    bucket = raw.get(cid) or {}
    d = bucket.get("director")
    if not isinstance(d, dict):
        return False, "missing_director_verdict"
    is_long = _is_long_candidate(cid, [j for j in selected_jobs if j["candidate_id"] == cid])
    floor = float(triage_min_override) if triage_min_override is not None else (7.8 if is_long else 7.5)
    score = float(d.get("overall_score") or 0.0)
    verdict = str(d.get("verdict") or "").upper()
    flags = [str(x) for x in (d.get("critical_flags") or []) if str(x).strip()]
    if verdict == "KILL":
        return False, f"director_verdict=KILL (score={score:.1f})"
    if flags:
        return False, f"director_critical_flags={flags}"
    if score < floor:
        return False, f"director_score={score:.1f}<{floor:.1f}"
    return True, f"PASS (score={score:.1f})"


async def execute_all(scope):
    if tier == "director_only":
        target = [j for j in pending_jobs if j["kind"] == "director"]
        if not target:
            log("All Tier-1 Director jobs already completed in checkpoint.")
            return []
        chunks = _build_chunks(target)
        log(f"Tier-1 Director-Only: running {len(target)} director job(s) in {len(chunks)} micro-batch(es)...")
        nested = await pipeline(chunks, run_chunk)
        log("Total workflow tokens:", tokens_used(scope))
        return [item for sub in nested for item in sub]

    if tier == "personas_only":
        target = [j for j in pending_jobs if j["kind"] != "director"]
        if not target:
            log("All Tier-2 Persona jobs already completed in checkpoint.")
            return []
        chunks = _build_chunks(target)
        log(f"Tier-2 Personas-Only: running {len(target)} persona job(s) in {len(chunks)} micro-batch(es)...")
        nested = await pipeline(chunks, run_chunk)
        log("Total workflow tokens:", tokens_used(scope))
        return [item for sub in nested for item in sub]

    if tier == "triage":
        outcomes = []
        # Tier 1: Run ALL Specialist Directors FIRST (up to 3 Short / 1 Long concurrently)
        dir_pending = [j for j in pending_jobs if j["kind"] == "director"]
        if dir_pending:
            short_dirs = [j for j in dir_pending if not _is_long_candidate(j["candidate_id"], [j])]
            long_dirs = [j for j in dir_pending if _is_long_candidate(j["candidate_id"], [j])]
            dir_chunks = []
            dir_w = max(max_concurrent, 3)
            for i in range(0, len(short_dirs), dir_w):
                batch = short_dirs[i : i + dir_w]
                dir_chunks.append(("Tier1-Directors-Short", batch, dir_w))
            for j in long_dirs:
                dir_chunks.append((f"Tier1-Director-{j['candidate_id']}", [j], 1))
            log(f"Two-Tier Triage [Tier 1]: running {len(dir_pending)} Specialist Director(s)...")
            nested_d = await pipeline(dir_chunks, run_chunk)
            outcomes.extend([item for sub in nested_d for item in sub])

        # Filter candidates through Director Triage before launching Tier-2 Audience Personas
        selected_cids = sorted({j["candidate_id"] for j in selected_jobs})
        survivors = set()
        triage_rejected.clear()
        for cid in selected_cids:
            ok_t, reason = _director_passed_triage(cid)
            if ok_t:
                survivors.add(cid)
            else:
                triage_rejected[cid] = reason
                log(f"Two-Tier Triage REJECTED {cid}: {reason} -> skipping Audience Personas (fix & re-render first!).")
        await flush_checkpoint()

        per_pending = [j for j in pending_jobs if j["kind"] != "director" and j["candidate_id"] in survivors]
        if per_pending:
            p_chunks = _build_chunks(per_pending)
            log(f"Two-Tier Triage [Tier 2]: running {len(per_pending)} Audience Persona job(s) on {len(survivors)} approved candidate(s)...")
            nested_p = await pipeline(p_chunks, run_chunk)
            outcomes.extend([item for sub in nested_p for item in sub])
        else:
            log(f"Two-Tier Triage [Tier 2]: 0 pending persona jobs (approved={len(survivors)}, rejected={len(triage_rejected)}).")
        log("Total workflow tokens:", tokens_used(scope))
        return outcomes

    # tier == "all"
    if not pending_jobs:
        log("All selected jobs already completed in checkpoint — nothing left to run.")
        return []
    chunks = _build_chunks(pending_jobs)
    log(f"Running {len(pending_jobs)} jobs in {len(chunks)} gentle micro-batches (never spiking local RAM/CPU)...")
    nested = await pipeline(chunks, run_chunk)
    outcomes = [item for sub in nested for item in sub]
    log("Total workflow tokens:", tokens_used(scope))
    return outcomes


all_outcomes = []
try:
    all_outcomes = await with_budget(
        execute_all,
        max_agents=max(4, len(pending_jobs) * 2 + 4),
        max_seconds=max_seconds,
    )
except BudgetExceeded:
    log("WARN outer Gate 5 workflow budget reached — partial checkpoint preserved cleanly.")
finally:
    flush_checkpoint_sync()

ok_now = sum(1 for o in all_outcomes if o.get("ok"))
total_done = sum(1 for j in selected_jobs if _is_done(j))
log(f"Completed {ok_now}/{len(pending_jobs)} new audits ({total_done}/{len(selected_jobs)} selected total) -> {out_path}")
out_summary = {
    "tier": tier,
    "panel_mode": panel_mode,
    "expected_personas": expected_personas,
    "triage_rejected": triage_rejected,
    "completed_now": ok_now,
    "completed_total": total_done,
    "selected_total": len(selected_jobs),
    "errors": len(errors),
    "out_path": str(out_path),
}
if selection_warning:
    out_summary["warning"] = selection_warning
print(json.dumps(out_summary, ensure_ascii=False))
