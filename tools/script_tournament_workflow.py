"""Tokyo Studio v8.1 — Gate 2 Multi-Channel Script Tournament (Phase 0.5 Per-Video Blueprint + 4W×5J + Hook Lab + Debate/Kana + Anti-LAW-12 Duel).

Executed via the Antigravity `run_workflow` tool in high-throughput parallel batches (`max_concurrent=9`,
`resume=True`) — pure text, 0% video RAM:
  - Phase 0.5 (Per-Video Story Blueprint — Hard Guardrails, Soft Creative Soul): Each channel's Specialist Director
      custom-tailors a unique storytelling structure, pacing rhythm, and 4 bespoke writer angles for THAT specific
      topic BEFORE drafting, preventing formulaic "template smell" while keeping negative error shields 100% locked.
  - Phase 1 (Divergent Writers): 4 divergent Japanese scriptwriters per channel + deterministic `script_lint`.
  - Phase 2 (Blind Niche Judging): Per-judge swap-augmented rotation across 4 Niche Personas + Specialist Director.
  - Phase 3 (Hook Lab + Debate Room & Kana/Fact Audit).
  - Phase 4 & 4.5 (2-Bucket Final Rewrite + Blind Anti-LAW-12 A/B Duel & Auto-Rollback + Hard Floor Enforcement).

Args:
  tournament_spec_path (str, required): JSON file prepared by `jp_panel_kit.py prepare-tournament`
      containing `{"channels": [{"channel_id", "topic_brief", "writers": [...], "judges": [...]}]}`.
  out_path (str, required): Path to save full tournament drafts, blind rankings, and champion summary JSON.
  writer_model (str, optional): Model tier for writers (default: "inherit").
  judge_model (str, optional): Model tier for niche judges & specialist directors (default: "inherit").
  max_concurrent (int, optional): Max simultaneous agents per batch (default: 9; pure text, 0% video RAM).
  resume (bool, optional): Reuse completed drafts/rankings from out_path checkpoint (default: True).
  max_seconds (int, optional): Outer wall-clock cap in seconds (default: 2400).
"""
import json
import os
import sys
import time
from pathlib import Path

_STUDIO_ROOT = Path(__file__).resolve().parents[1] if "__file__" in globals() else Path.cwd()
if str(_STUDIO_ROOT) not in sys.path:
    sys.path.insert(0, str(_STUDIO_ROOT))
try:
    from tools import script_lint as _script_lint
except Exception:
    _script_lint = None

spec_path = Path(args["tournament_spec_path"])
out_path = Path(args["out_path"])
writer_model = args.get("writer_model", "inherit")
judge_model = args.get("judge_model", "inherit")
max_concurrent = max(1, int(args.get("max_concurrent", 9)))
resume = bool(args.get("resume", True))
max_seconds = int(args.get("max_seconds", 2400))
WORKFLOW_START = time.monotonic()

spec = json.loads(spec_path.read_text(encoding="utf-8"))
channels = spec["channels"]

STORY_BLUEPRINT_SCHEMA = {
    "type": "object",
    "required": [
        "channel_id", "emotional_core_ja", "chosen_narrative_mode",
        "custom_structure_ja", "pacing_rhythm_ja", "avoid_formula_ja",
        "bespoke_writer_angles",
    ],
    "properties": {
        "channel_id": {"type": "string"},
        "emotional_core_ja": {"type": "string", "minLength": 4},
        "chosen_narrative_mode": {"type": "string", "minLength": 3},
        "custom_structure_ja": {"type": "string", "minLength": 10},
        "pacing_rhythm_ja": {"type": "string", "minLength": 4},
        "avoid_formula_ja": {"type": "string", "minLength": 4},
        "bespoke_writer_angles": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 4},
    },
}

WRITER_SCHEMA = {
    "type": "object",
    "required": ["channel_id", "writer_id", "hook_0s_line", "title_ja", "script_ja", "caption_ja", "scene_notes"],
    "properties": {
        "channel_id": {"type": "string", "minLength": 1},
        "writer_id": {"type": "string", "minLength": 1},
        "hook_0s_line": {"type": "string", "minLength": 1},
        "title_ja": {"type": "string", "minLength": 1},
        "script_ja": {"type": "string", "minLength": 50},
        "caption_ja": {"type": "string", "minLength": 1},
        "scene_notes": {"type": "array", "items": {"type": "string"}},
        "tts_reading_map": {"type": "object"},
    },
}


def _make_rank_schema(opt_labels):
    return {
        "type": "object",
        "required": [
            "channel_id", "judge_id", "winner_option", "option_scores",
            "winner_ai_smell", "binary_checks",
            "winner_strengths", "winner_mandatory_fixes",
            "body_spoken_fixes", "caption_footnote_fixes",
            "ai_smell_warnings", "tts_homophone_warnings", "predicted_jp_comment",
        ],
        "properties": {
            "channel_id": {"type": "string"},
            "judge_id": {"type": "string"},
            "winner_option": {"type": "string", "enum": list(opt_labels)},
            "option_scores": {
                "type": "object",
                "required": list(opt_labels),
                "properties": {
                    lbl: {"type": "number", "minimum": 1.0, "maximum": 10.0}
                    for lbl in opt_labels
                },
            },
            "option_ai_smell": {
                "type": "object",
                "properties": {
                    lbl: {"type": "number", "minimum": 0.0, "maximum": 10.0}
                    for lbl in opt_labels
                },
            },
            "winner_ai_smell": {"type": "number", "minimum": 0.0, "maximum": 10.0},
            "binary_checks": {
                "type": "object",
                "required": ["fact_quote_year_ok", "tts_and_subtitle_ok", "spoken_rhythm_ok", "save_comment_ai_ok"],
                "properties": {
                    "fact_quote_year_ok": {"type": "boolean"},
                    "tts_and_subtitle_ok": {"type": "boolean"},
                    "spoken_rhythm_ok": {"type": "boolean"},
                    "save_comment_ai_ok": {"type": "boolean"},
                },
            },
            "winner_strengths": {"type": "array", "items": {"type": "string"}},
            "winner_mandatory_fixes": {"type": "array", "items": {"type": "string"}, "minItems": 2},
            "body_spoken_fixes": {"type": "array", "items": {"type": "string"}},
            "caption_footnote_fixes": {"type": "array", "items": {"type": "string"}},
            "ai_smell_warnings": {"type": "array", "items": {"type": "string"}},
            "tts_homophone_warnings": {"type": "array", "items": {"type": "string"}},
            "predicted_jp_comment": {"type": "string"},
        },
    }


RANK_SCHEMA = _make_rank_schema(["OPT_1", "OPT_2", "OPT_3"])

HOOK_LAB_SCHEMA = {
    "type": "object",
    "required": [
        "channel_id", "hook_candidates", "winning_hook_0s", "winning_cover_headline",
        "why_winner_stops_scroll",
    ],
    "properties": {
        "channel_id": {"type": "string"},
        "hook_candidates": {"type": "array", "items": {"type": "string"}, "minItems": 6},
        "winning_hook_0s": {"type": "string", "minLength": 1},
        "winning_cover_headline": {"type": "string", "minLength": 1},
        "why_winner_stops_scroll": {"type": "string"},
    },
}

DEBATE_KANA_SCHEMA = {
    "type": "object",
    "required": [
        "channel_id", "simulated_comments", "want_to_comment_out_of_6",
        "upgraded_closing_cta_ja", "upgraded_caption_ja",
        "kana_homophone_fixes", "fact_check_flags",
    ],
    "properties": {
        "channel_id": {"type": "string"},
        "simulated_comments": {"type": "array", "items": {"type": "string"}, "minItems": 6},
        "want_to_comment_out_of_6": {"type": "integer", "minimum": 0, "maximum": 6},
        "upgraded_closing_cta_ja": {"type": "string"},
        "upgraded_caption_ja": {"type": "string"},
        "kana_homophone_fixes": {"type": "array", "items": {"type": "string"}},
        "fact_check_flags": {"type": "array", "items": {"type": "string"}},
    },
}

FINAL_REWRITE_SCHEMA = {
    "type": "object",
    "required": [
        "channel_id", "final_title_ja", "final_cover_headline_ja",
        "final_hook_0s", "final_script_ja", "final_caption_ja", "tts_reading_map",
    ],
    "properties": {
        "channel_id": {"type": "string"},
        "final_title_ja": {"type": "string", "minLength": 1},
        "final_cover_headline_ja": {"type": "string", "minLength": 1},
        "final_hook_0s": {"type": "string", "minLength": 1},
        "final_script_ja": {"type": "string", "minLength": 50},
        "final_caption_ja": {"type": "string", "minLength": 1},
        "tts_reading_map": {"type": "object"},
    },
}

ANTI_LAW12_DUEL_SCHEMA = {
    "type": "object",
    "required": ["channel_id", "winner_label", "score_a", "score_b", "natural_rhythm_note"],
    "properties": {
        "channel_id": {"type": "string"},
        "winner_label": {"type": "string", "enum": ["A", "B"]},
        "score_a": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "score_b": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "natural_rhythm_note": {"type": "string"},
    },
}

ROUND2_REJUDGE_SCHEMA = {
    "type": "object",
    "required": ["channel_id", "score", "ai_smell", "binary_ok", "verdict", "note"],
    "properties": {
        "channel_id": {"type": "string"},
        "score": {"type": "number", "minimum": 1.0, "maximum": 10.0},
        "ai_smell": {"type": "number", "minimum": 0.0, "maximum": 10.0},
        "binary_ok": {"type": "boolean"},
        "verdict": {"type": "string", "enum": ["PASS", "SWAP_TOPIC_TO_GATE_1"]},
        "note": {"type": "string"},
    },
}

state = {"blueprints": {}, "drafts": {}, "opt_maps": {}, "rankings": {}, "champions": {}, "polish": {}, "errors": []}
if resume and out_path.is_file():
    try:
        prev = json.loads(out_path.read_text(encoding="utf-8"))
        for k in ("blueprints", "drafts", "opt_maps", "rankings", "champions", "polish", "errors"):
            if k in prev:
                state[k] = prev[k]
        log(f"Resumed tournament checkpoint from {out_path}.")
    except Exception as exc:
        backup = out_path.with_name(f"{out_path.name}.corrupt.{int(time.time())}")
        try:
            backup.write_bytes(out_path.read_bytes())
        except Exception:
            pass
        raise RuntimeError(f"Tournament checkpoint {out_path} is corrupt (backed up to {backup}): {exc}") from exc


def _draft_valid(dr):
    return (
        isinstance(dr, dict)
        and len((dr.get("script_ja") or "").strip()) >= 50
        and bool((dr.get("title_ja") or "").strip())
    )


def _chunks(items, width):
    return [items[i : i + width] for i in range(0, len(items), width)]


def flush():
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.with_name(f"{out_path.name}.{os.getpid()}.{time.time_ns()}.tmp")
    tmp_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, out_path)


async def run_writer(wjob):
    ch = wjob["channel_id"]
    wid = wjob["writer_id"]
    prompt = (
        wjob["prompt"]
        + f"\n\n【出力指定】`channel_id`=\"{ch}\"、`writer_id`=\"{wid}\" を入れ、指定JSONスキーマで直ちに `finish` ツールを呼び出してください（外部コマンド不要）。"
    )
    for attempt in range(2):
        attempt_start = time.monotonic()
        try:
            res = await with_budget(
                lambda: agent(prompt=prompt, schema=WRITER_SCHEMA, role=f"{ch} | {wid}", model=writer_model),
                max_seconds=420,
            )
            if not _draft_valid(res):
                raise ValueError(f"Writer {ch}/{wid} returned empty or truncated script_ja/title_ja")
            res["channel_id"] = ch
            res["writer_id"] = wid
            if _script_lint is not None:
                try:
                    res["lint_report"] = _script_lint.lint_script(
                        ch,
                        res.get("script_ja", ""),
                        caption_ja=res.get("caption_ja", ""),
                        tts_reading_map=res.get("tts_reading_map"),
                    )
                except Exception:
                    pass
            state["drafts"].setdefault(ch, {})[wid] = res
            state["errors"] = [
                e for e in state["errors"]
                if not (e.get("phase") == "writer" and e.get("channel_id") == ch and e.get("writer_id") == wid)
            ]
            flush()
            return {"ok": True, "channel_id": ch, "writer_id": wid, "result": res}
        except BudgetExceeded:
            if (time.monotonic() - WORKFLOW_START) >= max_seconds - 15 or (time.monotonic() - attempt_start) < 410:
                raise
            if attempt == 0:
                continue
            state["errors"] = [
                e for e in state["errors"]
                if not (e.get("phase") == "writer" and e.get("channel_id") == ch and e.get("writer_id") == wid)
            ]
            state["errors"].append({"phase": "writer", "channel_id": ch, "writer_id": wid, "error": "timeout"})
            flush()
            return {"ok": False, "channel_id": ch, "writer_id": wid}
        except Exception as exc:
            if attempt == 1:
                state["errors"] = [
                    e for e in state["errors"]
                    if not (e.get("phase") == "writer" and e.get("channel_id") == ch and e.get("writer_id") == wid)
                ]
                state["errors"].append({"phase": "writer", "channel_id": ch, "writer_id": wid, "error": str(exc)})
                flush()
                return {"ok": False, "channel_id": ch, "writer_id": wid}


async def run_judge(jjob):
    ch = jjob["channel_id"]
    jid = jjob["judge_id"]
    j_schema = jjob.get("schema") or RANK_SCHEMA
    for attempt in range(2):
        attempt_start = time.monotonic()
        try:
            res = await with_budget(
                lambda: agent(prompt=jjob["prompt"], schema=j_schema, role=jjob["role"], model=judge_model),
                max_seconds=360,
            )
            if not isinstance(res, dict) or not isinstance(res.get("option_scores"), dict):
                raise ValueError(f"Judge {ch}/{jid} returned non-dict or missing option_scores")
            # Tokyo Studio v8.0: De-rotate per-judge swap-augmented option labels back to canonical OPT_1..OPT_N
            lmap = jjob.get("label_map") or {}
            if lmap:
                if res.get("winner_option") in lmap:
                    res["winner_option"] = lmap[res["winner_option"]]
                res["option_scores"] = {
                    lmap.get(k, k): v for k, v in (res.get("option_scores") or {}).items()
                }
                if isinstance(res.get("option_ai_smell"), dict):
                    res["option_ai_smell"] = {
                        lmap.get(k, k): v for k, v in res["option_ai_smell"].items()
                    }
            res["channel_id"] = ch
            res["judge_id"] = jid
            ranks_list = [
                r for r in state["rankings"].get(ch, [])
                if not (isinstance(r, dict) and r.get("judge_id") == jid)
            ]
            ranks_list.append(res)
            state["rankings"][ch] = ranks_list
            state["errors"] = [
                e for e in state["errors"]
                if not (e.get("phase") == "judge" and e.get("channel_id") == ch and e.get("judge_id") == jid)
            ]
            flush()
            return {"ok": True, "channel_id": ch, "judge_id": jid, "result": res}
        except BudgetExceeded:
            if (time.monotonic() - WORKFLOW_START) >= max_seconds - 15 or (time.monotonic() - attempt_start) < 350:
                raise
            if attempt == 0:
                continue
            state["errors"] = [
                e for e in state["errors"]
                if not (e.get("phase") == "judge" and e.get("channel_id") == ch and e.get("judge_id") == jid)
            ]
            state["errors"].append({"phase": "judge", "channel_id": ch, "judge_id": jid, "error": "timeout"})
            flush()
            return {"ok": False, "channel_id": ch, "judge_id": jid}
        except Exception as exc:
            if attempt == 1:
                state["errors"] = [
                    e for e in state["errors"]
                    if not (e.get("phase") == "judge" and e.get("channel_id") == ch and e.get("judge_id") == jid)
                ]
                state["errors"].append({"phase": "judge", "channel_id": ch, "judge_id": jid, "error": str(exc)})
                flush()
                return {"ok": False, "channel_id": ch, "judge_id": jid}


async def run_blueprint(ch_cfg):
    ch = ch_cfg["channel_id"]
    n_w = len(ch_cfg.get("writers") or [])
    palette_lines = ""
    if _script_lint is not None:
        try:
            pb = _script_lint.load_script_playbooks()
            palette_lines = "\n".join(
                f"- `{p['id']}` ({p['name_ja']}): {p['best_for']}"
                for p in (pb.get("narrative_style_palette") or [])
            )
        except Exception:
            palette_lines = ""
    prompt = (
        f"あなたは {ch} 専任ディレクター「{ch_cfg.get('director_name_ja', '')}（{ch_cfg.get('director_role_ja', '')}）」です。\n"
        "これから脚本チームが執筆に入る前に、**この1本の企画だけのために最も映える『固有の語り方・構成設計（Story Blueprint）』**をオーダーメイドしてください。\n"
        "【重要原則 — 硬いテンプレ禁止 & ブリーフ直訳禁止（Method D+ 実証ルール）】\n"
        "- 毎動画同じ型（例：『理由は3つあります／1つ目…2つ目…3つ目…』）に当てはめるとAI量産臭が出て点が半減するため、このネタ固有の素材・感情・スピード感から逆算して独自の語り方を設計せよ。\n"
        "- 企画メモ（topic_brief）の文言をそのまま台詞へコピペする『設計メモ直訳』を厳禁とし、視聴者の実生活に根ざした生きた情景・話し言葉へ必ず消化し直せ。\n"
        "- 結びの余韻はチャンネル気質に厳密一致させよ：K01/K06/K08（重厚報道・歴史）やK12/K13（深夜詩的・夫婦映画）では凡庸な『コメントで教えてください。』『保存しておいてください。』を厳禁とし、余韻の残る問いかけや静かな一言で締めよ（K05/K10/K11/K14のみ具体的な保存・2〜3択CTAを歓迎）。\n\n"
        f"【企画テーマ】\n{ch_cfg.get('topic_brief', '')}\n\n"
        f"【検証済み事実メモ】\n{ch_cfg.get('research_notes', '') or '（特記なし）'}\n\n"
        f"【語り方パレット（自由選択・独自ブレンド歓迎）】\n{palette_lines or '時刻カウントダウン型 / 結末逆算型 / 0.0秒会話直撃型 / 仮説検証反転型 / 一点ズーム型 / 視覚スケール連打型 / 一次証言型 / 常識破壊型 / 深夜の独白型'}\n\n"
        f"以下を設計し、`channel_id`=\"{ch}\"、`bespoke_writer_angles` に互いに大きく切り口が異なる {max(2, min(4, n_w))} 本の作家アングル案を入れて `finish` を呼べ（外部コマンド不要）。"
    )
    for attempt in range(2):
        attempt_start = time.monotonic()
        try:
            res = await with_budget(
                lambda: agent(prompt=prompt, schema=STORY_BLUEPRINT_SCHEMA, role=f"{ch} | Phase 0.5 Story Blueprint", model=judge_model),
                max_seconds=240,
            )
            if isinstance(res, dict) and res.get("custom_structure_ja"):
                res["channel_id"] = ch
                state["blueprints"][ch] = res
                state["errors"] = [
                    e for e in state["errors"]
                    if not (e.get("phase") == "blueprint" and e.get("channel_id") == ch)
                ]
                flush()
                return {"ok": True, "channel_id": ch}
        except BudgetExceeded:
            if (time.monotonic() - WORKFLOW_START) >= max_seconds - 15 or (time.monotonic() - attempt_start) < 230:
                raise
            if attempt == 0:
                continue
            state["errors"].append({"phase": "blueprint", "channel_id": ch, "error": "timeout"})
            flush()
            return {"ok": False, "channel_id": ch}
        except Exception as exc:
            if attempt == 1:
                state["errors"].append({"phase": "blueprint", "channel_id": ch, "error": str(exc)})
                flush()
                return {"ok": False, "channel_id": ch}
    return {"ok": False, "channel_id": ch}


async def execute_tournament(scope):
    phase(f"Phase 0.5 (v8.1): Per-Video Custom Story Blueprint by Specialist Directors (max_concurrent={max_concurrent})")
    pending_bp = [c for c in channels if not isinstance(state["blueprints"].get(c["channel_id"]), dict)]
    if pending_bp:
        log(f"Crafting bespoke per-video Story Blueprints for {len(pending_bp)} channel(s)...")
        await pipeline(
            _chunks(pending_bp, max_concurrent),
            lambda batch: parallel(batch, run_blueprint) if len(batch) > 1 else run_blueprint(batch[0]),
        )

    phase(f"Phase 1: Divergent Japanese Scriptwriters with Custom Blueprints (max_concurrent={max_concurrent})")
    all_wjobs = []
    for ch_cfg in channels:
        ch = ch_cfg["channel_id"]
        bp = state["blueprints"].get(ch)
        bespoke_angles = list((bp or {}).get("bespoke_writer_angles") or [])
        bp_block = ""
        if isinstance(bp, dict) and bp.get("custom_structure_ja"):
            bp_block = (
                "\n【Phase 0.5 専任ディレクター発注書（この1本専用の語り方設計 — 硬い共通テンプレより優先せよ）】\n"
                f"- この動画の感情の核: {bp.get('emotional_core_ja', '')}\n"
                f"- 採用スタイル: {bp.get('chosen_narrative_mode', '')}\n"
                f"- このネタ固有の最適構成: {bp.get('custom_structure_ja', '')}\n"
                f"- 呼吸・リズム指定: {bp.get('pacing_rhythm_ja', '')}\n"
                f"- このネタで絶対避けるべきマンネリ型: {bp.get('avoid_formula_ja', '')}\n"
                "- 【実証鉄則】企画メモの語句をそのまま書き写さず生きた日本語情景へ消化せよ。書き言葉・『理由は3つあります』型を排し、声に出して気持ちいい短文・長文の緩急（音読リズム）で書け。\n"
            )
        for w_idx, w in enumerate(ch_cfg["writers"]):
            if _draft_valid((state["drafts"].get(ch) or {}).get(w["writer_id"])):
                continue
            w_copy = dict(w)
            if bp_block:
                extra_angle = (
                    f"- あなた専用の切り口ミッション: {bespoke_angles[w_idx]}\n"
                    if w_idx < len(bespoke_angles)
                    else ""
                )
                w_copy["prompt"] = w["prompt"] + bp_block + extra_angle
            all_wjobs.append(w_copy)
    log(f"Launching {len(all_wjobs)} pending divergent writers across {len(channels)} channels (max_concurrent={max_concurrent})...")
    if all_wjobs:
        await pipeline(
            _chunks(all_wjobs, max_concurrent),
            lambda batch: parallel(batch, run_writer) if len(batch) > 1 else run_writer(batch[0]),
        )

    phase(f"Phase 2: Blind Channel-Dedicated Specialist Judging (gentle max_concurrent={max_concurrent})")
    all_jjobs = []
    opt_maps = {}
    for ch_cfg in channels:
        ch = ch_cfg["channel_id"]
        drafts_by_w = state["drafts"].get(ch, {})
        ordered_w = [w["writer_id"] for w in ch_cfg["writers"] if _draft_valid(drafts_by_w.get(w["writer_id"]))]
        if len(ordered_w) < 2:
            log(f"WARN {ch}: only {len(ordered_w)} valid draft(s) available, skipping blind tournament")
            state["champions"].pop(ch, None)
            state["polish"].pop(ch, None)
            continue
        # Deterministic rotation per channel so OPT_1 is not always Writer A
        rot = sum(ord(c) for c in ch) % len(ordered_w)
        rotated = ordered_w[rot:] + ordered_w[:rot]
        opt_labels = [f"OPT_{i + 1}" for i in range(len(rotated))]
        opt_map = dict(zip(opt_labels, rotated))
        opt_maps[ch] = opt_map

        # If the draft set changed across resumes (e.g. 2->3 drafts), invalidate prior OPT_* rankings,
        # stale champions, and stale polish so invalidated winners NEVER leak into Phase 3 or summary.
        prev_opt_map = state.setdefault("opt_maps", {}).get(ch)
        if prev_opt_map != opt_map:
            if state["rankings"].get(ch) or ch in state["champions"]:
                log(f"INFO {ch}: opt_map changed ({prev_opt_map} -> {opt_map}); resetting stale Phase 2/3 state.")
            state["rankings"][ch] = []
            state["champions"].pop(ch, None)
            state["polish"].pop(ch, None)
            state["opt_maps"][ch] = opt_map
            flush()

        j_schema = _make_rank_schema(opt_labels)
        opt_list_str = " / ".join(opt_labels)
        n_opts = len(opt_labels)

        done_jids = {r.get("judge_id") for r in state["rankings"].get(ch, []) if isinstance(r, dict)}
        canon_pairs = list(opt_map.items())

        for j_idx, jbase in enumerate(ch_cfg["judges"]):
            if jbase["judge_id"] in done_jids:
                continue
            # Tokyo Studio v8.0: Per-judge swap-augmented rotation eliminates LLM first-position bias!
            j_shift = j_idx % n_opts
            rotated_pairs = canon_pairs[j_shift:] + canon_pairs[:j_shift]
            label_map = {}
            bundle_parts = []
            for p_i, (canon_key, wid) in enumerate(rotated_pairs):
                disp_key = opt_labels[p_i]
                label_map[disp_key] = canon_key
                dr = drafts_by_w[wid]
                lr = dr.get("lint_report") or {}
                lint_note = ""
                if lr:
                    lint_note = (
                        f"自動リント計測: {lr.get('char_count', 0)}文字(推定{lr.get('est_duration_s', 0)}秒) "
                        f"| 冒頭1文={lr.get('first_sentence_chars', 0)}文字 | Lint={lr.get('lint_score', 10)}/10 "
                        f"| 自動検出エラー={lr.get('errors') or 'なし'} | 注意={lr.get('warnings') or 'なし'}\n"
                    )
                bundle_parts.append(
                    f"=== {disp_key} ===\n"
                    f"タイトル案: {dr.get('title_ja', '')}\n"
                    f"冒頭0.0秒1文目: {dr.get('hook_0s_line', '')}\n"
                    f"{lint_note}"
                    f"ナレーション全文:\n{dr.get('script_ja', '')}\n"
                    f"キャプション案:\n{dr.get('caption_ja', '')}\n"
                )
            bundle_text = "\n".join(bundle_parts)
            full_prompt = (
                jbase["prompt_prefix"]
                + f"\n【完全ブラインド比較対象（{n_opts}案の執筆者・提示順序は審査員ごとにシャッフル済み）】\n"
                + bundle_text
                + f"\n上記{n_opts}案（{opt_list_str}）を厳格比較し、`channel_id`=\"{ch}\"、`judge_id`=\"{jbase['judge_id']}\" を入れて指定JSONスキーマで `finish` を呼べ（外部コマンド不要）。"
            )
            all_jjobs.append({
                "channel_id": ch,
                "judge_id": jbase["judge_id"],
                "role": jbase["role"],
                "prompt": full_prompt,
                "schema": j_schema,
                "label_map": label_map,
            })

    log(f"Launching {len(all_jjobs)} pending specialist Japanese judges across {len(opt_maps)} channels (max_concurrent={max_concurrent})...")
    if all_jjobs:
        await pipeline(
            _chunks(all_jjobs, max_concurrent),
            lambda batch: parallel(batch, run_judge) if len(batch) > 1 else run_judge(batch[0]),
        )

    # Compute Champion per channel using weighted mean score (Director x1.35, Niche Personas x1.0) + Hard Floor Gate v7.5
    ch_cfg_map = {c["channel_id"]: c for c in channels}
    for ch, opt_map in opt_maps.items():
        ranks = state["rankings"].get(ch, [])
        if not ranks:
            log(f"WARN {ch}: 0 judge verdicts available — skipping champion selection")
            state["champions"].pop(ch, None)
            state["polish"].pop(ch, None)
            continue
        totals = {k: 0.0 for k in opt_map}
        w_sum = 0.0
        votes = {k: 0 for k in opt_map}
        dir_fixes, per_fixes = [], []
        dir_body_fixes, per_body_fixes = [], []
        dir_caption_fixes, per_caption_fixes = [], []
        tts_warns = []
        comments = []
        ai_smells = []
        all_bin_ok = True
        for r in ranks:
            jid = r.get("judge_id", "")
            is_dir = jid.startswith("director_")
            w = 1.35 if is_dir else 1.0
            w_sum += w
            win = r.get("winner_option", "")
            if win in votes:
                votes[win] += 1
            sc_map = r.get("option_scores") or {}
            for k in opt_map:
                totals[k] += float(sc_map.get(k, 5.0)) * w
            if r.get("winner_ai_smell") is not None:
                ai_smells.append(float(r["winner_ai_smell"]))
            bchk = r.get("binary_checks") or {}
            if bchk and not all(bool(bchk.get(bk, False)) for bk in ("fact_quote_year_ok", "tts_and_subtitle_ok", "spoken_rhythm_ok", "save_comment_ai_ok")):
                all_bin_ok = False
            # Tokyo Studio v8.0: Prioritize Specialist Director fixes ahead of persona fixes before slicing!
            (dir_fixes if is_dir else per_fixes).extend(r.get("winner_mandatory_fixes") or [])
            (dir_body_fixes if is_dir else per_body_fixes).extend(r.get("body_spoken_fixes") or [])
            (dir_caption_fixes if is_dir else per_caption_fixes).extend(r.get("caption_footnote_fixes") or [])
            tts_warns.extend(r.get("tts_homophone_warnings") or [])
            cmt = (r.get("predicted_jp_comment") or "").strip()
            if cmt:
                comments.append(f"[{jid}] {cmt}")
        fixes = dir_fixes + per_fixes
        body_fixes = dir_body_fixes + per_body_fixes
        caption_fixes = dir_caption_fixes + per_caption_fixes
        means = {k: round(totals[k] / max(w_sum, 1e-6), 2) for k in opt_map}
        champ_opt = max(means.items(), key=lambda kv: kv[1])[0]
        champ_wid = opt_map[champ_opt]
        cm_cfg = ch_cfg_map.get(ch) or {}
        floor_min = float(cm_cfg.get("script_floor") or (7.8 if cm_cfg.get("format") == "long_16x9" else 7.5))
        max_ai = float(cm_cfg.get("max_ai_smell") or (3.0 if cm_cfg.get("format") == "long_16x9" else 3.5))
        avg_ai = round(sum(ai_smells) / len(ai_smells), 2) if ai_smells else 0.0
        floor_passed = (means[champ_opt] >= floor_min) and (avg_ai <= max_ai) and all_bin_ok
        champ_entry = {
            "champion_option": champ_opt,
            "champion_writer": champ_wid,
            "champion_score": means[champ_opt],
            "script_floor": floor_min,
            "avg_ai_smell": avg_ai,
            "binary_checks_all_ok": all_bin_ok,
            "hard_floor_verdict": "PASS" if floor_passed else "REWRITE_ROUND_2",
            "option_means": means,
            "option_votes": votes,
            "option_to_writer": opt_map,
            "champion_draft": state["drafts"][ch][champ_wid],
            "mandatory_fixes": fixes[:10],
            "body_spoken_fixes": body_fixes[:6],
            "caption_footnote_fixes": caption_fixes[:10],
            "tts_homophone_warnings": tts_warns[:8],
            "predicted_jp_comments": comments,
        }
        # Preserve already-completed Phase 3/4 polish for the same champion across resume runs
        prev_pol = state["polish"].get(ch) or {}
        if prev_pol.get("champion_writer") == champ_wid:
            for pkey in ("hook_lab", "debate_kana", "final_rewrite"):
                if pkey in prev_pol:
                    champ_entry[pkey] = prev_pol[pkey]
        state["champions"][ch] = champ_entry
    # Persist Phase 2 champions immediately so an outer timeout in Phase 3 never loses Phase 2 winners
    flush()

    phase(f"Phase 3 (v7.0): Hook Lab + Debate Comment Simulator & Kana/Fact Audit (max_concurrent={max_concurrent})")
    ch_meta = {c["channel_id"]: c for c in channels}
    active_chs = [c["channel_id"] for c in channels if c["channel_id"] in state["champions"]]
    polish_jobs = []
    for ch in active_chs:
        champ = state["champions"][ch]
        champ_wid = champ["champion_writer"]
        done_p = state["polish"].get(ch) or {}
        if done_p.get("champion_writer") != champ_wid:
            # Invalidate stale polish from a prior champion when resume crowns a different winner
            done_p = {"champion_writer": champ_wid}
            state["polish"][ch] = done_p
        dr = champ["champion_draft"]
        cm = ch_meta[ch]
        if "hook_lab" not in done_p:
            polish_jobs.append({
                "kind": "hook_lab",
                "channel_id": ch,
                "champion_writer": champ_wid,
                "role": f"{ch} | Hook Lab (6 Hooks + Cover 35%)",
                "schema": HOOK_LAB_SCHEMA,
                "prompt": (
                    f"あなたは日本TikTokバズ研究の専門構成作家です（チャンネル: {ch} / {cm.get('genre_jp', '')}）。\n"
                    f"基準（9.0点アンカー）: {cm.get('viral_anchor_jp', '')}\n\n"
                    f"【優勝脚本】\nタイトル: {dr.get('title_ja', '')}\n"
                    f"現在の冒頭0.0秒: {dr.get('hook_0s_line', '')}\n"
                    f"本文:\n{dr.get('script_ja', '')}\n\n"
                    "【ミッション】\n"
                    "1. 親指を0.8秒で止める『冒頭0.0〜3.0秒フック案』を異なる切り口で6案作成せよ（前置き・AIテンプレ厳禁）。\n"
                    "2. 6案から最強の1案（`winning_hook_0s`）とスマホ35%縮小でも一撃で読める短尺カバー見出し（`winning_cover_headline`）を決定せよ。\n"
                    f"`channel_id`=\"{ch}\" を入れて指定JSONで直ちに `finish` を呼べ（外部コマンド不要）。"
                ),
            })
        if "debate_kana" not in done_p:
            polish_jobs.append({
                "kind": "debate_kana",
                "channel_id": ch,
                "champion_writer": champ_wid,
                "role": f"{ch} | Debate Room (6 JP) + Kana/Fact Audit",
                "schema": DEBATE_KANA_SCHEMA,
                "prompt": (
                    f"あなたは日本のSNSコメント設計士兼・NHK校閲プロです（チャンネル: {ch} / {cm.get('genre_jp', '')}）。\n\n"
                    f"【優勝脚本】\nタイトル: {dr.get('title_ja', '')}\n"
                    f"本文:\n{dr.get('script_ja', '')}\n"
                    f"キャプション:\n{dr.get('caption_ja', '')}\n\n"
                    "【ミッション — 『0コメント病』撲滅＋TTS誤読/史実チェック】\n"
                    "1. 立場や世代が異なる6人の日本人視聴者がコメント欄に書きそうなリアルな賛否・体験談コメントを6本生成し、本気でコメント欄を開きたくなる人数（0〜6）を厳格判定せよ。\n"
                    "2. 4/6未満なら、議論・共感・地元/体験談が自然に爆発する『締めの問いかけ（upgraded_closing_cta_ja — ※K01/K06/K08/K12/K13では凡庸な『コメントで教えてください。』『保存しておいてください。』厳禁）』と『改良キャプション（upgraded_caption_ja、ハッシュタグ4〜5個、credits.txt/#fyp厳禁）』へ磨き上げよ。\n"
                    "3. 全文からTTS誤読地雷（巨大墓・は約・農水大臣・難読人名/地名・単位）をすべて洗い出し、安全なひらがな読み修正案（`kana_homophone_fixes`）と史実・数値の疑問点（`fact_check_flags`）を列挙せよ。\n"
                    f"`channel_id`=\"{ch}\" を入れて指定JSONで直ちに `finish` を呼べ（外部コマンド不要）。"
                ),
            })

    async def run_polish(pjob):
        ch = pjob["channel_id"]
        kind = pjob["kind"]
        champ_wid = pjob["champion_writer"]
        for attempt in range(2):
            attempt_start = time.monotonic()
            try:
                res = await with_budget(
                    lambda: agent(prompt=pjob["prompt"], schema=pjob["schema"], role=pjob["role"], model=judge_model),
                    max_seconds=300,
                )
                if not isinstance(res, dict):
                    raise ValueError(f"Polish {ch}/{kind} returned non-dict result")
                res["channel_id"] = ch
                if kind == "final_rewrite" and _script_lint is not None:
                    try:
                        res["lint_report"] = _script_lint.lint_script(
                            ch,
                            res.get("final_script_ja", ""),
                            caption_ja=res.get("final_caption_ja", ""),
                            tts_reading_map=res.get("tts_reading_map"),
                        )
                    except Exception:
                        pass
                bucket = state["polish"].setdefault(ch, {"champion_writer": champ_wid})
                bucket["champion_writer"] = champ_wid
                bucket[kind] = res
                if ch in state["champions"]:
                    state["champions"][ch][kind] = res
                state["errors"] = [
                    e for e in state["errors"]
                    if not (e.get("phase") == kind and e.get("channel_id") == ch)
                ]
                flush()
                return {"ok": True, "channel_id": ch, "kind": kind}
            except BudgetExceeded:
                if (time.monotonic() - WORKFLOW_START) >= max_seconds - 15 or (time.monotonic() - attempt_start) < 290:
                    raise
                if attempt == 0:
                    log(f"WARN {pjob['role']} timed out, retrying once...")
                    continue
                state["errors"] = [
                    e for e in state["errors"]
                    if not (e.get("phase") == kind and e.get("channel_id") == ch)
                ]
                state["errors"].append({"phase": kind, "channel_id": ch, "error": "timeout"})
                flush()
                return {"ok": False, "channel_id": ch, "kind": kind}
            except Exception as exc:
                if attempt == 1:
                    state["errors"] = [
                        e for e in state["errors"]
                        if not (e.get("phase") == kind and e.get("channel_id") == ch)
                    ]
                    state["errors"].append({"phase": kind, "channel_id": ch, "error": str(exc)})
                    flush()
                    return {"ok": False, "channel_id": ch, "kind": kind}

    if polish_jobs:
        log(f"Launching {len(polish_jobs)} Phase 3 polish jobs (Hook Lab + Debate/Kana) at max_concurrent={max_concurrent}...")
        await pipeline(
            _chunks(polish_jobs, max_concurrent),
            lambda batch: parallel(batch, run_polish) if len(batch) > 1 else run_polish(batch[0]),
        )
    for ch in active_chs:
        pdata = state["polish"].get(ch) or {}
        if pdata.get("champion_writer") == state["champions"][ch]["champion_writer"]:
            for pkey in ("hook_lab", "debate_kana", "final_rewrite"):
                if pkey in pdata:
                    state["champions"][ch][pkey] = pdata[pkey]

    # Phase 4 (v8.0): Final Rewrite & Lock — pure Japanese 2-Bucket Merge + Anti-LAW-12 Blind A/B Duel & Rollback
    phase(f"Phase 4 (v8.0): Final Rewrite & Lock (Anti-Patch-Overload 2-Bucket Merge, max_concurrent={max_concurrent})")
    rewrite_jobs = []
    for ch in active_chs:
        champ = state["champions"][ch]
        champ_wid = champ["champion_writer"]
        done_p = state["polish"].get(ch) or {}
        if "final_rewrite" in done_p and done_p.get("champion_writer") == champ_wid:
            continue
        dr = champ["champion_draft"]
        cm = ch_meta[ch]
        hl = champ.get("hook_lab") or {}
        dk = champ.get("debate_kana") or {}
        dr_lint = dr.get("lint_report") or {}
        lint_fix_note = (
            f"\n【自動リント必須解消項目（Tokyo Studio v8.1 script_lint）】\n"
            f"文字数={dr_lint.get('char_count', 0)} / エラー={json.dumps(dr_lint.get('errors') or [], ensure_ascii=False)} / 注意={json.dumps(dr_lint.get('warnings') or [], ensure_ascii=False)}\n"
            if dr_lint and (dr_lint.get("errors") or dr_lint.get("warnings"))
            else ""
        )
        is_long = cm.get("format") == "long_16x9"
        char_target = "2,050〜2,320文字（5章構成）" if is_long else "455〜500文字（3〜4の自然な会話ビート）"
        round2_note = (
            "\n【重要: Round 2 救済リライト】Phase 2でフロア基準未達だったため、専任ディレクターの必須修正をすべて解決し、"
            f"フロア {champ.get('script_floor')} 以上・AI臭 {cm.get('max_ai_smell', 3.5)} 以下を達成せよ。\n"
            if champ.get("hard_floor_verdict") == "REWRITE_ROUND_2"
            else ""
        )
        rewrite_jobs.append({
            "kind": "final_rewrite",
            "channel_id": ch,
            "champion_writer": champ_wid,
            "role": f"{ch} | Phase 4 Final Rewrite & Lock",
            "schema": FINAL_REWRITE_SCHEMA,
            "prompt": (
                f"あなたは {ch}（{cm.get('genre_jp', '')}）専任の最終仕上げ編集長です。\n"
                "以下の優勝原稿・Hook Lab・Debate Room・2区分修正指示を統合し、レンダリング直前の完全最終稿（final_script_ja）を仕上げてください。\n"
                f"{round2_note}\n"
                "【鉄則 — Anti-Patch-Overload（LAW-12）＆ 音読リライト（Method D+ 優勝法則）】\n"
                f"- 読み上げ本文（`final_script_ja`）は **{char_target}** に収め、必ず声に出して読む前提（音読）で硬い書き言葉・設計メモの直訳表現を削ぎ落とし、短文パンチと余白のある中文の緩急をつけよ。\n"
                "- 【本文修正（話し言葉）】のみを本文へ自然に反映し、【キャプション補足（注記・詳細）】は必ず `final_caption_ja` へ逃がして電報調・Wikipedia化を防げ。\n"
                "- K01/K06/K08/K12/K13では凡庸なSNS定型尾（『コメントで教えてください。』『保存しておいてください。』）を本文へ付けず、番組・映画としての余韻で締めよ。\n"
                "- 本文は正しい漢字表記（平仮名逃げ厳禁）、読み注意語は `tts_reading_map` に分離せよ。\n\n"
                f"【元原稿】\nタイトル: {dr.get('title_ja', '')}\n本文:\n{dr.get('script_ja', '')}\n\n"
                f"【Hook Lab 採用案】\n冒頭フック: {hl.get('winning_hook_0s', dr.get('hook_0s_line', ''))}\nカバー見出し: {hl.get('winning_cover_headline', '')}\n\n"
                f"【本文修正（話し言葉）】\n{json.dumps(champ.get('body_spoken_fixes') or champ.get('mandatory_fixes') or [], ensure_ascii=False)}\n\n"
                f"【キャプション補足（注記・詳細）】\n{json.dumps(champ.get('caption_footnote_fixes') or [], ensure_ascii=False)}\n\n"
                f"【Debate CTA / Kana修正】\n締めCTA: {dk.get('upgraded_closing_cta_ja', '')}\nキャプション案: {dk.get('upgraded_caption_ja', dr.get('caption_ja', ''))}\nKana/Fact注意: {json.dumps((dk.get('kana_homophone_fixes') or []) + (dk.get('fact_check_flags') or []), ensure_ascii=False)}\n"
                f"{lint_fix_note}\n"
                f"`channel_id`=\"{ch}\" を入れて指定JSONで直ちに `finish` を呼べ（外部コマンド不要）。"
            ),
        })
    if rewrite_jobs:
        log(f"Launching {len(rewrite_jobs)} Phase 4 Final Rewrite & Lock jobs at max_concurrent={max_concurrent}...")
        await pipeline(
            _chunks(rewrite_jobs, max_concurrent),
            lambda batch: parallel(batch, run_polish) if len(batch) > 1 else run_polish(batch[0]),
        )
    for ch in active_chs:
        pdata = state["polish"].get(ch) or {}
        if pdata.get("champion_writer") == state["champions"][ch]["champion_writer"] and "final_rewrite" in pdata:
            state["champions"][ch]["final_rewrite"] = pdata["final_rewrite"]

    # Phase 4.5 (v8.0): Blind Anti-LAW-12 A/B Duel & Round-2 Floor Gate Enforcement
    phase(f"Phase 4.5 (v8.0): Blind Anti-LAW-12 Duel & Hard-Floor Gate (max_concurrent={max_concurrent})")
    duel_jobs = []
    rejudge_jobs = []
    for ch in active_chs:
        champ = state["champions"][ch]
        champ_wid = champ["champion_writer"]
        done_p = state["polish"].get(ch) or {}
        fr = champ.get("final_rewrite")
        if not isinstance(fr, dict) or not (fr.get("final_script_ja") or "").strip():
            continue
        cm = ch_meta[ch]
        dr = champ["champion_draft"]
        if "anti_law12_duel" not in done_p:
            # Deterministic blind A/B flip per channel to avoid position bias
            orig_is_a = (sum(ord(c) for c in ch) % 2 == 0)
            txt_a = dr.get("script_ja", "") if orig_is_a else fr.get("final_script_ja", "")
            txt_b = fr.get("final_script_ja", "") if orig_is_a else dr.get("script_ja", "")
            duel_jobs.append({
                "kind": "anti_law12_duel",
                "channel_id": ch,
                "champion_writer": champ_wid,
                "orig_is_a": orig_is_a,
                "role": f"{ch} | Anti-LAW-12 Blind A/B Duel",
                "schema": ANTI_LAW12_DUEL_SCHEMA,
                "prompt": (
                    f"あなたは {ch}（{cm.get('genre_jp', '')}）専任のブラインド構成審査官です。\n"
                    "以下の2本の原稿（A / B）は同じ企画の別バージョンです。どちらが『人間が聴いて自然で引き込まれる話し言葉リズム（LAW-12: 電報調・Wikipedia化なし）』かを完全ブラインドで判定せよ。\n\n"
                    f"=== A ===\n{txt_a}\n\n=== B ===\n{txt_b}\n\n"
                    f"`channel_id`=\"{ch}\" を入れ、A/Bの10点満点スコアと勝者（A or B）を指定JSONで直ちに `finish` せよ。"
                ),
            })
        if champ.get("hard_floor_verdict") == "REWRITE_ROUND_2" and "round2_rejudge" not in done_p:
            floor_min = float(champ.get("script_floor") or 7.5)
            max_ai = float(cm.get("max_ai_smell") or 3.5)
            rejudge_jobs.append({
                "kind": "round2_rejudge",
                "channel_id": ch,
                "champion_writer": champ_wid,
                "role": f"{ch} | Round-2 Hard Floor Re-Judge",
                "schema": ROUND2_REJUDGE_SCHEMA,
                "prompt": (
                    f"あなたは {ch}（{cm.get('genre_jp', '')}）専任ディレクターです。\n"
                    f"以下の Round-2 修正稿が Gate 2 ハードフロア（スコア >= {floor_min}、AI臭 <= {max_ai}、事実/誤読/リズム/保存の4基準合格）を満たしたか最終判定せよ。\n"
                    "基準未達なら妥協せず `verdict=\"SWAP_TOPIC_TO_GATE_1\"` を出せ。\n\n"
                    f"タイトル: {fr.get('final_title_ja', '')}\n本文:\n{fr.get('final_script_ja', '')}\nキャプション:\n{fr.get('final_caption_ja', '')}\n\n"
                    f"`channel_id`=\"{ch}\" を入れて指定JSONで直ちに `finish` せよ。"
                ),
            })

    if duel_jobs or rejudge_jobs:
        combined_v8 = duel_jobs + rejudge_jobs
        log(f"Launching {len(duel_jobs)} Anti-LAW-12 duels + {len(rejudge_jobs)} Round-2 floor re-judges...")
        await pipeline(
            _chunks(combined_v8, max_concurrent),
            lambda batch: parallel(batch, run_polish) if len(batch) > 1 else run_polish(batch[0]),
        )
    for ch in active_chs:
        champ = state["champions"][ch]
        pdata = state["polish"].get(ch) or {}
        if pdata.get("champion_writer") != champ["champion_writer"]:
            continue
        duel = pdata.get("anti_law12_duel")
        if isinstance(duel, dict) and isinstance(champ.get("final_rewrite"), dict):
            orig_is_a = (sum(ord(c) for c in ch) % 2 == 0)
            orig_sc = float(duel["score_a"] if orig_is_a else duel["score_b"])
            rew_sc = float(duel["score_b"] if orig_is_a else duel["score_a"])
            orig_won = (duel.get("winner_label") == ("A" if orig_is_a else "B"))
            champ["anti_law12_duel"] = {**duel, "orig_score": orig_sc, "rewritten_score": rew_sc, "rolled_back": False}
            orig_lint_ok = bool(((champ.get("champion_draft") or {}).get("lint_report") or {}).get("pass", True))
            if (
                orig_won
                and orig_sc > rew_sc + 0.25
                and champ.get("hard_floor_verdict") == "PASS"
                and orig_lint_ok
                and not champ["final_rewrite"].get("rolled_back_from_duel")
            ):
                # Auto-rollback body to the smoother lint-clean original champion while preserving tts_reading_map & caption!
                champ["final_rewrite"]["final_script_ja_discarded"] = champ["final_rewrite"]["final_script_ja"]
                champ["final_rewrite"]["final_script_ja"] = champ["champion_draft"]["script_ja"]
                champ["final_rewrite"]["rolled_back_from_duel"] = True
                if _script_lint is not None:
                    try:
                        champ["final_rewrite"]["lint_report"] = _script_lint.lint_script(
                            ch,
                            champ["final_rewrite"]["final_script_ja"],
                            caption_ja=champ["final_rewrite"].get("final_caption_ja", ""),
                            tts_reading_map=champ["final_rewrite"].get("tts_reading_map"),
                        )
                    except Exception:
                        pass
                champ["anti_law12_duel"]["rolled_back"] = True
                log(f"ROLLBACK {ch}: Anti-LAW-12 duel preferred ORIG ({orig_sc:.2f} vs {rew_sc:.2f}); preserved smoother champion body.")
        rj = pdata.get("round2_rejudge")
        if isinstance(rj, dict):
            champ["round2_rejudge"] = rj
            floor_min = float(champ.get("script_floor") or 7.5)
            max_ai = float(ch_meta[ch].get("max_ai_smell") or 3.5)
            r2_pass = (
                rj.get("verdict") == "PASS"
                and float(rj.get("score", 0.0)) >= floor_min
                and float(rj.get("ai_smell", 10.0)) <= max_ai
                and bool(rj.get("binary_ok", False))
            )
            champ["hard_floor_verdict"] = "PASS_ROUND_2" if r2_pass else "SWAP_TOPIC_TO_GATE_1"
            champ["champion_score"] = max(float(champ.get("champion_score", 0.0)), round(float(rj.get("score", 0.0)), 2))

    log("Total tournament tokens:", tokens_used(scope))


try:
    await with_budget(
        execute_tournament,
        max_agents=len(channels) * 32 + 12,
        max_seconds=max_seconds,
    )
except BudgetExceeded:
    log("WARN outer tournament budget reached — partial checkpoint saved cleanly.")
finally:
    flush()

summary = {
    ch: {
        "winner": info["champion_writer"],
        "score": info["champion_score"],
        "script_floor": info.get("script_floor"),
        "hard_floor_verdict": info.get("hard_floor_verdict"),
        "has_final_rewrite": bool(info.get("final_rewrite")),
        "final_lint_pass": bool(((info.get("final_rewrite") or {}).get("lint_report") or {}).get("pass", False)),
        "votes": info["option_votes"],
        "title": (info.get("final_rewrite") or {}).get("final_title_ja") or info["champion_draft"].get("title_ja", ""),
    }
    for ch, info in sorted(state["champions"].items())
}
log(f"Tournament complete for {len(summary)} channels -> {out_path}")
print(json.dumps({"channels_completed": len(summary), "champions": summary, "errors": len(state["errors"])}, ensure_ascii=False))
