"""Reup Studio v1.0 — Gate R2 Commentary Tournament + Multi-Part Hook Lab + Debate/Kana Audit (`tools/reup_script_workflow.py`).

Executed via the Antigravity `run_workflow` tool in gentle, bounded micro-batches (`max_concurrent=3`,
`resume=True`, pure text = 0% video RAM):
  - Phase 1: 3 divergent Japanese Reup commentary writers per channel (Kousatsu / Human Climax / Cliffhanger Debate).
  - Phase 2: Blind judging by the channel's Dedicated Specialist Director + 4 Niche Personas (auto-selects Champion).
  - Phase 3 (Multi-Part Hook Lab + Debate/Kana Audit):
      * Decides single story-complete video (`>= 60s`, no upper cap) vs `Part 1 / Part 2...` cliffhanger split.
      * Designs a dedicated 0-3s Hook for EVERY Part AND decides whether an optional `<= 5.0s` original-audio
        hook beat (`orig_audio: true`) beats 100% narration (never forcing it blindly!).
      * Simulates 6 Japanese commenters (kills `0 comments`) + audits 100% TTS homophones & `<= 28` char beat rhythm.

Args:
  spec_path (str, required): Path to Gate R2 JSON prepared by `reup_studio_kit.py prepare-script-tournament`.
  out_path (str, required): Path to save drafts, blind rankings, champion & Multi-Part Hook Lab polish JSON.
  writer_model (str, optional): Model tier for writers (default: "inherit").
  judge_model (str, optional): Model tier for judges & polish (default: "inherit").
  max_concurrent (int, optional): Max simultaneous text agents (default: 3).
  resume (bool, optional): Reuse completed progress from out_path checkpoint (default: True).
  max_seconds (int, optional): Outer wall-clock safety cap in seconds (default: 2400).
"""
import json
from pathlib import Path

spec_path = Path(args["spec_path"])
out_path = Path(args["out_path"])
writer_model = args.get("writer_model", "inherit")
judge_model = args.get("judge_model", "inherit")
max_concurrent = max(1, int(args.get("max_concurrent", 3)))
resume = bool(args.get("resume", True))
max_seconds = int(args.get("max_seconds", 2400))

spec = json.loads(spec_path.read_text(encoding="utf-8"))
channels = spec.get("channels") or []

REUP_WRITER_SCHEMA = {
    "type": "object",
    "required": [
        "channel_id", "writer_id", "recommend_part_count", "use_orig_audio_hook",
        "orig_audio_hook_window", "hook_0s_line", "title_ja", "hook_lines_2",
        "script_beats_ja", "caption_ja",
    ],
    "properties": {
        "channel_id": {"type": "string"},
        "writer_id": {"type": "string"},
        "recommend_part_count": {"type": "integer", "minimum": 1, "maximum": 5},
        "use_orig_audio_hook": {"type": "boolean"},
        "orig_audio_hook_window": {"type": "string"},
        "hook_0s_line": {"type": "string"},
        "title_ja": {"type": "string"},
        "hook_lines_2": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 2},
        "script_beats_ja": {"type": "array", "items": {"type": "string"}, "minItems": 5},
        "caption_ja": {"type": "string"},
    },
}

REUP_RANK_SCHEMA = {
    "type": "object",
    "required": [
        "channel_id", "judge_id", "winner_option", "option_scores",
        "winner_mandatory_fixes", "orig_audio_hook_verdict", "tts_homophone_warnings",
        "predicted_jp_comment",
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
        "winner_mandatory_fixes": {"type": "array", "items": {"type": "string"}, "minItems": 2},
        "orig_audio_hook_verdict": {"type": "string"},
        "tts_homophone_warnings": {"type": "array", "items": {"type": "string"}},
        "predicted_jp_comment": {"type": "string"},
    },
}

MULTIPART_HOOK_LAB_SCHEMA = {
    "type": "object",
    "required": [
        "channel_id", "final_part_count", "parts_hook_plan",
        "best_hook_winner_reason", "final_hook_lines_2",
    ],
    "properties": {
        "channel_id": {"type": "string"},
        "final_part_count": {"type": "integer", "minimum": 1, "maximum": 5},
        "parts_hook_plan": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "required": ["part_badge", "use_orig_audio_hook", "orig_audio_sec_est", "winning_hook_0s", "cliffhanger_or_ending"],
                "properties": {
                    "part_badge": {"type": "string"},
                    "use_orig_audio_hook": {"type": "boolean"},
                    "orig_audio_sec_est": {"type": "number", "minimum": 0.0, "maximum": 5.0},
                    "winning_hook_0s": {"type": "string"},
                    "cliffhanger_or_ending": {"type": "string"},
                },
            },
        },
        "best_hook_winner_reason": {"type": "string"},
        "final_hook_lines_2": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 2},
    },
}

REUP_DEBATE_KANA_SCHEMA = {
    "type": "object",
    "required": [
        "channel_id", "simulated_comments", "want_to_comment_out_of_6",
        "upgraded_closing_cta_ja", "upgraded_caption_ja", "kana_homophone_fixes",
        "overlong_beat_warnings",
    ],
    "properties": {
        "channel_id": {"type": "string"},
        "simulated_comments": {"type": "array", "items": {"type": "string"}, "minItems": 6},
        "want_to_comment_out_of_6": {"type": "integer", "minimum": 0, "maximum": 6},
        "upgraded_closing_cta_ja": {"type": "string"},
        "upgraded_caption_ja": {"type": "string"},
        "kana_homophone_fixes": {"type": "array", "items": {"type": "string"}},
        "overlong_beat_warnings": {"type": "array", "items": {"type": "string"}},
    },
}

state = {"drafts": {}, "rankings": {}, "champions": {}, "polish": {}, "errors": []}
if resume and out_path.is_file():
    try:
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        for k in ("drafts", "rankings", "champions", "polish", "errors"):
            if k in prev:
                state[k] = prev[k]
        log(f"Resumed Reup Gate R2 checkpoint from {out_path}.")
    except Exception as exc:
        log(f"WARN could not resume {out_path}: {exc}")


def flush():
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _chunks(items, width):
    return [items[i : i + width] for i in range(0, len(items), width)]


async def run_writer(wjob):
    ch = wjob["channel_id"]
    wid = wjob["writer_id"]
    prompt = wjob["prompt"] + f"\n\n`channel_id`=\"{ch}\"、`writer_id`=\"{wid}\" を入れて指定JSONスキーマで `finish` を呼べ（外部コマンド不要）。"
    for attempt in range(2):
        try:
            res = await with_budget(
                lambda: agent(prompt=prompt, schema=REUP_WRITER_SCHEMA, role=f"{ch} | {wid}", model=writer_model),
                max_seconds=360,
            )
            state["drafts"].setdefault(ch, {})[wid] = res
            flush()
            return {"ok": True, "channel_id": ch, "writer_id": wid}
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
                lambda: agent(prompt=jjob["prompt"], schema=REUP_RANK_SCHEMA, role=jjob["role"], model=judge_model),
                max_seconds=300,
            )
            ranks_list = [r for r in state["rankings"].get(ch, []) if not (isinstance(r, dict) and r.get("judge_id") == jid)]
            ranks_list.append(res)
            state["rankings"][ch] = ranks_list
            flush()
            return {"ok": True, "channel_id": ch, "judge_id": jid}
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


async def execute_all(scope):
    phase(f"Gate R2 Phase 1: Reup Commentary Writers (max_concurrent={max_concurrent})")
    all_wjobs = [
        w for ch_cfg in channels for w in ch_cfg["writers"]
        if w["writer_id"] not in (state["drafts"].get(w["channel_id"]) or {})
    ]
    if all_wjobs:
        await pipeline(_chunks(all_wjobs, max_concurrent), lambda b: parallel(b, run_writer) if len(b) > 1 else run_writer(b[0]))

    phase(f"Gate R2 Phase 2: Blind Reup Specialist Judging (max_concurrent={max_concurrent})")
    all_jjobs = []
    opt_maps = {}
    for ch_cfg in channels:
        ch = ch_cfg["channel_id"]
        drafts = state["drafts"].get(ch, {})
        ordered = [w["writer_id"] for w in ch_cfg["writers"] if w["writer_id"] in drafts]
        if len(ordered) < 2:
            log(f"WARN {ch}: <2 drafts available, skipping judge round")
            continue
        rot = sum(ord(c) for c in ch) % len(ordered)
        rotated = ordered[rot:] + ordered[:rot]
        opt_map = dict(zip(["OPT_1", "OPT_2", "OPT_3"][: len(rotated)], rotated))
        opt_maps[ch] = opt_map
        done_jids = {r.get("judge_id") for r in state["rankings"].get(ch, []) if isinstance(r, dict)}

        bundle = "\n".join(
            f"=== {ok} ===\nPart推奨={drafts[wid].get('recommend_part_count')} | 元音声フック={drafts[wid].get('use_orig_audio_hook')} ({drafts[wid].get('orig_audio_hook_window')})\n"
            f"タイトル: {drafts[wid].get('title_ja')}\n冒頭0秒: {drafts[wid].get('hook_0s_line')}\n"
            f"ビート脚本:\n" + "\n".join(drafts[wid].get("script_beats_ja") or []) + f"\nキャプション: {drafts[wid].get('caption_ja')}\n"
            for ok, wid in opt_map.items()
        )
        for jbase in ch_cfg["judges"]:
            if jbase["judge_id"] in done_jids:
                continue
            all_jjobs.append({
                "channel_id": ch,
                "judge_id": jbase["judge_id"],
                "role": jbase["role"],
                "prompt": (
                    jbase["prompt_prefix"] + "\n【ブラインド比較3案】\n" + bundle
                    + f"\n`channel_id`=\"{ch}\"、`judge_id`=\"{jbase['judge_id']}\" で指定JSONを `finish` に渡せ（外部コマンド不要）。"
                ),
            })

    if all_jjobs:
        await pipeline(_chunks(all_jjobs, max_concurrent), lambda b: parallel(b, run_judge) if len(b) > 1 else run_judge(b[0]))

    for ch, opt_map in opt_maps.items():
        ranks = state["rankings"].get(ch, [])
        if not ranks:
            log(f"WARN {ch}: 0 judge verdicts available — skipping champion selection")
            continue
        totals = {k: 0.0 for k in opt_map}
        votes = {k: 0 for k in opt_map}
        w_sum = 0.0
        fixes, warns = [], []
        for r in ranks:
            w = 1.35 if str(r.get("judge_id", "")).startswith("director_") else 1.0
            w_sum += w
            if r.get("winner_option") in votes:
                votes[r["winner_option"]] += 1
            for k in opt_map:
                totals[k] += float((r.get("option_scores") or {}).get(k, 5.0)) * w
            fixes.extend(r.get("winner_mandatory_fixes") or [])
            warns.extend(r.get("tts_homophone_warnings") or [])
        means = {k: round(totals[k] / max(w_sum, 1e-6), 2) for k in opt_map}
        champ_opt = max(means.items(), key=lambda kv: kv[1])[0]
        champ_wid = opt_map[champ_opt]
        state["champions"][ch] = {
            "champion_option": champ_opt,
            "champion_writer": champ_wid,
            "champion_score": means[champ_opt],
            "option_means": means,
            "option_votes": votes,
            "champion_draft": state["drafts"][ch][champ_wid],
            "mandatory_fixes": fixes[:10],
            "tts_homophone_warnings": warns[:8],
        }

    phase(f"Gate R2 Phase 3: Multi-Part Hook Lab + Debate/Kana Audit (max_concurrent={max_concurrent})")
    ch_meta = {c["channel_id"]: c for c in channels}
    pjobs = []
    for ch, champ in state["champions"].items():
        done_p = state["polish"].get(ch) or {}
        dr = champ["champion_draft"]
        cm = ch_meta.get(ch, {})
        if "multipart_hook_lab" not in done_p:
            pjobs.append({
                "kind": "multipart_hook_lab",
                "channel_id": ch,
                "role": f"{ch} | Multi-Part Hook Lab (<=5s Hook Decision)",
                "schema": MULTIPART_HOOK_LAB_SCHEMA,
                "prompt": (
                    f"あなたは日本TikTok考察動画のフック専門演出家です（{ch} / {cm.get('genre_jp', '')}）。\n"
                    f"優勝脚本:\nタイトル: {dr.get('title_ja')}\nビート:\n" + "\n".join(dr.get("script_beats_ja") or []) + "\n\n"
                    "【ミッション】\n"
                    "1. 尺の上限なし（本番>=60秒必須）で1つの山場を綺麗に完結させるか、長ければ `Part 1 / Part 2...` に分割するか最終決定せよ。\n"
                    "2. **各Partごとに独立した最強の0〜3秒フック**を設計し、『元音声フック(<=5.0秒、ネタバレしすぎない場面厳選)を使うべきか vs 100%日本語解説にすべきか』を冷徹に判定せよ。\n"
                    "3. 上部固定バナー2行（`**強調**`付き、`final_hook_lines_2`）を磨き上げよ。\n"
                    f"`channel_id`=\"{ch}\" を入れて指定JSONで `finish` を呼べ（外部コマンド不要）。"
                ),
            })
        if "debate_kana" not in done_p:
            pjobs.append({
                "kind": "debate_kana",
                "channel_id": ch,
                "role": f"{ch} | Reup Debate Room (6 JP) + Kana/Beat-Length Audit",
                "schema": REUP_DEBATE_KANA_SCHEMA,
                "prompt": (
                    f"あなたは日本のSNSコメント設計士兼・NHK校閲プロです（{ch}）。\n"
                    f"優勝脚本:\n" + "\n".join(dr.get("script_beats_ja") or []) + f"\nキャプション:\n{dr.get('caption_ja')}\n\n"
                    "【ミッション】\n"
                    "1. 日本人視聴者6人のリアルなコメントを再現し、本気でコメント欄を開きたくなる人数(0〜6)を判定。4/6未満なら締めの問いかけとキャプションを強化せよ。\n"
                    "2. TTS誤読地雷を洗い出し（`kana_homophone_fixes`）、字幕が小さくなる29文字超の長すぎるビート（`overlong_beat_warnings`）を指摘せよ。\n"
                    f"`channel_id`=\"{ch}\" を入れて指定JSONで `finish` を呼べ（外部コマンド不要）。"
                ),
            })

    async def run_polish(pjob):
        ch, kind = pjob["channel_id"], pjob["kind"]
        for attempt in range(2):
            try:
                res = await with_budget(
                    lambda: agent(prompt=pjob["prompt"], schema=pjob["schema"], role=pjob["role"], model=judge_model),
                    max_seconds=300,
                )
                state["polish"].setdefault(ch, {})[kind] = res
                if ch in state["champions"]:
                    state["champions"][ch][kind] = res
                flush()
                return {"ok": True, "channel_id": ch, "kind": kind}
            except BudgetExceeded:
                if attempt == 0:
                    continue
                state["errors"].append({"phase": kind, "channel_id": ch, "error": "timeout"})
                flush()
                return {"ok": False, "channel_id": ch, "kind": kind}
            except Exception as exc:
                if attempt == 1:
                    state["errors"].append({"phase": kind, "channel_id": ch, "error": str(exc)})
                    flush()
                    return {"ok": False, "channel_id": ch, "kind": kind}

    if pjobs:
        await pipeline(_chunks(pjobs, max_concurrent), lambda b: parallel(b, run_polish) if len(b) > 1 else run_polish(b[0]))
    log("Reup Gate R2 total tokens:", tokens_used(scope))


await with_budget(execute_all, max_agents=max(8, len(channels) * 24 + 8), max_seconds=max_seconds)
flush()
print(json.dumps({"channels_completed": len(state["champions"]), "errors": len(state["errors"]), "out_path": str(out_path)}))
