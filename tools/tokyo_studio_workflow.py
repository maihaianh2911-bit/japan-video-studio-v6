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
  resume (bool, optional): Skip jobs already completed in out_path checkpoint (default: True).
  max_seconds (int, optional): Wall-clock safety cap in seconds (default: 2400).
  per_agent_seconds (int, optional): Per-agent wall-clock cap in seconds (default: 420).
"""
import json
from pathlib import Path

jobs_path = Path(args["jobs_path"])
out_path = Path(args["out_path"])
persona_model = args.get("persona_model", "inherit")
director_model = args.get("director_model", "inherit")
max_concurrent = max(1, int(args.get("max_concurrent", 2)))
long_max_concurrent = max(1, int(args.get("long_max_concurrent", 1)))
candidate_filter = set(args.get("candidate_ids") or [])
resume = bool(args.get("resume", True))
max_seconds = int(args.get("max_seconds", 2400))
per_agent_seconds = int(args.get("per_agent_seconds", 420))

doc = json.loads(jobs_path.read_text(encoding="utf-8"))
all_jobs = doc["jobs"]
objective = dict(doc.get("objective", {}))
format_map = dict(doc.get("format_map", {}))
channel_map = dict(doc.get("channel_map", {}))

raw = {}
errors = []

if resume and out_path.is_file():
    try:
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        raw = prev.get("raw") or {}
        errors = list(prev.get("errors") or [])
        prev_obj = prev.get("objective") or {}
        for k, v in prev_obj.items():
            objective.setdefault(k, v)
        for k, v in (prev.get("format_map") or {}).items():
            format_map.setdefault(k, v)
        for k, v in (prev.get("channel_map") or {}).items():
            channel_map.setdefault(k, v)
        log(f"Resumed checkpoint from {out_path} ({len(raw)} candidate(s) with prior data).")
    except Exception as exc:
        log(f"WARN could not resume {out_path}: {exc}")


def _is_done(job):
    bucket = raw.get(job["candidate_id"])
    if not bucket:
        return False
    if job["kind"] == "director":
        return bool(bucket.get("director"))
    done_pids = {p.get("persona_id") for p in bucket.get("personas", []) if isinstance(p, dict)}
    return job["persona_id"] in done_pids


selected_jobs = [
    j for j in all_jobs
    if (not candidate_filter or j["candidate_id"] in candidate_filter)
]
pending_jobs = [j for j in selected_jobs if not _is_done(j)]
skipped_count = len(selected_jobs) - len(pending_jobs)

log(
    f"Selected {len(selected_jobs)} jobs ({len(pending_jobs)} pending, {skipped_count} resumed/skipped) | "
    f"throttle: short={max_concurrent}, long={long_max_concurrent}"
)


def flush_checkpoint():
    payload = {
        "jobs_path": str(jobs_path),
        "objective": objective,
        "format_map": format_map,
        "channel_map": channel_map,
        "raw": raw,
        "errors": errors,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _is_long_candidate(cid, job_list):
    dur = float((objective.get(cid) or {}).get("duration_s") or 0.0)
    if dur >= 120.0:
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
            bucket = raw.setdefault(cid, {"personas": [], "director": None})
            if job["kind"] == "director":
                bucket["director"] = res
            else:
                bucket["personas"] = [
                    p for p in bucket.get("personas", [])
                    if not (isinstance(p, dict) and p.get("persona_id") == pid)
                ]
                bucket["personas"].append(res)
            flush_checkpoint()
            return {"ok": True, "candidate_id": cid, "persona_id": pid}
        except BudgetExceeded:
            if attempt == 0:
                log(f"WARN {job['role']} timed out at {per_agent_seconds}s, retrying once...")
                continue
            errors.append({"candidate_id": cid, "persona_id": pid, "error": f"timeout>{per_agent_seconds}s"})
            flush_checkpoint()
            return {"ok": False, "candidate_id": cid, "persona_id": pid, "error": "timeout"}
        except Exception as exc:
            log(f"WARN {job['role']} attempt {attempt + 1} failed: {exc}")
            if attempt == 1:
                errors.append({"candidate_id": cid, "persona_id": pid, "error": str(exc)})
                flush_checkpoint()
                return {"ok": False, "candidate_id": cid, "persona_id": pid, "error": str(exc)}


async def run_chunk(chunk_info):
    cid, chunk_jobs, width = chunk_info
    phase(f"{cid} — Gentle Blind Audit ({len(chunk_jobs)} agent(s), max_concurrent={width})")
    if len(chunk_jobs) == 1:
        return [await run_single_judge(chunk_jobs[0])]
    return await parallel(chunk_jobs, run_single_judge)


async def execute_all(scope):
    if not pending_jobs:
        log("All selected jobs already completed in checkpoint — nothing left to run.")
        return []
    chunks = _build_chunks(pending_jobs)
    log(f"Running {len(pending_jobs)} jobs in {len(chunks)} gentle micro-batches (never spiking local RAM/CPU)...")
    nested = await pipeline(chunks, run_chunk)
    outcomes = [item for sub in nested for item in sub]
    log("Total workflow tokens:", tokens_used(scope))
    return outcomes


all_outcomes = await with_budget(
    execute_all,
    max_agents=max(4, len(pending_jobs) * 2 + 4),
    max_seconds=max_seconds,
)

flush_checkpoint()
ok_now = sum(1 for o in all_outcomes if o["ok"])
total_done = sum(1 for j in selected_jobs if _is_done(j))
log(f"Completed {ok_now}/{len(pending_jobs)} new audits ({total_done}/{len(selected_jobs)} selected total) -> {out_path}")
print(
    json.dumps(
        {
            "completed_now": ok_now,
            "completed_total": total_done,
            "selected_total": len(selected_jobs),
            "errors": len(errors),
            "out_path": str(out_path),
        }
    )
)
