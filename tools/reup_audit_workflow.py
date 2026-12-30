"""Reup Studio v1.0 — Gate R4 Gentle Multimodal Reup Audit Workflow (`tools/reup_audit_workflow.py`).

Executed via the Antigravity `run_workflow` tool. Reads jobs prepared by `tools/reup_studio_kit.py prepare-audit-jobs`
(which automatically generates lightweight `<= 32 MB` `qc_video.mp4` proxies) and evaluates BOTH `_beats_qc.jpg`
and `qc_video.mp4` via each channel's Dedicated Reup Studio (4 Niche Personas + 1 Niche Director) in gentle
micro-batches (`max_concurrent=2`, `resume=True`).

Args:
  jobs_path (str, required): Path to Gate R4 jobs JSON prepared by `reup_studio_kit.py prepare-audit-jobs`.
  out_path (str, required): Path where Reup verdicts checkpoint JSON will be written.
  persona_model (str, optional): Model tier for personas (default: "inherit").
  director_model (str, optional): Model tier for directors (default: "inherit").
  max_concurrent (int, optional): Max simultaneous multimodal agents (default: 2).
  candidate_ids (list[str], optional): Optional subset of candidate_ids to audit in this wave.
  resume (bool, optional): Skip already-completed jobs in out_path checkpoint (default: True).
  max_seconds (int, optional): Outer wall-clock safety cap in seconds (default: 3600).
  per_agent_seconds (int, optional): Per-agent wall-clock cap in seconds (default: 600).
"""
import json
from pathlib import Path

jobs_path = Path(args["jobs_path"])
out_path = Path(args["out_path"])
persona_model = args.get("persona_model", "inherit")
director_model = args.get("director_model", "inherit")
max_concurrent = max(1, int(args.get("max_concurrent", 2)))
candidate_filter = set(args.get("candidate_ids") or [])
resume = bool(args.get("resume", True))
max_seconds = int(args.get("max_seconds", 3600))
per_agent_seconds = int(args.get("per_agent_seconds", 600))

doc = json.loads(jobs_path.read_text(encoding="utf-8"))
all_jobs = doc.get("jobs") or []
objective = dict(doc.get("objective") or {})
channel_map = dict(doc.get("channel_map") or {})

raw = {}
errors = []

if resume and out_path.is_file():
    try:
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        raw = prev.get("raw") or {}
        errors = list(prev.get("errors") or [])
        for k, v in (prev.get("objective") or {}).items():
            objective.setdefault(k, v)
        for k, v in (prev.get("channel_map") or {}).items():
            channel_map.setdefault(k, v)
        log(f"Resumed Reup Gate R4 checkpoint from {out_path} ({len(raw)} candidate(s)).")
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


selected = [j for j in all_jobs if (not candidate_filter or j["candidate_id"] in candidate_filter)]
pending = [j for j in selected if not _is_done(j)]
log(f"Gate R4 Reup Audit: {len(pending)} pending / {len(selected)} selected (max_concurrent={max_concurrent})")


def flush():
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(
            {"jobs_path": str(jobs_path), "channel_map": channel_map, "objective": objective, "raw": raw, "errors": errors},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


async def run_one(job):
    model_tier = director_model if job["kind"] == "director" else persona_model
    cid, pid = job["candidate_id"], job["persona_id"]
    for attempt in range(2):
        try:
            res = await with_budget(
                lambda: agent(
                    prompt=job["prompt"],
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
            flush()
            return {"ok": True, "candidate_id": cid, "persona_id": pid}
        except BudgetExceeded:
            if attempt == 0:
                log(f"WARN {job['role']} timed out at {per_agent_seconds}s, retrying once...")
                continue
            errors.append({"candidate_id": cid, "persona_id": pid, "error": f"timeout>{per_agent_seconds}s"})
            flush()
            return {"ok": False, "candidate_id": cid, "persona_id": pid}
        except Exception as exc:
            log(f"WARN {job['role']} attempt {attempt + 1} failed: {exc}")
            if attempt == 1:
                errors.append({"candidate_id": cid, "persona_id": pid, "error": str(exc)})
                flush()
                return {"ok": False, "candidate_id": cid, "persona_id": pid}


async def run_chunk(chunk_info):
    cid, cjobs = chunk_info
    phase(f"{cid} — Reup Gate R4 Audit ({len(cjobs)} agent(s), max_concurrent={max_concurrent})")
    if len(cjobs) == 1:
        return [await run_one(cjobs[0])]
    return await parallel(cjobs, run_one)


async def execute_all(scope):
    if not pending:
        log("All selected Reup audits already complete in checkpoint.")
        return []
    by_cid = {}
    order = []
    for j in pending:
        cid = j["candidate_id"]
        if cid not in by_cid:
            by_cid[cid] = []
            order.append(cid)
        by_cid[cid].append(j)
    chunks = []
    for cid in order:
        cjobs = by_cid[cid]
        for i in range(0, len(cjobs), max_concurrent):
            chunks.append((cid, cjobs[i : i + max_concurrent]))
    nested = await pipeline(chunks, run_chunk)
    outcomes = [item for sub in nested for item in sub]
    log("Reup Gate R4 total tokens:", tokens_used(scope))
    return outcomes


outcomes = await with_budget(execute_all, max_agents=max(4, len(pending) * 2 + 4), max_seconds=max_seconds)
flush()
ok_now = sum(1 for o in outcomes if o["ok"])
total_done = sum(1 for j in selected if _is_done(j))
print(json.dumps({"completed_now": ok_now, "completed_total": total_done, "selected_total": len(selected), "errors": len(errors)}))
