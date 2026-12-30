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
from pathlib import Path

spec_path = Path(args["spec_path"])
out_path = Path(args["out_path"])
director_model = args.get("director_model", "inherit")
max_concurrent = max(1, int(args.get("max_concurrent", 2)))
resume = bool(args.get("resume", True))
max_seconds = int(args.get("max_seconds", 1200))

spec = json.loads(spec_path.read_text(encoding="utf-8"))
all_jobs = spec.get("jobs") or []

results = {}
errors = []

if resume and out_path.is_file():
    try:
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        results = prev.get("results") or {}
        errors = list(prev.get("errors") or [])
        log(f"Resumed Gate 3 checkpoint from {out_path} ({len(results)} channel(s) done).")
    except Exception as exc:
        log(f"WARN could not resume {out_path}: {exc}")

pending = [j for j in all_jobs if j["channel_id"] not in results]
log(f"Gate 3 Image QC: {len(pending)} pending / {len(all_jobs)} total (max_concurrent={max_concurrent})")


def flush():
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps({"spec_path": str(spec_path), "results": results, "errors": errors}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


async def run_one(job):
    ch = job["channel_id"]
    for attempt in range(2):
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
            results[ch] = res
            flush()
            return {"ok": True, "channel_id": ch, "verdict": res.get("verdict")}
        except BudgetExceeded:
            if attempt == 0:
                log(f"WARN Gate 3 {ch} timed out, retrying once...")
                continue
            errors.append({"channel_id": ch, "error": "timeout"})
            flush()
            return {"ok": False, "channel_id": ch, "error": "timeout"}
        except Exception as exc:
            log(f"WARN Gate 3 {ch} attempt {attempt + 1} failed: {exc}")
            if attempt == 1:
                errors.append({"channel_id": ch, "error": str(exc)})
                flush()
                return {"ok": False, "channel_id": ch, "error": str(exc)}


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


all_outcomes = await with_budget(
    execute_all,
    max_agents=max(4, len(pending) * 2 + 2),
    max_seconds=max_seconds,
)

flush()
must_regen = [ch for ch, r in sorted(results.items()) if r.get("must_regenerate_before_render")]
log(f"Gate 3 complete: {len(results)}/{len(all_jobs)} audited, must_regenerate={must_regen}")
print(json.dumps({"completed": len(results), "total": len(all_jobs), "must_regenerate": must_regen, "errors": len(errors)}))
