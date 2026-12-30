"""Tokyo Studio v6.5 — Gate 2 Multi-Channel Script Tournament Workflow (`tools/script_tournament_workflow.py`).

Executed via the Antigravity `run_workflow` tool. Takes a list of topics (up to all 9 channels at once)
and runs a full 2-stage Japanese Script Tournament completely in parallel:
  - Phase 1 (Divergent Writers): Launches 3 divergent Japanese scriptwriters per channel (up to 27 writers
    simultaneously — Angle A: Paradox/Numbers, Angle B: Human Drama, Angle C: Comparison/Save).
  - Phase 2 (Blind Niche Judging): Anonymizes the 3 scripts per channel (`OPT_1`, `OPT_2`, `OPT_3`) and
    routes them to that channel's DEDICATED Specialist Director + 4 DEDICATED Niche Japanese Personas
    (up to 45 specialist agents simultaneously!) to rank all 3 options, pick the Champion, flag any
    AI-translation odor / TTS homophone traps / weak 0.0s hook, and output exact surgical fixes.

Args:
  tournament_spec_path (str, required): JSON file prepared by `jp_panel_kit.py prepare-tournament`
      containing `{"channels": [{"channel_id", "topic_brief", "writers": [...], "judges": [...]}]}`.
  out_path (str, required): Path to save full tournament drafts, blind rankings, and champion summary JSON.
  writer_model (str, optional): Model tier for writers (default: "inherit").
  judge_model (str, optional): Model tier for niche judges & specialist directors (default: "inherit").
  max_seconds (int, optional): Outer wall-clock cap in seconds (default: 1200).
"""
import json
from pathlib import Path

spec_path = Path(args["tournament_spec_path"])
out_path = Path(args["out_path"])
writer_model = args.get("writer_model", "inherit")
judge_model = args.get("judge_model", "inherit")
max_seconds = int(args.get("max_seconds", 1200))

spec = json.loads(spec_path.read_text(encoding="utf-8"))
channels = spec["channels"]

WRITER_SCHEMA = {
    "type": "object",
    "required": ["channel_id", "writer_id", "hook_0s_line", "title_ja", "script_ja", "caption_ja", "scene_notes"],
    "properties": {
        "channel_id": {"type": "string"},
        "writer_id": {"type": "string"},
        "hook_0s_line": {"type": "string"},
        "title_ja": {"type": "string"},
        "script_ja": {"type": "string"},
        "caption_ja": {"type": "string"},
        "scene_notes": {"type": "array", "items": {"type": "string"}},
    },
}

RANK_SCHEMA = {
    "type": "object",
    "required": [
        "channel_id", "judge_id", "winner_option", "option_scores",
        "winner_strengths", "winner_mandatory_fixes", "ai_smell_warnings",
        "tts_homophone_warnings", "predicted_jp_comment",
    ],
    "properties": {
        "channel_id": {"type": "string"},
        "judge_id": {"type": "string"},
        "winner_option": {"type": "string", "enum": ["OPT_1", "OPT_2", "OPT_3"]},
        "option_scores": {
            "type": "object",
            "required": ["OPT_1", "OPT_2", "OPT_3"],
            "properties": {
                "OPT_1": {"type": "number", "minimum": 1.0, "maximum": 10.0},
                "OPT_2": {"type": "number", "minimum": 1.0, "maximum": 10.0},
                "OPT_3": {"type": "number", "minimum": 1.0, "maximum": 10.0},
            },
        },
        "winner_strengths": {"type": "array", "items": {"type": "string"}},
        "winner_mandatory_fixes": {"type": "array", "items": {"type": "string"}, "minItems": 2},
        "ai_smell_warnings": {"type": "array", "items": {"type": "string"}},
        "tts_homophone_warnings": {"type": "array", "items": {"type": "string"}},
        "predicted_jp_comment": {"type": "string"},
    },
}

state = {"drafts": {}, "rankings": {}, "champions": {}, "errors": []}


def flush():
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


async def run_writer(wjob):
    ch = wjob["channel_id"]
    wid = wjob["writer_id"]
    prompt = (
        wjob["prompt"]
        + f"\n\n【出力指定】`channel_id`=\"{ch}\"、`writer_id`=\"{wid}\" を入れ、指定JSONスキーマで直ちに `finish` ツールを呼び出してください（外部コマンド不要）。"
    )
    for attempt in range(2):
        try:
            res = await with_budget(
                lambda: agent(prompt=prompt, schema=WRITER_SCHEMA, role=f"{ch} | {wid}", model=writer_model),
                max_seconds=240,
            )
            state["drafts"].setdefault(ch, {})[wid] = res
            flush()
            return {"ok": True, "channel_id": ch, "writer_id": wid, "result": res}
        except BudgetExceeded:
            if attempt == 0:
                continue
            state["errors"].append({"phase": "writer", "channel_id": ch, "writer_id": wid, "error": "timeout"})
            flush()
            return {"ok": False, "channel_id": ch, "writer_id": wid}
        except Exception as exc:
            if attempt == 1:
                state["errors"].append({"phase": "writer", "channel_id": ch, "writer_id": wid, "error": str(exc)})
                flush()
                return {"ok": False, "channel_id": ch, "writer_id": wid}


async def run_judge(jjob):
    ch = jjob["channel_id"]
    jid = jjob["judge_id"]
    for attempt in range(2):
        try:
            res = await with_budget(
                lambda: agent(prompt=jjob["prompt"], schema=RANK_SCHEMA, role=jjob["role"], model=judge_model),
                max_seconds=240,
            )
            state["rankings"].setdefault(ch, []).append(res)
            flush()
            return {"ok": True, "channel_id": ch, "judge_id": jid, "result": res}
        except BudgetExceeded:
            if attempt == 0:
                continue
            state["errors"].append({"phase": "judge", "channel_id": ch, "judge_id": jid, "error": "timeout"})
            flush()
            return {"ok": False, "channel_id": ch, "judge_id": jid}
        except Exception as exc:
            if attempt == 1:
                state["errors"].append({"phase": "judge", "channel_id": ch, "judge_id": jid, "error": str(exc)})
                flush()
                return {"ok": False, "channel_id": ch, "judge_id": jid}


async def execute_tournament(scope):
    phase("Phase 1: Divergent Japanese Scriptwriters (3 Angles x Active Channels)")
    all_wjobs = [w for ch_cfg in channels for w in ch_cfg["writers"]]
    log(f"Launching {len(all_wjobs)} divergent writers across {len(channels)} channels...")
    await parallel(all_wjobs, run_writer)

    phase("Phase 2: Blind Channel-Dedicated Specialist Judging (Niche Personas + Niche Director)")
    all_jjobs = []
    opt_maps = {}
    for ch_cfg in channels:
        ch = ch_cfg["channel_id"]
        drafts_by_w = state["drafts"].get(ch, {})
        ordered_w = [w["writer_id"] for w in ch_cfg["writers"] if w["writer_id"] in drafts_by_w]
        if len(ordered_w) < 2:
            log(f"WARN {ch}: only {len(ordered_w)} draft(s) available, skipping blind tournament")
            continue
        # Deterministic rotation per channel so OPT_1 is not always Writer A
        rot = sum(ord(c) for c in ch) % len(ordered_w)
        rotated = ordered_w[rot:] + ordered_w[:rot]
        opt_labels = ["OPT_1", "OPT_2", "OPT_3"][: len(rotated)]
        opt_map = dict(zip(opt_labels, rotated))
        opt_maps[ch] = opt_map

        bundle_parts = []
        for opt_key, wid in opt_map.items():
            dr = drafts_by_w[wid]
            bundle_parts.append(
                f"=== {opt_key} ===\n"
                f"タイトル案: {dr.get('title_ja', '')}\n"
                f"冒頭0.0秒1文目: {dr.get('hook_0s_line', '')}\n"
                f"ナレーション全文:\n{dr.get('script_ja', '')}\n"
                f"キャプション案:\n{dr.get('caption_ja', '')}\n"
            )
        bundle_text = "\n".join(bundle_parts)

        for jbase in ch_cfg["judges"]:
            full_prompt = (
                jbase["prompt_prefix"]
                + "\n【完全ブラインド比較対象（3案の執筆者・順序はシャッフル済み）】\n"
                + bundle_text
                + f"\n上記3案（OPT_1 / OPT_2 / OPT_3）を厳格比較し、`channel_id`=\"{ch}\"、`judge_id`=\"{jbase['judge_id']}\" を入れて指定JSONスキーマで `finish` を呼べ（外部コマンド不要）。"
            )
            all_jjobs.append({
                "channel_id": ch,
                "judge_id": jbase["judge_id"],
                "role": jbase["role"],
                "prompt": full_prompt,
            })

    log(f"Launching {len(all_jjobs)} specialist Japanese judges across {len(opt_maps)} channels...")
    await parallel(all_jjobs, run_judge)

    # Compute Champion per channel using weighted mean score (Director x1.35, Niche Personas x1.0)
    for ch, opt_map in opt_maps.items():
        ranks = state["rankings"].get(ch, [])
        totals = {k: 0.0 for k in opt_map}
        w_sum = 0.0
        votes = {k: 0 for k in opt_map}
        fixes = []
        tts_warns = []
        comments = []
        for r in ranks:
            jid = r.get("judge_id", "")
            w = 1.35 if jid.startswith("director_") else 1.0
            w_sum += w
            win = r.get("winner_option", "")
            if win in votes:
                votes[win] += 1
            sc_map = r.get("option_scores") or {}
            for k in opt_map:
                totals[k] += float(sc_map.get(k, 5.0)) * w
            fixes.extend(r.get("winner_mandatory_fixes") or [])
            tts_warns.extend(r.get("tts_homophone_warnings") or [])
            cmt = (r.get("predicted_jp_comment") or "").strip()
            if cmt:
                comments.append(f"[{jid}] {cmt}")
        means = {k: round(totals[k] / max(w_sum, 1e-6), 2) for k in opt_map}
        champ_opt = max(means.items(), key=lambda kv: kv[1])[0]
        champ_wid = opt_map[champ_opt]
        state["champions"][ch] = {
            "champion_option": champ_opt,
            "champion_writer": champ_wid,
            "champion_score": means[champ_opt],
            "option_means": means,
            "option_votes": votes,
            "option_to_writer": opt_map,
            "champion_draft": state["drafts"][ch][champ_wid],
            "mandatory_fixes": fixes[:10],
            "tts_homophone_warnings": tts_warns[:8],
            "predicted_jp_comments": comments,
        }
    log("Total tournament tokens:", tokens_used(scope))


await with_budget(
    execute_tournament,
    max_agents=len(channels) * 18 + 6,
    max_seconds=max_seconds,
)

flush()
summary = {
    ch: {
        "winner": info["champion_writer"],
        "score": info["champion_score"],
        "votes": info["option_votes"],
        "title": info["champion_draft"].get("title_ja", ""),
    }
    for ch, info in sorted(state["champions"].items())
}
log(f"Tournament complete for {len(summary)} channels -> {out_path}")
print(json.dumps({"channels_completed": len(summary), "champions": summary, "errors": len(state["errors"])}, ensure_ascii=False))
