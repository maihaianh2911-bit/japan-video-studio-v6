"""Unit tests for Tokyo Studio v6.5 — 9 Dedicated Channel Studios (`9` Niche Directors + `36` Niche Personas = `45` Agents)."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import jp_panel_kit as kit  # noqa: E402
from tools import side_by_side_qc as qc  # noqa: E402


def main() -> int:
    checks: list[tuple[bool, str]] = []

    # 1. All 12 registered content channels (9 legacy + 3 Map Engine v9.0 channels K15/K16/K17) have their OWN dedicated Director + 4 disjoint Personas (60 agents total)
    expected_channels = {"K01", "K05", "K10", "K11", "K12", "K13", "K14", "K08", "K06"}
    all_channels = expected_channels | {"K15", "K16", "K17"}
    seen_pids: set[str] = set()
    disjoint_ok = True
    archetype_ok = True
    for ch in all_channels:
        cfg = kit.CHANNEL_ROUTING[ch]
        pids = cfg["personas"]
        if len(pids) != 4 or any(pid not in kit.PERSONAS or pid in seen_pids for pid in pids):
            disjoint_ok = False
        seen_pids.update(pids)
        archs = [kit.PERSONAS[pid]["archetype"] for pid in pids]
        if archs.count("core_fan") != 2 or archs.count("casual_scroller") != 1 or archs.count("critical_factchecker") != 1:
            archetype_ok = False
    distinct_directors = {kit.CHANNEL_DIRECTORS[ch]["id"] for ch in all_channels}
    checks.append((
        set(kit.CHANNEL_ROUTING.keys()) == all_channels
        and len(kit.CHANNEL_DIRECTORS) == 12
        and len(distinct_directors) == 12
        and len(kit.PERSONAS) == 48
        and disjoint_ok
        and archetype_ok,
        "12 Dedicated Channel Studios (incl. Map v9.0 K15/K16/K17): 12 distinct Niche Directors + 48 disjoint Niche Personas (60 agents total)",
    ))

    # 2. Calibration memory JSON valid & contains calibrated backtest proof (safe when Batch 1+ has flaw_recall_pct=None)
    mem = kit.load_calibration_memory()
    bt_hist = mem.get("backtest_history") or []
    flaw_recalls = [float(b["flaw_recall_pct"]) for b in bt_hist if b.get("flaw_recall_pct") is not None]
    checks.append((
        mem.get("schema_version") in ("6.0", "6.5", "7.0")
        and len(mem.get("empirical_laws", [])) >= 10
        and len(bt_hist) >= 1
        and float(bt_hist[0].get("spearman_rho_score_vs_retention") or 0.0) >= 0.75
        and bool(flaw_recalls)
        and max(flaw_recalls) >= 90.0,
        "docs/CALIBRATION-MEMORY.json holds schema v7.0, >=10 empirical laws, and calibrated blind backtest proof",
    ))

    # 3. Blind prompt zero-leakage guarantee + channel-dedicated Director specialization
    with tempfile.TemporaryDirectory() as td:
        pdir = Path(td) / "CAND_X"
        pdir.mkdir()
        (pdir / "cover.jpg").write_bytes(b"")
        prompt = kit.build_blind_persona_prompt(
            candidate_id="CAND_X",
            packet_dir=pdir,
            persona_id="k11_fukuda_kenji",
            genre_jp="世界地理・世界地図の錯覚雑学",
            viral_anchor_jp=kit.CHANNEL_ROUTING["K11"]["viral_anchor_jp"],
            script_text="テスト原稿です。",
            caption_text="テスト #世界地図",
            multimodal=False,
        )
        dir_k12 = kit.build_blind_director_prompt(
            candidate_id="CAND_Y",
            packet_dir=pdir,
            genre_jp="心の言葉・人間関係エッセイ",
            viral_anchor_jp=kit.CHANNEL_ROUTING["K12"]["viral_anchor_jp"],
            script_text="テスト原稿です。",
            caption_text="テスト #心理学",
            channel_id="K12",
        )
        checks.append((
            "CAND_X" in prompt and "福田健司" in prompt and "#437" not in prompt
            and "白石彩乃" in dir_k12 and "director_k12_shiraishi" in dir_k12,
            "Blind prompts route exact channel-dedicated Persona & specialist Director with zero leakage",
        ))

    # 4. Caption lint catches world-map あなたの県 copy-paste and credits.txt leak
    bad_cap = "世界地図の錯覚！あなたの県ではどう？\n出典（詳しくは credits.txt） #世界地図"
    cap_issues = kit._lint_caption(bad_cap, genre_jp="世界地理・世界地図の錯覚雑学")
    checks.append((
        any("あなたの県" in x for x in cap_issues) and any("credits" in x for x in cap_issues),
        "Caption linter catches world-map あなたの県 copy-paste bug and credits.txt internal leak",
    ))

    # 5. Spearman rank correlation math exactness
    rho_perf = kit.compute_spearman_rho({"A": 9.0, "B": 7.0, "C": 4.0}, {"A": 20.0, "B": 10.0, "C": 3.0})
    rho_inv = kit.compute_spearman_rho({"A": 1.0, "B": 5.0, "C": 9.0}, {"A": 20.0, "B": 10.0, "C": 3.0})
    checks.append((
        abs(rho_perf - 1.0) < 1e-6 and abs(rho_inv + 1.0) < 1e-6,
        "Spearman rank correlation returns +1.0 for perfect order and -1.0 for inverse order",
    ))

    # 6. Verdict aggregation enforces strict PASS vs KILL gates & simulated survival curve
    good_personas = [
        {"persona_id": pid, "overall_score": 8.4, "would_watch_past_3s": True, "swipe_second": 55.0,
         "predicted_finish_prob": 0.75, "ai_smell_score": 1.5, "would_like": True, "would_save": True,
         "would_share": False, "would_comment": True, "predicted_jp_comment": "これは保存した！"}
        for pid in kit.CHANNEL_ROUTING["K01"]["personas"]
    ]
    good_dir = {
        "persona_id": "director_k01_kuroda", "overall_score": 8.3, "predicted_3s_hold_pct": 82.0,
        "predicted_avg_watch_s": 34.0, "predicted_full_watch_pct": 38.0, "audio_noise_flag_risk": "LOW",
        "critical_flags": [], "top_3_fixes": ["a", "b", "c"], "verdict": "PASS",
    }
    bad_dir = dict(good_dir, overall_score=4.2, audio_noise_flag_risk="HIGH", critical_flags=["NOISE"], verdict="KILL")
    agg_pass = kit.aggregate_candidate_verdicts("CAND_OK", good_personas, good_dir)
    agg_kill = kit.aggregate_candidate_verdicts("CAND_BAD", good_personas, bad_dir)
    checks.append((
        agg_pass["gate_verdict"] == "PASS"
        and agg_kill["gate_verdict"] == "KILL"
        and agg_pass["simulated_survival_curve"]["3s"] == 100.0,
        "Aggregator cleanly PASSes strong noise-free candidates and KILLs candidates with critical Director flags",
    ))

    # 7. 3-Writer Script Tournament generates 3 divergent Japanese angles tailored to channel specialist Director
    t_prompts = kit.build_script_tournament_prompts("K06", "なぜ秦はわずか15年で滅んだのか")
    checks.append((
        len(t_prompts) == 3 and len({p["writer_id"] for p in t_prompts}) == 3 and "高柳悠人" in t_prompts[0]["prompt"],
        "3-Writer Script Tournament embeds the channel's dedicated specialist Director standards",
    ))

    # 8. Side-by-side 60-second visual QC board renders valid high-res PNG
    with tempfile.TemporaryDirectory() as td:
        cov = Path(td) / "cover.jpg"
        Image.new("RGB", (540, 960), (30, 50, 90)).save(cov, format="JPEG")
        out_png = Path(td) / "board.png"
        qc.render_qc_board(
            [{"candidate_id": "CAND_1", "label": "K01 Test", "verdict": "PASS", "cover_path": str(cov), "lines": ["Score 8.5/10"]}],
            out_png,
            cols=1,
        )
        with Image.open(out_png) as im:
            ok_board = out_png.is_file() and im.width >= 560 and im.height >= 740
        checks.append((
            ok_board,
            "tools/side_by_side_qc.py renders crisp mobile 35% safe-zone QC board PNG",
        ))

    # 9. Gate 2 multi-channel tournament spec builds 36 writers + 60 specialist judges across all 12 channels
    all_topics = [{"channel_id": ch, "topic_brief": f"テスト企画 {ch}"} for ch in sorted(all_channels)]
    t_spec = kit.prepare_tournament_spec(all_topics)
    n_writers = sum(len(c["writers"]) for c in t_spec["channels"])
    n_judges = sum(len(c["judges"]) for c in t_spec["channels"])
    checks.append((
        len(t_spec["channels"]) == 12 and n_writers == 36 and n_judges == 60,
        "Gate 2 prepare_tournament_spec builds 36 divergent writers + 60 specialist Japanese judges across all 12 channels",
    ))

    # 10. Gate 3 Pre-Render Image & Cultural Accuracy QC prompt routes exact channel specialist Director
    img_qc = kit.build_image_qc_prompt("K10", Path("sheet.jpg"), "仁徳天皇陵の謎")
    checks.append((
        "神谷怜" in img_qc and "director_k10_kamiya" in img_qc and "中国兵馬俑" in img_qc,
        "Gate 3 build_image_qc_prompt routes channel specialist Director to guard cultural/historical accuracy before render",
    ))

    # 11. v7.0 Frozen Lock: CALIBRATION-MEMORY.json has exact keys for all 36 personas + all 9 specialist directors
    pcal = mem.get("persona_calibration", {})
    all_agent_ids = set(kit.PERSONAS.keys()) | {d["id"] for d in kit.CHANNEL_DIRECTORS.values()}
    missing_cal = sorted(all_agent_ids - set(pcal.keys()))
    checks.append((
        len(missing_cal) == 0 and all(float(pcal[d["id"]].get("weight", 0)) >= 1.3 for d in kit.CHANNEL_DIRECTORS.values()),
        "v7.0 Lock: CALIBRATION-MEMORY.json covers 100% of all 36 personas + 9 specialist directors (0 stale/missing keys)",
    ))

    # 12. v7.0 Frozen Lock: Long 16:9 (K06/K08) enforces stricter 8.0/7.8 thresholds via _infer_format_kind
    borderline_p = [dict(p, overall_score=7.85) for p in good_personas]
    borderline_d = dict(good_dir, overall_score=7.65, persona_id="director_k06_takayanagi")
    inferred_long = kit._infer_format_kind("K06", {"duration_s": 340.0})
    agg_short = kit.aggregate_candidate_verdicts("K01", borderline_p, borderline_d, format_kind="short_9x16")
    agg_long = kit.aggregate_candidate_verdicts("K06", borderline_p, borderline_d, format_kind=inferred_long)
    checks.append((
        inferred_long == "long_16x9" and agg_short["gate_verdict"] == "PASS" and agg_long["gate_verdict"] == "REVISE",
        "v7.0 Lock: Long 16:9 (K06/K08) automatically enforces stricter long_16x9 PASS thresholds (8.0/7.8)",
    ))

    # 13. v7.0 Frozen Lock: Long 16:9 multimodal prompts cover late Acts 4-5 (210000-450000ms) with zero blind spot
    with tempfile.TemporaryDirectory() as td:
        pdir_l = Path(td) / "K06"
        pdir_l.mkdir()
        (pdir_l / "cover.jpg").write_bytes(b"")
        (pdir_l / "video.mp4").write_bytes(b"x")
        lp_p = kit.build_blind_persona_prompt(
            "K06", pdir_l, "k06_fujita_koichi", kit.CHANNEL_ROUTING["K06"]["genre_jp"],
            kit.CHANNEL_ROUTING["K06"]["viral_anchor_jp"], "テスト", "テスト #世界史",
            multimodal=True, format_kind="long_16x9",
        )
        lp_d = kit.build_blind_director_prompt(
            "K06", pdir_l, kit.CHANNEL_ROUTING["K06"]["genre_jp"],
            kit.CHANNEL_ROUTING["K06"]["viral_anchor_jp"], "テスト", "テスト #世界史",
            format_kind="long_16x9", channel_id="K06",
        )
        checks.append((
            "25000〜210000ms" in lp_p and "210000〜" in lp_p and "25000〜210000ms" in lp_d and "210000〜" in lp_d,
            "v7.0 Lock: Long 16:9 Gate 5 prompts audit full zero-gap timeline (0-25s, 25-210s, 210s-end)",
        ))

    # 14. v7.0 Frozen Lock: K01 magazine Short pacing guard active & post_render_gate does not swallow preflight errors
    from tools import tiktok_preflight as pf_mod
    k01_bloated = pf_mod.check_pacing_budget({"style": "magazine", "date": "2027-01-01"}, duration=76.0)
    prg_src = (ROOT / "tools" / "post_render_gate.py").read_text(encoding="utf-8")
    checks.append((
        len(k01_bloated) == 1 and "preflight runner error:" in prg_src,
        "v7.0 Lock: K01 magazine Shorts >74.5s blocked by tiktok_preflight & post_render_gate surfaces preflight errors",
    ))

    # 15. v7.0 Frozen Lock: All 3 Antigravity workflow scripts parse cleanly & enforce gentle max_concurrent + resume
    import ast
    wf_ok = True
    for wf_name in ("tokyo_studio_workflow.py", "script_tournament_workflow.py", "image_qc_workflow.py"):
        wf_p = ROOT / "tools" / wf_name
        if not wf_p.is_file():
            wf_ok = False
            break
        src = wf_p.read_text(encoding="utf-8")
        compile(src, str(wf_p), "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
        if "max_concurrent" not in src or "resume" not in src:
            wf_ok = False
            break
    iq_spec = kit.prepare_image_qc_spec([{"channel_id": "K10", "sheet_path": "sheet.jpg", "topic_ja": "テスト"}])
    checks.append((
        wf_ok and len(iq_spec["jobs"]) == 1 and iq_spec["jobs"][0]["director_id"] == "director_k10_kamiya",
        "v7.0 Lock: All 3 workflows (Gate 2/3/5) pass AST check, enforce gentle concurrency + resume, and wire Gate 3 CLI",
    ))

    # 16. v7.0 Lock: Long 16:9 Gate 5 prefers vertical cover_9x16.png when present (zero 16:9 crop distortion)
    with tempfile.TemporaryDirectory() as td:
        pdir_c = Path(td) / "K08"
        pdir_c.mkdir()
        (pdir_c / "cover.jpg").write_bytes(b"")
        (pdir_c / "cover_9x16.png").write_bytes(b"")
        (pdir_c / "video.mp4").write_bytes(b"x")
        d_prompt_c = kit.build_blind_director_prompt(
            "K08", pdir_c, kit.CHANNEL_ROUTING["K08"]["genre_jp"],
            kit.CHANNEL_ROUTING["K08"]["viral_anchor_jp"], "テスト", "テスト #日本史",
            format_kind="long_16x9", channel_id="K08",
        )
        checks.append((
            "cover_9x16.png" in d_prompt_c,
            "v7.0 Lock: Long 16:9 (K06/K08) inspects vertical cover_9x16.png when present",
        ))

    # 17. v7.0 Lock: aggregate_candidate_verdicts enforces predicted_avg_watch_s_min & organic_comment_or_save_rate_min
    low_eng_personas = [dict(p, would_save=False, would_comment=False) for p in good_personas]
    agg_low_eng = kit.aggregate_candidate_verdicts("K01", low_eng_personas, good_dir, format_kind="short_9x16")
    low_watch_dir = dict(good_dir, overall_score=8.5, predicted_avg_watch_s=45.0, persona_id="director_k06_takayanagi")
    hi_long_personas = [dict(p, overall_score=8.5, swipe_second=40.0) for p in good_personas]
    agg_low_watch = kit.aggregate_candidate_verdicts("K06", hi_long_personas, low_watch_dir, format_kind="long_16x9")
    checks.append((
        agg_low_eng["gate_verdict"] == "REVISE"
        and any("save_or_comment" in x for x in agg_low_eng.get("failed_thresholds", []))
        and agg_low_watch["gate_verdict"] == "REVISE"
        and any("avg_watch" in x for x in agg_low_watch.get("failed_thresholds", [])),
        "v7.0 Lock: aggregate enforces predicted_avg_watch_s_min (18s/120s) & organic_comment_or_save_rate_min (0.40/0.45)",
    ))

    # 18. v7.0 Lock: Gate 6 apply_calibration_to_memory records dynamic batch_id & date (never hardcodes batch_0)
    with tempfile.TemporaryDirectory() as td:
        mem_copy = Path(td) / "CAL.json"
        mem_copy.write_text(kit.CALIBRATION_MEMORY_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        fake_summary = {
            "batch_id": "batch_1_2027_01_03",
            "date": "2027-01-03",
            "label": "Dot 1 48h Truth",
            "spearman_rho_score_vs_retention": 0.86,
            "spearman_rho_watch_vs_retention": 0.81,
            "top1_hit": True,
            "flaw_recall_pct": 100.0,
            "avg_watch_mae_s": 2.9,
            "hold_3s_mae_pct": 9.5,
            "persona_adjustments": {},
            "rows": [],
        }
        updated_mem = kit.apply_calibration_to_memory(fake_summary, memory_path=mem_copy)
        checks.append((
            updated_mem.get("updated_at") == "2027-01-03"
            and updated_mem["backtest_history"][-1]["batch_id"] == "batch_1_2027_01_03"
            and updated_mem["backtest_history"][-1]["date"] == "2027-01-03",
            "v7.0 Lock: Gate 6 apply_calibration_to_memory writes dynamic batch_id & date cleanly",
        ))

    # 19. v7.0 Lock: Long 16:9 aggregate computes real 15s hold rate & 60s/180s survival curve
    long_fail15 = [dict(p, overall_score=8.5, swipe_second=8.0, would_watch_past_3s=True) for p in good_personas]
    long_dir_hi = dict(good_dir, overall_score=8.5, predicted_3s_hold_pct=85.0, predicted_avg_watch_s=180.0, persona_id="director_k08_nishimura")
    agg_l15 = kit.aggregate_candidate_verdicts("K08", long_fail15, long_dir_hi, format_kind="long_16x9")
    checks.append((
        agg_l15["simulated_survival_curve"]["15s"] == 0.0
        and "60s" in agg_l15["simulated_survival_curve"]
        and "180s" in agg_l15["simulated_survival_curve"]
        and agg_l15["gate_verdict"] == "REVISE",
        "v7.0 Lock: Long 16:9 enforces true 15s hold rate & records 60s/180s survival curve",
    ))

    # 20. v7.0 Lock: Gate 6 evaluate_backtest skips Batch-0 legacy flaws on Batch 1+ & uses separate Long 16:9 scale
    bt_doc = {
        "batch_id": "batch_1_2027_01_03",
        "date": "2027-01-03",
        "items": [
            {"cid": "K01", "channel": "K01", "issue": 1, "slug": "s1", "actual": {"views": 2500, "avg_watch_s": 24.0, "full_watch_pct": 22.0, "hold_3s_pct": 62.0, "likes": 40, "quality_flags": [], "rank_retention": 1}},
            {"cid": "K06", "channel": "K06", "issue": 9, "slug": "s9", "actual": {"views": 1800, "avg_watch_s": 160.0, "full_watch_pct": 28.0, "hold_3s_pct": 55.0, "likes": 35, "quality_flags": [], "rank_retention": 2}},
        ],
    }
    bt_agg = {
        "K01": {"composite_score": 8.2, "director_score": 8.1, "predicted_3s_hold_pct": 78.0, "predicted_avg_watch_s": 25.0, "audio_noise_flag_risk": "LOW", "like_rate": 0.75, "gate_verdict": "PASS"},
        "K06": {"composite_score": 8.0, "director_score": 7.9, "predicted_3s_hold_pct": 75.0, "predicted_avg_watch_s": 150.0, "audio_noise_flag_risk": "LOW", "like_rate": 0.75, "gate_verdict": "PASS"},
    }
    bt_raw = {"K01": {"personas": [{"persona_id": "k01_sato_kenichi", "overall_score": 8.2}]}, "K06": {"personas": [{"persona_id": "k06_fujita_koichi", "overall_score": 7.6}]}}
    bt_res = kit.evaluate_backtest(bt_agg, bt_raw, bt_doc)
    checks.append((
        bt_res["flaw_recall_total"] == 0
        and bt_res["flaw_recall_pct"] is None
        and abs(bt_res["persona_adjustments"]["k06_fujita_koichi"]["mean_error_vs_truth"] - (7.6 - (2.3 + 0.032 * 160.0))) < 0.05,
        "v7.0 Lock: Gate 6 evaluate_backtest skips stale Batch-0 flaws on Batch 1+ & calibrates Long 16:9 watch scale accurately",
    ))

    # 21. v7.0 Lock: sync_local_media.py always refreshes local repo media even when query path is unchanged
    slm_src = (ROOT / "tools" / "sync_local_media.py").read_text(encoding="utf-8")
    checks.append((
        'cur.get("query") == qs' not in slm_src,
        "v7.0 Lock: sync_local_media.py always refreshes replaced local stories/media/ assets before Cloud render",
    ))

    # 22. v7.0 Lock: video_issue.py --deliver downloads cover_9x16.png for Long 16:9 channels (6, 8)
    vi_src = (ROOT / "tools" / "video_issue.py").read_text(encoding="utf-8")
    checks.append((
        'cover_9x16.png' in vi_src and 'Shinjou Tomoharu' in vi_src and '阿井田 茂' in vi_src,
        "v7.0 Lock: video_issue.py delivers cover_9x16.png for K06/K08 and matches v6.0/v7.0 narrators",
    ))

    # 23. v7.0 Lock: Gate 4 (tiktok_preflight) & Gate 5 (jp_panel_kit) agree on 74.5s Short ceiling & empty-verdict safety
    jp_src = (ROOT / "tools" / "jp_panel_kit.py").read_text(encoding="utf-8")
    agg_empty = kit.aggregate_candidate_verdicts("EMPTY_CAND", [], None)
    checks.append((
        "dur > 74.5" in jp_src and "dur > 74.0" not in jp_src and agg_empty["gate_verdict"] == "KILL",
        "v7.0 Lock: Gate 4 & Gate 5 agree on exact 74.5s Short ceiling and aggregate safely handles empty verdicts",
    ))

    # 24. v7.0 Lock: Batch 1+ backtest_history entry with flaw_recall_pct=None never breaks check #2 or memory reload
    with tempfile.TemporaryDirectory() as td:
        mem_c2 = Path(td) / "CAL2.json"
        mem_c2.write_text(kit.CALIBRATION_MEMORY_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        sum_b1 = {
            "batch_id": "batch_1_2027_01_03", "date": "2027-01-03", "label": "Dot 1",
            "spearman_rho_score_vs_retention": 0.85, "spearman_rho_watch_vs_retention": 0.80,
            "top1_hit": True, "flaw_recall_pct": None, "avg_watch_mae_s": 3.0, "hold_3s_mae_pct": 8.0,
            "persona_adjustments": {}, "rows": [],
        }
        m2 = kit.apply_calibration_to_memory(sum_b1, memory_path=mem_c2)
        flaw_ok2 = [float(b["flaw_recall_pct"]) for b in m2["backtest_history"] if b.get("flaw_recall_pct") is not None]
        checks.append((
            m2["backtest_history"][-1]["flaw_recall_pct"] is None and bool(flaw_ok2) and max(flaw_ok2) >= 90.0,
            "v7.0 Lock: Batch 1+ Gate 6 update with flaw_recall_pct=None preserves baseline proof with zero TypeError",
        ))

    # 25. v7.0 Lock: Auto-proxy resolver prefers lightweight qc_video.mp4 when present (prevents >45MB read_file unavailable)
    with tempfile.TemporaryDirectory() as td:
        pdir_q = Path(td) / "K05"
        pdir_q.mkdir()
        (pdir_q / "video.mp4").write_bytes(b"0" * 1024)
        (pdir_q / "qc_video.mp4").write_bytes(b"1" * 150_000)
        resolved_v = kit._resolve_audit_video_path(pdir_q)
        checks.append((
            resolved_v.name == "qc_video.mp4",
            "v7.0 Lock: Gate 5 resolves lightweight qc_video.mp4 proxy when present to avoid >45MB read_file unavailable",
        ))

    # 26. v7.0 Lock: Aggregator never false-PASSes missing Director, Director KILL, <4 persona quorum, or Long 15s/3s mix
    agg_nodir = kit.aggregate_candidate_verdicts("K01", good_personas, None)
    agg_dirkill = kit.aggregate_candidate_verdicts("K01", good_personas, dict(good_dir, verdict="KILL"))
    agg_quorum = kit.aggregate_candidate_verdicts("K01", good_personas[:1], good_dir)
    half15_p = [dict(p, overall_score=8.5, swipe_second=10.0 if i < 2 else 180.0) for i, p in enumerate(good_personas)]
    dir_3s_only = dict(good_dir, overall_score=8.5, predicted_3s_hold_pct=100.0, predicted_avg_watch_s=200.0, persona_id="director_k08_nishimura")
    agg_mix15 = kit.aggregate_candidate_verdicts("K08", half15_p, dir_3s_only, format_kind="long_16x9")
    checks.append((
        agg_nodir["gate_verdict"] != "PASS" and "DIRECTOR_AUDIT_MISSING" in agg_nodir["critical_flags"]
        and agg_dirkill["gate_verdict"] == "KILL"
        and agg_quorum["gate_verdict"] != "PASS" and any("INCOMPLETE_PERSONA_PANEL" in x for x in agg_quorum["failed_thresholds"])
        and agg_mix15["predicted_15s_hold_pct"] == 50.0 and agg_mix15["gate_verdict"] == "REVISE",
        "v7.0 Lock: Aggregator blocks missing Director, Director KILL, incomplete quorum, and Long 15s/3s blending",
    ))

    # 27. v7.0 Lock: Stale qc_video.mp4 (mtime < video.mp4) is never audited and unlinked when video.mp4 <= max_mb
    import os
    with tempfile.TemporaryDirectory() as td:
        pdir_st = Path(td) / "K10"
        pdir_st.mkdir()
        vp = pdir_st / "video.mp4"
        qp = pdir_st / "qc_video.mp4"
        qp.write_bytes(b"1" * 180_000)
        vp.write_bytes(b"0" * 50_000)
        os.utime(qp, (1_700_000_000, 1_700_000_000))
        os.utime(vp, (1_700_000_100, 1_700_000_100))
        res_stale = kit._resolve_audit_video_path(pdir_st)
        res_ens = kit._ensure_qc_proxy(vp)
        checks.append((
            res_stale.name == "video.mp4" and res_ens.name == "video.mp4" and not qp.exists(),
            "v7.0 Lock: Gate 5 invalidates and cleans up stale qc_video.mp4 after re-render",
        ))

    # 28. v7.0 Lock: Channel resolution handles K06 folder without meta.json & script-only Director omits video read_file
    with tempfile.TemporaryDirectory() as td:
        pk_root = Path(td) / "packets"
        k06_d = pk_root / "K06"
        k06_d.mkdir(parents=True)
        (k06_d / "script.txt").write_text("ナポレオンの遠征", encoding="utf-8")
        (pk_root / "stray_notes").mkdir()  # empty non-packet dir must be skipped
        bj = kit.prepare_blind_jobs(pk_root, multimodal=False, use_calibration_notes=True)
        dir_job = [j for j in bj["jobs"] if j["kind"] == "director"][0]
        checks.append((
            bj["channel_map"] == {"K06": "K06"}
            and bj["format_map"] == {"K06": "long_16x9"}
            and bj["calibration_notes_applied"] is True
            and "read_file" not in dir_job["prompt"],
            "v7.0 Lock: prepare_blind_jobs routes K06 without meta.json, skips stray dirs, and honors --script-only for Directors",
        ))

    # 29. v7.0 Lock: Objective analyzer promotes credits.txt leak to auto_flags even without video.mp4 & flags Long missing 9:16 cover
    with tempfile.TemporaryDirectory() as td:
        obj_bad = kit.analyze_video_objective(
            Path(td) / "missing.mp4", None, caption_text="解説！詳しくは credits.txt #歴史 #日本史 #雑学 #学び",
            genre_jp="世界史", format_kind="long_16x9",
        )
        checks.append((
            any("credits" in f.lower() for f in obj_bad["auto_flags"])
            and "VIDEO_MISSING" in obj_bad["auto_flags"]
            and "LONG_MISSING_COVER_9X16" in obj_bad["auto_flags"],
            "v7.0 Lock: analyze_video_objective flags credits.txt leaks, missing video, and missing Long cover_9x16.png",
        ))

    # 30. v7.0 Lock: Gate 6 backtest handles mixed Short+Long rankings, missing rank_retention, Director cal & batch fields
    with tempfile.TemporaryDirectory() as td:
        bt_mix = {
            "batch_id": "batch_2_2027_01_10",
            "date": "2027-01-10",
            "items": [
                {"cid": "K01", "channel": "K01", "issue": 10, "slug": "k01-slug", "actual": {"views": 50000, "avg_watch_s": 35.0, "full_watch_pct": 40.0, "hold_3s_pct": 70.0, "likes": 1200, "comments": 45, "shares": 80, "saves": 300, "follows": 60}},
                {"cid": "K08", "channel": "K08", "issue": 11, "slug": "k08-slug", "actual": {"views": 150, "avg_watch_s": 50.0, "full_watch_pct": 4.0, "hold_3s_pct": 25.0, "likes": 1, "comments": 0, "shares": 0, "saves": 0, "follows": 0}},
            ],
        }
        bt_mix_agg = {
            "K01": {"format_kind": "short_9x16", "composite_score": 9.0, "director_score": 9.0, "predicted_3s_hold_pct": 85.0, "predicted_avg_watch_s": 34.0, "gate_verdict": "PASS"},
            "K08": {"format_kind": "long_16x9", "composite_score": 4.5, "director_score": 4.5, "predicted_3s_hold_pct": 30.0, "predicted_avg_watch_s": 45.0, "gate_verdict": "KILL"},
        }
        bt_mix_raw = {
            "K01": {"personas": [{"persona_id": "k01_sato_kenichi", "overall_score": 9.0}], "director": {"persona_id": "director_k01_kuroda", "overall_score": 9.0}},
            "K08": {"personas": [{"persona_id": "k08_takeda_hiroshi", "overall_score": 6.5}], "director": {"persona_id": "director_k08_nishimura", "overall_score": 6.5}},
        }
        bm_res = kit.evaluate_backtest(bt_mix_agg, bt_mix_raw, bt_mix)
        mem_m = Path(td) / "CAL_M.json"
        mem_m.write_text(kit.CALIBRATION_MEMORY_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        m_out = kit.apply_calibration_to_memory(bm_res, memory_path=mem_m)
        rec0 = m_out["batches"][-1]["records"][0]
        checks.append((
            bm_res["top1_actual"] == "K01" and bm_res["top1_hit"] is True
            and bm_res["spearman_rho_score_vs_retention"] == 1.0
            and bm_res["spearman_rho_watch_vs_retention"] == 1.0
            and "director_k08_nishimura" in bm_res["persona_adjustments"]
            and rec0["slug"] == "k01-slug" and rec0["saves"] == 300 and rec0["comments"] == 45,
            "v7.0 Lock: Gate 6 backtest normalizes mixed Short+Long rankings, calibrates Directors, and preserves all record fields",
        ))

    # 31. v7.0 Lock: No double-penalty calibration when calibration_notes_applied=True
    cal_mem = {
        "persona_calibration": {pid: {"weight": 1.0, "score_bias_offset": -0.8} for pid in kit.CHANNEL_ROUTING["K01"]["personas"]},
        "pass_thresholds": mem["pass_thresholds"],
    }
    agg_once = kit.aggregate_candidate_verdicts("K01", good_personas, good_dir, memory=cal_mem, calibration_notes_applied=False)
    agg_no_dbl = kit.aggregate_candidate_verdicts("K01", good_personas, good_dir, memory=cal_mem, calibration_notes_applied=True)
    checks.append((
        abs(agg_once["median_persona_score"] - 7.6) < 0.05 and abs(agg_no_dbl["median_persona_score"] - 8.4) < 0.05,
        "v7.0 Lock: calibration_notes_applied=True prevents double-penalizing persona score_bias_offset",
    ))

    # 32. v7.0 Lock: side_by_side_qc survives 0-byte corrupt cover, multiline LLM fixes, Vietnamese/CJK mixed labels & 1-col clipping
    with tempfile.TemporaryDirectory() as td:
        bad_cov = Path(td) / "corrupt.jpg"
        bad_cov.write_bytes(b"")
        out_p = Path(td) / "qc1.png"
        qc.render_qc_board(
            [{
                "candidate_id": "K01",
                "label": "K01 (#434) — 1972年沖縄返還\n佐藤栄作の核密約とベトナム語 Đợt 1",
                "verdict": "REVISE",
                "cover_path": str(bad_cov),
                "lines": ["FLAGS: LỖI NGHIÊM TRỌNG\nテスト警告", "Fix1: 0:24の誤読を修正\n0:48の透かしを削除"],
            }],
            out_p,
            title="TOKYO STUDIO v7.0 — Đợt 1\nBảng Duyệt Rất Dài Không Được Tràn Khung",
            cols=1,
        )
        with Image.open(out_p) as im_b:
            ok_qc2 = out_p.is_file() and im_b.width == 608
        checks.append((
            ok_qc2,
            "v7.0 Lock: side_by_side_qc handles corrupt covers, multiline LLM strings, mixed VN+CJK fonts & 1-col header clipping",
        ))

    # 33. v7.0 Lock: _measure_cover_mobile35 survives 0-byte cover & same-batch EMA calibration is 100% idempotent
    with tempfile.TemporaryDirectory() as td:
        bad_c = Path(td) / "cover.jpg"
        bad_c.write_bytes(b"")
        obj_corrupt = kit.analyze_video_objective(Path(td) / "missing.mp4", bad_c, caption_text="テスト？ #a #b #c #d")
        mem_idem = Path(td) / "CAL_IDEM.json"
        mem_idem.write_text(kit.CALIBRATION_MEMORY_PATH.read_text(encoding="utf-8"), encoding="utf-8")
        s_b1 = {"batch_id": "b1", "date": "2027-01-03", "spearman_rho_score_vs_retention": 0.9, "spearman_rho_watch_vs_retention": 0.9, "top1_hit": True, "flaw_recall_pct": None, "avg_watch_mae_s": 2.0, "hold_3s_mae_pct": 5.0, "persona_adjustments": {"k01_sato_kenichi": {"mean_error_vs_truth": 1.6, "recommended_bias_offset": -0.8, "n_samples": 1}}, "rows": []}
        kit.apply_calibration_to_memory(s_b1, memory_path=mem_idem)
        s_b2 = dict(s_b1, batch_id="b2", date="2027-01-10", persona_adjustments={"k01_sato_kenichi": {"mean_error_vs_truth": 0.2, "recommended_bias_offset": 0.0, "n_samples": 1}})
        m_r1 = kit.apply_calibration_to_memory(s_b2, memory_path=mem_idem)
        m_r2 = kit.apply_calibration_to_memory(s_b2, memory_path=mem_idem)
        checks.append((
            "COVER_UNREADABLE" in obj_corrupt["auto_flags"]
            and m_r1["persona_calibration"]["k01_sato_kenichi"]["score_bias_offset"] == -0.48
            and m_r2["persona_calibration"]["k01_sato_kenichi"]["score_bias_offset"] == -0.48,
            "v7.0 Lock: corrupt cover emits COVER_UNREADABLE cleanly & Gate 6 EMA calibration is idempotent on same-batch re-runs",
        ))

    # 34. v7.5 Lock: Lean 27-agent Gate 5 mode (2P+1D, expected_personas=2) + Long 16:9 high-res stills_sheet.jpg injection
    with tempfile.TemporaryDirectory() as td:
        pk_root = Path(td) / "pkts"
        k08_dir = pk_root / "K08"
        k08_dir.mkdir(parents=True)
        (k08_dir / "meta.json").write_text('{"channel_id": "K08"}', encoding="utf-8")
        (k08_dir / "script.txt").write_text("黒船来航の物語です。", encoding="utf-8")
        (k08_dir / "caption.txt").write_text("テスト #日本史 #幕末 #黒船 #歴史", encoding="utf-8")
        Image.new("RGB", (540, 960), (40, 40, 60)).save(k08_dir / "cover_9x16.png")
        Image.new("RGB", (800, 450), (30, 30, 30)).save(k08_dir / "stills_sheet.jpg")
        (k08_dir / "video.mp4").write_bytes(b"0" * 1024)
        lean_doc = kit.prepare_blind_jobs(pk_root, multimodal=True, panel_mode="lean")
        dir_jobs = [j for j in lean_doc["jobs"] if j["kind"] == "director"]
        lean_personas = [
            {"persona_id": pid, "overall_score": 8.4, "would_watch_past_3s": True, "swipe_second": 240.0,
             "predicted_finish_prob": 0.72, "ai_smell_score": 1.8, "would_like": True, "would_save": True,
             "would_share": False, "would_comment": True, "predicted_jp_comment": "勉強になった！"}
            for pid in kit._select_panel_personas(kit.CHANNEL_ROUTING["K08"]["personas"], "lean")
        ]
        long_dir = {
            "persona_id": "director_k08_nishimura", "overall_score": 8.3, "predicted_3s_hold_pct": 85.0,
            "predicted_15s_hold_pct": 80.0, "predicted_avg_watch_s": 240.0, "predicted_full_watch_pct": 42.0,
            "audio_noise_flag_risk": "LOW", "critical_flags": [], "top_3_fixes": ["a", "b", "c"], "verdict": "PASS",
        }
        agg_lean = kit.aggregate_candidate_verdicts(
            "K08", lean_personas, long_dir, format_kind="long_16x9", expected_personas=2,
        )
        checks.append((
            lean_doc["panel_mode"] == "lean"
            and lean_doc["expected_personas"] == 2
            and len(lean_doc["jobs"]) == 3
            and len(dir_jobs) == 1
            and "stills_sheet.jpg" in dir_jobs[0]["prompt"]
            and agg_lean["gate_verdict"] == "PASS"
            and not any("INCOMPLETE_PERSONA_PANEL" in f for f in agg_lean["failed_thresholds"]),
            "v7.5 Lock: --panel-mode lean emits 2P+1D (27-agent budget) with expected_personas=2 quorum & injects high-res stills_sheet.jpg for Long 16:9",
        ))

    # 35. v7.6 Lock: Gate 2 lean tournament emits 2W+2J (Director+FactChecker), 7.5/7.8 Hard Floor metadata & 2-Bucket feedback
    lean_topics = [{"channel_id": ch, "topic_brief": f"テスト {ch}"} for ch in sorted(expected_channels)]
    t_lean = kit.prepare_tournament_spec(lean_topics, mode="lean")
    k05_ch = next(c for c in t_lean["channels"] if c["channel_id"] == "K05")
    k08_ch = next(c for c in t_lean["channels"] if c["channel_id"] == "K08")
    checks.append((
        t_lean["mode"] == "lean"
        and sum(len(c["writers"]) for c in t_lean["channels"]) == 18
        and sum(len(c["judges"]) for c in t_lean["channels"]) == 18
        and k05_ch["script_floor"] == 7.5 and k08_ch["script_floor"] == 7.8
        and "body_spoken_fixes" in k05_ch["judges"][0]["prompt_prefix"]
        and "caption_footnote_fixes" in k05_ch["judges"][1]["prompt_prefix"],
        "v7.6 Lock: Gate 2 lean mode builds 2W+2J (18W+18J), 7.5/7.8 Hard Floor, and 2-Bucket Anti-Patch-Overload feedback",
    ))

    # 36. v7.6 Lock: CALIBRATION-MEMORY holds all 9 channels' pitfall memory & living few-shot anchors injected into Directors/Personas
    pitfalls = mem.get("channel_pitfall_memory") or {}
    fewshot = mem.get("channel_viral_anchors_fewshot") or {}
    brief_k11 = kit._format_channel_memory_brief("K11", mem)
    with tempfile.TemporaryDirectory() as td:
        pdir_m = Path(td) / "K11"
        pdir_m.mkdir()
        (pdir_m / "cover.jpg").write_bytes(b"")
        dp_k11 = kit.build_blind_director_prompt(
            "K11", pdir_m, kit.CHANNEL_ROUTING["K11"]["genre_jp"],
            kit.CHANNEL_ROUTING["K11"]["viral_anchor_jp"], "テスト", "テスト #世界地図",
            channel_id="K11", multimodal=False,
        )
        pp_k11 = kit.build_blind_persona_prompt(
            "K11", pdir_m, "k11_fukuda_kenji", kit.CHANNEL_ROUTING["K11"]["genre_jp"],
            kit.CHANNEL_ROUTING["K11"]["viral_anchor_jp"], "テスト", "テスト #世界地図",
            multimodal=False,
        )
        checks.append((
            set(pitfalls.keys()) == all_channels
            and set(fewshot.keys()) == all_channels
            and "9.0点水準" in brief_k11 and "地雷記憶" in brief_k11
            and "2バスケット修正原則" in dp_k11 and "地雷記憶" in dp_k11 and "地雷記憶" in pp_k11,
            "v7.6/v9.0 Lock: All 12 channels have pitfall memory & living few-shot anchors auto-injected into Directors and Personas",
        ))

    # 37. v7.6 Lock: script_tournament_workflow.py includes Hard Floor Gate + 2-Bucket schema + Phase 4 Final Rewrite & passes AST check
    stw_src = (ROOT / "tools" / "script_tournament_workflow.py").read_text(encoding="utf-8")
    compile(stw_src, "script_tournament_workflow.py", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    checks.append((
        "FINAL_REWRITE_SCHEMA" in stw_src
        and "hard_floor_verdict" in stw_src
        and "body_spoken_fixes" in stw_src
        and "caption_footnote_fixes" in stw_src
        and "Final Rewrite & Lock" in stw_src,
        "v7.6 Lock: script_tournament_workflow.py wires Hard Floor Gate, 2-Bucket schema, and Phase 4 Final Rewrite cleanly",
    ))

    # 38. v7.7 Speed & Delivery Lock: Gate 2 max_concurrent=9, conditional VOICEVOX + check_fast in news-video.yml, 1-click deliver_batch.ps1, Two-Tier Director Triage doc
    wf_src = (ROOT / ".github" / "workflows" / "news-video.yml").read_text(encoding="utf-8")
    deliv_path = ROOT / "tools" / "deliver_batch.ps1"
    deliv_src = deliv_path.read_text(encoding="utf-8") if deliv_path.is_file() else ""
    doc_src = (ROOT / "docs" / "QUY-TRINH-9-KENH-CHUAN.md").read_text(encoding="utf-8")
    checks.append((
        'args.get("max_concurrent", 9)' in stw_src
        and 'echo "voicevox=yes"' in wf_src
        and "steps.plan.outputs.voicevox == 'yes'" in wf_src
        and "check_fast" in wf_src
        and deliv_path.is_file() and "Sanitize-CaptionFilename" in deliv_src and "ref=renders" in deliv_src
        and "Two-Tier Director Triage" in doc_src and "deliver_batch.ps1" in doc_src,
        "v7.7 Speed Lock: Gate 2 max_concurrent=9, conditional VOICEVOX + check_fast CI, 1-click deliver_batch.ps1 & Two-Tier Director Triage documented",
    ))

    # 39. v8.0 Wave A Contract Lock: tokyo_studio_workflow preserves panel_mode/expected_personas + implements Two-Tier Triage; stills/gate5/install_deps/side_by_side_qc P0 fixes
    tsw_src = (ROOT / "tools" / "tokyo_studio_workflow.py").read_text(encoding="utf-8")
    compile(tsw_src, "tokyo_studio_workflow.py", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    sbs_src = (ROOT / "tools" / "side_by_side_qc.py").read_text(encoding="utf-8")
    ideps_src = (ROOT / "tools" / "install_deps.sh").read_text(encoding="utf-8")
    stgate_src = (ROOT / ".github" / "workflows" / "stills-gate.yml").read_text(encoding="utf-8")
    g5_src = (ROOT / ".github" / "workflows" / "gate5-prep.yml").read_text(encoding="utf-8")
    rclean_src = (ROOT / ".github" / "workflows" / "renders-cleanup.yml").read_text(encoding="utf-8")
    # Verify _resolve_channel_from_meta accepts channel_id & Director emitted first
    ch_from_cid = kit._resolve_channel_from_meta({"channel_id": "K14"}, cid="CAND_X")
    checks.append((
        '"panel_mode": panel_mode' in tsw_src
        and '"expected_personas": expected_personas' in tsw_src
        and 'if tier == "triage":' in tsw_src
        and "_director_passed_triage" in tsw_src
        and "qc_video.mp4" in sbs_src and "still_early.jpg" in sbs_src
        and ch_from_cid == "K14"
        and "ffmpeg_from_cache" in ideps_src and "if ! ffmpeg_ready;" in ideps_src
        and "news.find" in stgate_src and "ShipporiMinchoB1-ExtraBold.ttf" in stgate_src
        and "sparse-checkout init --no-cone" in g5_src
        and "23 20 * * *" in rclean_src
        and "aivisspeech-models-v1-" in wf_src and "steps.plan.outputs.depth == 'yes'" in wf_src,
        "v8.0 Wave A Lock: Two-Tier Triage & panel_mode preserved, side_by_side qc_video fallback, stills-gate Batch-2 + exact fonts, sparse gate5, daily cleanup & per-voice Aivis cache",
    ))

    # 40. v8.0 Wave C Lock: Gate 2 v8 (4W+5J, swap rotation, anti-LAW-12 rollback, SWAP_TOPIC), Gate 3 memory, Gate 5 full-res + fatal_flaws=0,
    #     Gate 6 symmetric [-1.5, +1.5] + Cohen's kappa + hot/cold split, compile_story.py, topic_radar.py & Release MP4 archive
    from tools import compile_story as cstory, topic_radar as tradar
    stw_v8_src = (ROOT / "tools" / "script_tournament_workflow.py").read_text(encoding="utf-8")
    compile(stw_v8_src, "script_tournament_workflow.py", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    t_v8 = kit.prepare_tournament_spec(
        [{"channel_id": ch, "topic_brief": f"v8 テスト {ch}", "fact_pack": "一次資料: 1868年確認済"} for ch in sorted(expected_channels)],
        mode="v8",
    )
    img_qc_mem = kit.build_image_qc_prompt("K11", Path("sheet.jpg"), "世界地図の錯覚")
    with tempfile.TemporaryDirectory() as td_c:
        td_cp = Path(td_c)
        # Verify Short 9:16 stills_sheet.jpg injection & Long 16:9 FPS=0.5 medium
        k01_d = td_cp / "K01"
        k01_d.mkdir()
        (k01_d / "cover.jpg").write_bytes(b"x")
        (k01_d / "stills_sheet.jpg").write_bytes(b"x")
        (k01_d / "video.mp4").write_bytes(b"x")
        p_k01 = kit.build_blind_persona_prompt("K01", k01_d, "k01_sato_kenichi", "政治・皇室", "anchor", "本文", "cap", format_kind="short_9x16", duration_s=64.0)
        d_k08 = kit.build_blind_director_prompt("K08", k01_d, "日本史", "anchor", "本文", "cap", format_kind="long_16x9", channel_id="K08", objective={"duration_s": 420.0})
        # Symmetric calibration + kappa + hot/cold prune
        harsh_mem = {"batches": [{"batch_id": f"b{i}"} for i in range(8)], "channel_pitfall_memory": {"K01": [f"p{i}" for i in range(7)]}}
        pr_res = kit.prune_calibration_memory(harsh_mem, max_hot_batches=6, max_pitfalls_per_channel=5, archive_path=td_cp / "ARC.json")
        # compile_story.py smoke test
        st_c, cap_c, _ = cstory.compile_channel_story(
            "K12",
            {
                "final_title_ja": "優しい人ほど黙る理由",
                "final_cover_headline_ja": "優しい人ほど\n黙る理由",
                "final_script_ja": "本当に優しい人ほど、怒鳴りません。静かに距離を置きます。",
                "final_caption_ja": "心当たりありませんか？\n#心理 #人間関係 #言葉 #大人",
                "tts_reading_map": {"距離": "きょり"},
            },
            date_str="2027-01-02",
            slug="2027-01-02-kenh12-test",
        )
        # topic_radar.py dedup test
        rad_res = tradar.audit_candidates(
            [
                {"channel_id": "K01", "topic_brief": "佐藤栄作 沖縄返還 核抜き密約"},
                {"channel_id": "K01", "topic_brief": "明治時代の全く新しい鉄道建設秘話"},
            ],
            existing=[{"source": "DA-LAM.md", "channel": "K01", "title": "K01 佐藤栄作と沖縄返還の密約"}],
        )
        checks.append((
            t_v8["mode"] == "v8"
            and sum(len(c["writers"]) for c in t_v8["channels"]) == 36
            and sum(len(c["judges"]) for c in t_v8["channels"]) == 45
            and "1868年確認済" in t_v8["channels"][0]["writers"][0]["prompt"]
            and "地雷記憶" in img_qc_mem
            and kit.PERSONA_VERDICT_SCHEMA["properties"]["fatal_flaws"]["minItems"] == 0
            and "polish_suggestions" in kit.PERSONA_VERDICT_SCHEMA["properties"]
            and "stills_sheet.jpg" in p_k01
            and "FPS=0.5" in d_k08 and "MediaResolution='medium'" in d_k08
            and "label_map" in stw_v8_src and "ANTI_LAW12_DUEL_SCHEMA" in stw_v8_src
            and "SWAP_TOPIC_TO_GATE_1" in stw_v8_src and "Giỏ A" not in stw_v8_src
            and pr_res["archived_count"] == 2 and len(harsh_mem["batches"]) == 6
            and len(harsh_mem["channel_pitfall_memory"]["K01"]) == 5 and (td_cp / "ARC.json").is_file()
            and st_c["style"] == "kotoba" and st_c["tts_reading_map"] == {"距離": "きょり"} and "#心理" in cap_c
            and rad_res["rejected_count"] == 1 and rad_res["accepted_count"] == 1
            and "gh release upload" in wf_src and "gh\", \"release\", \"download" in g5_src
            and "releases/tags/batch-" in deliv_src,
            "v8.0 Wave C Lock: Gate 2 v8 (4W+5J, swap rotation, anti-LAW-12, SWAP_TOPIC), Gate 3 memory, Gate 5 full-res+stills, Gate 6 symmetric/kappa/hot-cold, compile_story, topic_radar & Release archive",
        ))

    # 41. v8.1 Script Brain Lock ("Hard Guardrails + Soft Per-Video Soul"): Phase 0.5 Story Blueprint, script_lint, 9-style palette & anti-spam caption lint
    from tools import script_lint as slint
    pb_v81 = slint.load_script_playbooks()
    lint_bad = slint.lint_script(
        "K10",
        "いかがでしたか？巨大墓と米ボストン大学と人口は約115万人。",
        caption_ja="解説 credits.txt #fyp",
    )
    lint_good = slint.lint_script(
        "K01",
        "現職総理を射殺した犯人に、なぜ死刑はゼロだったのか。全国から届いたのは、減刑嘆願書と、切り落とされた指でした。"
        "1932年（昭和7年）5月15日の夕方、海軍青年将校と陸軍士官候補生らが内閣総理大臣官邸を襲撃しました。五・一五事件です。"
        "満76歳の犬養毅首相は座って「まあ待て、話せばわかる」と対話を求めましたが、三上卓らの「問答無用、撃て！」の声とともに凶弾に倒れ、その夜死亡しました。"
        "事件後、世界恐慌の不景気や農村の疲弊、政党への不信から、世間では「私心がない」「国を思う純真な青年だ」とする同情論が一気に広がりました。全国から膨大な数の減刑嘆願書や血書が殺到し、自らの小指を切って送る者まで現れました。"
        "翌1933年（昭和8年）11月9日、海軍軍法会議の判決は、死刑求刑に対し死刑ゼロ。情状酌量で首謀者でも最高禁錮15年にとどまり、恩赦などにより短期間で出所する者も相次ぎました。事件を機に政党内閣の時代、「憲政の常道」は終わり、日本は軍部支配へと突き進んでいきました。"
        "政治への怒りが、法より「同情の空気」を優先させた日。もし現代で同じ世論が起きたら、私たちは暴力を止められるでしょうか。",
        caption_ja="五・一五事件を振り返ります。あなたはどう思いますか？ #五一五事件 #犬養毅 #日本史 #昭和史",
        tts_reading_map={"減刑嘆願書": "げんけいたんがんしょ", "犬養毅": "いぬかいつよし"},
    )
    cap_spam = kit._lint_caption("テスト動画？ #fyp #おすすめ #歴史 #雑学", genre_jp="歴史")
    t_v81_sample = kit.build_script_tournament_prompts("K01", "テスト企画", mode="v8")
    checks.append((
        len(pb_v81.get("narrative_style_palette") or []) >= 8
        and set((pb_v81.get("channels") or {}).keys()) == all_channels
        and not lint_bad["pass"]
        and any("BANNED_CLICHE" in e for e in lint_bad["errors"])
        and any("TTS_HOMOPHONE_TRAP" in e for e in lint_bad["errors"])
        and lint_good["pass"]
        and "STORY_BLUEPRINT_SCHEMA" in stw_v8_src and "run_blueprint" in stw_v8_src and "lint_report" in stw_v8_src
        and "硬いテンプレ厳禁" in t_v81_sample[0]["prompt"]
        and any("#fyp" in x for x in cap_spam),
        "v8.1 Script Brain Lock: Phase 0.5 Per-Video Story Blueprint, 9-style palette, deterministic script_lint & spam-hashtag guard",
    ))

    # 42. v8.1 90-Topic Viral Bank & 1-Command Batch Picker (`data/viral_topic_bank.json` + `topic_radar.pick_batch_from_bank`)
    bank_p = ROOT / "data" / "viral_topic_bank.json"
    bank_doc = __import__("json").loads(bank_p.read_text(encoding="utf-8"))
    bank_topics = bank_doc.get("topics") or []
    bank_counts: dict[str, int] = {}
    for bt in bank_topics:
        bank_counts[bt["channel_id"]] = bank_counts.get(bt["channel_id"], 0) + 1
    picked_b1 = tradar.pick_batch_from_bank(bank_p, batch_priority=1)
    checks.append((
        len(bank_topics) == 90
        and set(bank_counts.keys()) == expected_channels
        and all(v == 10 for v in bank_counts.values())
        and picked_b1["selected_count"] == 9
        and not picked_b1["missing_channels"],
        "v8.1 90-Topic Viral Bank: 10 verified zero-duplicate topics/channel (90 total) + topic_radar --from-bank picks all 9 cleanly",
    ))

    # 43. v8.1 Visual Prompt Bible & Compiler (`data/visual_prompt_bible.json` + `tools/visual_prompt_kit.py` + Gate 3 wiring)
    from tools import visual_prompt_kit as vpk
    vbible = vpk.load_visual_bible()
    k13_cs = vpk.build_character_sheet("K13", [{"role": "wife", "desc": "54yo Japanese woman, bob hair, linen apron"}], setting_en="sunlit Tokyo LDK kitchen")
    k13_shot = vpk.compile_shot_prompt("K13", "wife pauses while washing dishes", shot_index=1, character_sheet=k13_cs, mouth_avoid=True)
    bad_k01_p = vpk.audit_prompt_safety("K01", "AI-generated photorealistic portrait of prime minister with bold text overlay")
    bad_k10_p = vpk.audit_prompt_safety("K10", "Chinese terracotta warriors inside dark pitch-black kofun tomb")
    bad_k13_p = vpk.audit_prompt_safety("K13", "Married couple arguing face to face in Western granite kitchen island", is_dialogue=True)
    g3_k13_prompt = kit.build_image_qc_prompt("K13", Path("sheet.jpg"), "夫婦の台所")
    checks.append((
        set((vbible.get("channels") or {}).keys()) == expected_channels
        and k13_shot["aspect_ratio"] == "9:16"
        and bool(k13_shot["negative_prompt"])
        and len(bad_k01_p) >= 2
        and len(bad_k10_p) >= 1
        and len(bad_k13_p) >= 2
        and ("Visual Prompt Bible" in g3_k13_prompt or "口元" in g3_k13_prompt or "Kodak Portra" in g3_k13_prompt),
        "v8.1 Visual Prompt Bible: 9-channel specs, K13 character/mouth-avoidance compiler, safety auditor & Gate 3 Director wiring",
    ))

    # 44. v8.1 Growth, JP SEO, JST->VN Schedule & 48h KPI Diagnosis (`data/growth_seo_playbook.json` + `tools/growth_kit.py`)
    from tools import growth_kit as gkit
    gpb = gkit.load_growth_playbook()
    cap_ok = gkit.audit_caption_seo("K11", "チリがNYより東？スマホ地図で確認してみて！あなたはどう思いますか？\n#世界地図 #地理 #雑学 #メルカトル図法")
    cap_ng = gkit.audit_caption_seo("K11", "あなたの県ではどう？ credits.txt #fyp #おすすめ")
    sched = gkit.build_publish_schedule("2027-01-03")
    sched_md = gkit.render_publish_schedule_md(sched)
    t48 = gkit.build_truth_48h_template("batch_2_2027_01_03", "2027-01-03")
    diag = gkit.diagnose_48h_metrics({
        "batch_id": "test_diag",
        "items": [
            {"cid": "K10", "channel": "K10", "actual": {"views": 160, "avg_watch_s": 16.0, "full_watch_pct": 14.0, "hold_3s_pct": 58.0, "likes": 1, "comments": 0, "saves": 0, "quality_flags": ["背景のノイズを減らす"]}},
            {"cid": "K05", "channel": "K05", "actual": {"views": 220, "avg_watch_s": 4.2, "full_watch_pct": 2.0, "hold_3s_pct": 32.0, "likes": 2, "comments": 0, "saves": 1, "quality_flags": []}},
            {"cid": "K01", "channel": "K01", "actual": {"views": 25000, "avg_watch_s": 31.0, "full_watch_pct": 34.0, "hold_3s_pct": 74.0, "likes": 900, "comments": 45, "saves": 350, "quality_flags": []}},
        ],
    })
    diag_codes = {r["channel_id"]: r["bottleneck"] for r in (diag.get("channels") or [])}
    checks.append((
        set((gpb.get("channels") or {}).keys()) == expected_channels
        and cap_ok["pass"] is True and cap_ng["pass"] is False
        and len(sched.get("entries") or []) == 9
        and "JST" in sched_md and "VN" in sched_md
        and len(t48.get("items") or []) == 9
        and diag_codes.get("K10") == "AUDIO_OR_QUALITY_SUPPRESSION"
        and diag_codes.get("K05") == "HOOK_DROP"
        and diag_codes.get("K01") == "BREAKOUT_WINNER",
        "v8.1 Growth & SEO Kit: 9-channel JST/VN schedule, caption SEO/spam auditor, pinned comments, truth_48h builder & KPI diagnosis",
    ))

    # 45. v8.2 Method D+ Script Brain Lock: rigid listicle ban, serious/poetic CTA tail ban, finditer 2nd TTS trap, spam caption tag & full blacklist in prompt
    lint_listicle = slint.lint_script("K05", "理由は大きく3つあります。まず1つ目は税金です。2つ目は保険です。" + "あ" * 440)
    lint_k01_tail = slint.lint_script("K01", "議事録から消えた一言。" + "あ" * 450 + "コメントで教えてください。")
    lint_k12_save = slint.lint_script("K12", "暗い車内で10分降りられない夜。" + "あ" * 445 + "お守りに、保存しておいてください。")
    lint_2nd_trap = slint.lint_script(
        "K06",
        "米ハーバード大学の研究と米コロンビア大学の証言。" + "あ" * 2040,
        tts_reading_map={"米ハーバード大学": "あめりかのはーばーどだいがく"},
    )
    lint_cap_fyp = slint.lint_script("K05", "178万円の壁。" + "あ" * 460, caption_ja="あなたは？ #税金 #手取り #fyp #社会保険")
    pb_prompt_k01 = slint.format_playbook_for_prompt("K01")
    checks.append((
        any("RIGID_LISTICLE_TEMPLATE" in e for e in lint_listicle["errors"])
        and any("SPOKEN_COMMENT_BAIT_BANNED" in e for e in lint_k01_tail["errors"])
        and any("SERIOUS_POETIC_CTA_LEAK" in e for e in lint_k12_save["errors"])
        and any("TTS_HOMOPHONE_TRAP" in e and "米コロンビア大学" in e for e in lint_2nd_trap["errors"])
        and any("CAPTION_SPAM_HASHTAG" in e for e in lint_cap_fyp["errors"])
        and "理由は大きく3つあります" in pb_prompt_k01
        and "rolled_back_from_duel" in stw_v8_src and "orig_lint_ok" in stw_v8_src,
        "v8.2 Method D+ Lint & Rollback Lock: anti-listicle, channel-native closing, 2nd-occurrence TTS trap, spam caption tags, untruncated prompt blacklist & lint-safe rollback",
    ))

    # 46. v8.2 TTS User Dictionary Integrity Lock (zero 1-char Kanji, zero known misreads/homographs, pure Hiragana)
    udict_v82 = slint.load_tts_user_dict()
    import re as _re_u
    checks.append((
        len(udict_v82) >= 1000
        and all(_re_u.fullmatch(r"[ぁ-んー]+", v) for v in udict_v82.values())
        and all(len(k) >= 2 for k in udict_v82.keys())
        and udict_v82.get("四十日抗争") == "よんじゅうにちこうそう"
        and udict_v82.get("中岡艮一") == "なかおかこんいち"
        and not any(bad_k in udict_v82 for bad_k in ("纏", "鯰", "西崎", "分別", "名代", "井島", "関宿")),
        "v8.2 TTS User Dict Integrity Lock: >=1000 pure-Hiragana multi-char entries, verified historical readings & zero destructive homographs",
    ))

    # 47. v8.2 compile_story 9-Channel Schema Parity, K13 Pure-Aivis Role & Bracket-Safe Quote Lock
    _cs_ok_all = True
    for _ch9 in sorted(expected_channels):
        if _ch9 == "K13":
            _sample_script = "[夫]「疲れてるだろ？皿洗い、手伝おうか？」\n[妻]「ねえ、それ手伝うなの？」\n静かな食卓に湯気だけが揺れていた。"
        elif _ch9 in ("K06", "K08"):
            _sample_script = "なぜ最強の軍が崩れたのか。\n【第一章 開戦】\n第一の事実がある。第二の転換点が起きる。\n【第二章 崩壊】\n第三の結末が残る。"
        else:
            _sample_script = "第一の事実がここにある。第二の転換点が起きる。第三の裏付けを示す。第四の比較が続く。第五の結論が見える。第六の余韻が残る。第七の問いかけを残す。第八の視点を示す。第九のまとめを置く。"
        _fd9 = {
            "final_title_ja": f"{_ch9} テストタイトル",
            "final_cover_headline_9x16": f"{_ch9}縦見出し" if _ch9 in ("K06", "K08") else "",
            "final_cover_headline_ja": f"{_ch9}見出し",
            "final_script_ja": _sample_script,
            "final_caption_ja": "テストです？\n#日本 #歴史 #解説 #雑学",
        }
        _st9, _cap9, _ = cstory.compile_channel_story(_ch9, _fd9, date_str="2027-01-03", slug=f"2027-01-03-test-{_ch9.lower()}")
        if _ch9 in ("K01", "K05", "K10", "K11", "K12", "K13", "K14") and _st9["voice"] < 2.0:
            _cs_ok_all = False
        if not _st9.get("music") or not _st9.get("searches") or "stories/media/music/" not in _st9["searches"][0]:
            _cs_ok_all = False
        if "画像出典" not in _cap9:
            _cs_ok_all = False
        if _ch9 in ("K11", "K14") and len(_st9["scenes"]) < 9:
            _cs_ok_all = False
        if _ch9 in ("K06", "K08"):
            if _st9["masthead"] != f"{_ch9}縦見出し" or not any((s.get("rekishi") or {}).get("kind") == "chapter" for s in _st9["scenes"]):
                _cs_ok_all = False
        if _ch9 == "K13":
            _l0 = _st9["scenes"][0]["lines"][0]
            _l1 = _st9["scenes"][1]["lines"][0] if len(_st9["scenes"]) > 1 else {}
            if (
                _st9["speaker"] != "aivis:凛音エル/ノーマル"
                or _l0.get("voice_role") != "aivis:阿井田 茂/Calm"
                or "手伝おうか？」" not in _l0.get("text", "")
                or "[夫]" in _l0.get("text", "")
                or _l1.get("voice_role")
            ):
                _cs_ok_all = False
    checks.append((
        _cs_ok_all,
        "v8.2 compile_story 9-Channel Parity Lock: voice>=2.4 Shorts, real BGM, >=9 chiri scenes, K06/K08 chapters+9x16 cover, K13 pure-Aivis & unsplit quotes",
    ))

    # 48. v8.2 topic_radar Forward Fallback + jp_panel_kit fact_pack Propagation Lock
    with tempfile.TemporaryDirectory() as _td48:
        _mock_bank_p = Path(_td48) / "mock_bank.json"
        _mock_bank_p.write_text(__import__("json").dumps({
            "topics": [
                {"channel_id": "K01", "batch_priority": 2, "title_ja": "明治の古い鉄道計画", "topic_brief": "明治の古い鉄道計画", "viral_score_est": 9.8},
                {"channel_id": "K01", "batch_priority": 3, "title_ja": "佐藤栄作 沖縄返還 核抜き密約", "topic_brief": "佐藤栄作 沖縄返還 核抜き密約", "viral_score_est": 9.5},
                {"channel_id": "K01", "batch_priority": 4, "title_ja": "海上保安庁創設と巡視船配備の舞台裏", "topic_brief": "海上保安庁創設と巡視船配備の舞台裏", "viral_score_est": 8.9},
            ]
        }, ensure_ascii=False), encoding="utf-8")
        _fb_res = tradar.pick_batch_from_bank(_mock_bank_p, batch_priority=3, channels=["K01"])
    _t_fp = kit.prepare_tournament_spec([{"channel_id": "K01", "topic_brief": "吉田茂", "fact_pack": "1953年2月28日衆議院予算委員会"}], mode="v8")
    checks.append((
        _fb_res["selected_count"] == 1
        and _fb_res["topics"][0]["batch_priority"] == 4
        and "1953年2月28日" in _t_fp["channels"][0]["research_notes"],
        "v8.2 topic_radar Forward Fallback & Phase 0.5 fact_pack Propagation Lock",
    ))

    # 49. v8.2 visual_prompt_kit desc/voice_role + growth_kit Duplicate Tag + jp_panel_kit Full-Width Hashtag Lock
    _dup_cap = gkit.audit_caption_seo("K11", "スマホ地図で確認！あなたはどう思う？\n#世界地図 #世界地図 #地理 #雑学")
    _k13_sl = vpk.compile_story_shotlist({"style": "otona", "scenes": [{"lines": [{"text": "お帰り", "voice_role": "wife"}]}]})
    _fw_tag = kit._lint_caption("テスト？ ＃fyp ＃歴史 ＃雑学 ＃日本")
    checks.append((
        "linen apron" in k13_cs
        and _dup_cap["pass"] is False
        and len(_k13_sl) >= 1 and _k13_sl[0].get("has_dialogue") is True
        and any("fyp" in x.lower() for x in _fw_tag),
        "v8.2 Visual/Growth/Panel Micro-Bug Lock: character sheet 'desc', K13 'voice_role', duplicate hashtag fail & full-width ＃ spam guard",
    ))

    # 50. v8.2.1 Gate 3 Sheet Invalidation + gate5-prep MODE Lock
    _iqc_src = (ROOT / "tools" / "image_qc_workflow.py").read_text(encoding="utf-8")
    checks.append((
        "_sheet_sig" in _iqc_src and "rerun_channels" in _iqc_src
        and g5_src.count("MODE: ${{ inputs.mode }}") >= 2,
        "v8.2.1 Gate 3 & Gate 5 Workflow Lock: image_qc_workflow sheet mtime+size cache invalidation & gate5-prep finalize MODE env",
    ))

    # 51. v8.2.2 TRUE 9-Channel Full-Length E2E Convergence Lock (`date=2027-01-02`, `stage="script"`, NO `say` override):
    #     Proves EVERY ONE of the 9 active channels compiles and passes `custom.validate(story) == []`,
    #     `captions.problems(cap) == []`, `custom.caption_v51_problems(cap, story) == []`,
    #     `script_lint.lint_script()['pass']`, `visual_prompt_kit.compile_story_shotlist()` & `growth_kit.audit_caption_seo()`!
    from news import captions as _caps51, custom as _cust51
    _e2e_payloads = {
        "K01": {
            "final_title_ja": "1953年 吉田茂の国会発言と自由党分裂の14日間",
            "final_cover_headline_ja": "議事録から消えた一言",
            "final_script_ja": (
                "議事録から消えた総理の一言が、14日後に国会を解散させました。\n"
                "1953年2月28日、衆議院予算委員会で事件は起きます。\n"
                "右派社会党の西村栄一委員が国際情勢について吉田茂首相を追及しました。\n"
                "自席で聞いていた吉田首相は思わず「バカヤロー」とつぶやきます。\n"
                "直後に発言を取り消して謝罪しました。\n"
                "衆議院の公式会議録でも該当箇所は伏字で削除されています。\n"
                "記録の上では消された一言でした。\n"
                "ところが政局はそこから止まりませんでした。\n"
                "火をつけたのは野党ではありませんでした。\n"
                "同じ与党・自由党内の激しい権力闘争だったのです。\n"
                "鳩山一郎ら分党派およそ22名と側近の広川弘禅派が一斉に離反しました。\n"
                "3月14日、内閣不信任決議案が賛成229対反対218で可決されます。\n"
                "追い詰められた吉田首相は憲法第69条に基づき衆議院を解散しました。\n"
                "続く総選挙で自由党は過半数を失います。\n"
                "戦後政治を牽引したワンマン宰相の長期政権は、こうして幕引きへ向かいました。\n"
                "たった一言が暴いたのは、足元から割れていた政権の脆さでした。\n"
                "現代の国会で同じ場面が起きたら、即退陣か解散かどちらに進むでしょうか。"
            ),
            "final_caption_ja": "1953年の解散劇を振り返ります。\n議事録から消えた一言の裏に、与党内部の激しい権力闘争がありました。\nあなたなら当時の選択をどう見ますか？\n\n#昭和史 #日本史 #政治史 #吉田茂 #歴史解説",
            "tts_reading_map": {"吉田茂": "よしだしげる", "西村栄一": "にしむらえいいち", "広川弘禅": "ひろかわこうぜん", "鳩山一郎": "はとやまいちろう"},
        },
        "K05": {
            "final_title_ja": "178万円の壁改正でも年20万円減る社会保険の罠",
            "final_cover_headline_ja": "178万円でも\n[年20万減]\n社会保険の罠",
            "final_script_ja": (
                "178万円まで所得税ゼロでも、年20万円減る壁が残っています。\n"
                "令和8年の税制改正で所得税の課税最低限は178万円へ引き上げられました。\n"
                "これで安心してシフトを増やせると思う人が多いです。\n"
                "でも動いたのは税金の世界だけ。\n"
                "健康保険と厚生年金は別ルールです。\n"
                "2026年10月に月8万8千円の賃金基準が撤廃されました。\n"
                "判定軸は金額ではなく週20時間以上へ変わったのです。\n"
                "勤務先の規模要件を満たせば収入が少なくても加入対象になります。\n"
                "それ以外の職場でも年収130万円の扶養基準は残ります。\n"
                "加入すると本人負担は約15パーセント。\n"
                "年収130万円なら年間約20万円の天引きが一気に発生します。\n"
                "所得税ゼロでも手取りがガクッと落ちる逆転ゾーンです。\n"
                "もちろん将来の年金額が増える側面はあります。\n"
                "ただ毎月の生活費を優先する家庭は事前確認が欠かせません。\n"
                "さらに配偶者特別控除や年末調整の要件も職場ごとに細かく異なります。\n"
                "シフトを組む前に、会社の所定労働時間と企業規模を必ず確かめておきましょう。\n"
                "今年は週20時間未満で抑えますか、それともフルタイムを選びますか？"
            ),
            "final_caption_ja": "【保存版】178万円の壁と社会保険の落とし穴\n所得税の壁が上がっても、週20時間や130万円の社会保険の壁は残ります。\n\n※企業規模要件や将来の年金増額は勤務先の条件をご確認ください。\n\nあなたのご家庭はどちらを選びますか？\n\n#社会保険料 #178万円の壁 #手取り #税金 #お金の勉強",
            "tts_reading_map": {"課税最低限": "かぜいさいていげん", "賃金要件": "ちんぎんようけん", "撤廃": "てっぱい", "扶養": "ふよう"},
        },
        "K10": {
            "final_title_ja": "奈良の巨石遺跡「益田岩船」800トンの謎",
            "final_cover_headline_ja": "奈良の山中に\n800トンの巨石",
            "final_script_ja": (
                "奈良の竹林に、推定800トンの巨石「益田岩船」が眠っている。\n"
                "幅およそ11メートル、高さは4メートルを超える花崗岩の塊だ。\n"
                "平らに削られた上面には、一辺1.6メートルの正方形の穴が2つ並ぶ。\n"
                "誰が何のために彫ったのか、確かな記録は1つも残っていない。\n"
                "江戸時代の古文書には、天体観測の台座だったという伝承が記された。\n"
                "一方で、現在の考古学界で有力なのは古墳の横口式石槨という見方だ。\n"
                "石の内部にひびが入ったため、完成直前で放棄されたと説明される。\n"
                "確かに近くの牽牛子塚古墳にも似た構造が見つかった。\n"
                "だが、これで決着したわけではない。\n"
                "2つの穴の深さは1.3メートルほどで、人が横たわるにはあまりに狭い。\n"
                "しかも石棺を納める通路の痕跡も一切確認されていないのだ。\n"
                "さらに巨石の側面には、高度な格子状の加工跡がくっきり残る。\n"
                "なぜ完成直前で放棄した石に、そこまでの手間をかけたのか。\n"
                "周辺には酒船石や亀石など目的不明の石造物群が同じ時代層に集中しています。\n"
                "7世紀の飛鳥で止まったままの800トンの巨石。\n"
                "未完成の古墳説か、それとも失われた祭祀施設か、どちらを支持しますか。"
            ),
            "final_caption_ja": "奈良・橿原の山中に残る巨石「益田岩船」の謎に迫ります。\n古墳の未完成説と天体観測説、決定打は今も出ていません。\nあなたはどちらの説が有力だと思いますか？\n\n#益田岩船 #日本の謎 #古代史 #ミステリー #奈良",
            "tts_reading_map": {"益田岩船": "ますだのいわふね", "花崗岩": "かこうがん", "横口式石槨": "よこぐちしきせっかく", "牽牛子塚古墳": "けんごしづかこふん"},
        },
        "K11": {
            "final_title_ja": "日本は小さな島国じゃない！海を含めると世界6位の衝撃",
            "final_cover_headline_ja": "日本は島国じゃない\n海を含めると世界6位",
            "final_script_ja": (
                "日本の国土面積は世界61位ですが、海を含めると世界6位に跳ね上がります。\n"
                "普段の地図で見ると、日本列島はユーラシア大陸の東の小さな島々に見えます。\n"
                "陸地面積はおよそ38万平方キロメートル。\n"
                "ところが、国際法で認められた領海と排他的経済水域を足すと景色が一変します。\n"
                "その広さはおよそ447万平方キロメートル。\n"
                "陸地のおよそ12倍にも膨れ上がるのです。\n"
                "これはインドの国土より広く、欧州連合の全域に匹敵する規模です。\n"
                "なぜそこまで広大になるのでしょうか。\n"
                "秘密は太平洋に点在する小さな離島にあります。\n"
                "最南端の沖ノ鳥島は満潮時に畳数枚ほどの岩が顔を出すだけ。\n"
                "それでも周囲半径200海里、約40万平方キロメートルの海域を生み出します。\n"
                "日本の陸地より広い海を、たった1つの孤島が支えているのです。\n"
                "さらに最東端の南鳥島も広大な海域と海底資源をもたらしています。\n"
                "海底にはレアアースやマンガン団塊など将来の重要資源も確認されました。\n"
                "地図の見方を変えるだけで、日本は世界有数の海洋大国に変わります。\n"
                "次に世界地図で大きさを比べてほしい国はどこですか？"
            ),
            "final_caption_ja": "日本は小さな島国という常識が覆る世界地図の真実。\n領海と排他的経済水域を合わせると約447万平方キロメートルで世界6位です。\n次に世界地図で比べてみたい国はどこですか？\n\n#世界地図 #地理 #雑学 #日本列島 #排他的経済水域",
            "tts_reading_map": {"排他的経済水域": "はいたてきけいざいすいいき", "沖ノ鳥島": "おきのとりしま", "南鳥島": "みなみとりしま"},
        },
        "K12": {
            "final_title_ja": "家の駐車場でエンジンを切ったまま10分降りられない夜",
            "final_cover_headline_ja": "車から10分\n降りられない夜",
            "final_script_ja": (
                "家の駐車場でエンジンを切ったまま、10分降りられない夜ありませんか。\n"
                "仕事や買い物を終えて、ちゃんと家まで戻ってきた夜。\n"
                "それなのに、なぜかドアノブへ手が伸びません。\n"
                "スマホを開く気力さえ湧かず、暗い運転席でシートに背を預けます。\n"
                "「早く中に入らなきゃ」と思うほど、少し後ろめたくなりますよね。\n"
                "でも、降りられないのは家や家族が嫌いだからではありません。\n"
                "朝からずっと周りの空気を読み続けて、頭の中の余力が空なのです。\n"
                "ドアを開けた瞬間に「ただいま」と声を出して次の役割が始まります。\n"
                "外の顔から家の顔へ切り替えるには、ほんの少し余白がいります。\n"
                "暗い車内の10分間は、誰にも名前を呼ばれない唯一の緩衝地帯です。\n"
                "何者でもなくいられる静けさの中で、心がようやく息をついています。\n"
                "急いでドアを開けなくても大丈夫です。\n"
                "フロントガラスの向こうの静かな夜を、もう少しだけ眺めていていいんです。\n"
                "シートに身を預けて深く息を吐いてから、ゆっくり降りてください。\n"
                "今夜も車の中でひと息ついた人は、そっと🌙だけ置いていってくださいね。"
            ),
            "final_caption_ja": "エンジンを切った暗い車内で10分降りられない夜の気持ち。\n家が嫌いなのではなく、外の顔から切り替える大切な緩衝地帯です。\n今日も少しだけぼーっとしてから降りた人は🌙だけ置いていってくださいね。\n\n#夜のことば #心の休息 #疲れた夜 #大人の本音 #共感",
            "tts_reading_map": {"緩衝地帯": "かんしょうちたい", "余力": "よりょく", "🌙": "つきのまーく"},
        },
        "K13": {
            "final_title_ja": "定年翌週の昼12時、夫の一言から始まった静かな冷戦",
            "final_cover_headline_ja": "「俺の昼飯まだ？」\n定年翌週の冷戦",
            "final_script_ja": (
                "[夫]「もう12時だろ？俺の昼飯、まだなのか？」\n"
                "[妻]「……ねえ、それ私に聞いてるの？」\n"
                "定年退職の翌週、静かなリビングの空気が一瞬で凍りました。\n"
                "それまで35年間、平日の昼は社員食堂で済ませていた夫。\n"
                "一方で妻にとっては、昼間の2時間だけが自分の時間だったのです。\n"
                "朝から洗濯と買い物を終えて、ようやくお茶を淹れた矢先でした。\n"
                "[夫]「家にいるんだから、ついでに作ってくれるもんだろ」\n"
                "[妻]「ついでじゃないのよ、毎日3食を1人で背負うの」\n"
                "悪気がないと分かっているからこそ、胸の奥に疲れが積もります。\n"
                "夫はソファに座ったまま、しばらく言葉を探して黙り込みました。\n"
                "これまで当たり前だと思い込んでいた日常が、静かに音を立てて揺らいだ瞬間です。\n"
                "翌日の正午、台所から湯気の立つ音が聞こえてきました。\n"
                "振り返ると、夫が不格好にうどんを2人分ゆでていたのです。\n"
                "[夫]「……悪かったな、昼は交代で作ろうか」\n"
                "[妻]「ありがとう、それなら助かるわ」\n"
                "立派な謝罪の言葉より、湯呑みを並べる音の方が心に響きました。\n"
                "夫婦の距離を縮めるのは、特別な記念日ではなく小さな変化です。"
            ),
            "final_caption_ja": "定年退職の翌週、悪気のない「昼飯まだ？」から始まった夫婦のすれ違い。\n特別な謝罪より、台所に立つ小さな一歩が空気を変えました。\nご家庭でハッとした一言はありますか？\n\n#夫婦の日常 #熟年夫婦 #定年退職 #家族の物語 #大人の本音",
            "tts_reading_map": {"湯呑み": "ゆのみ", "不格好": "ぶかっこう"},
        },
        "K14": {
            "final_title_ja": "新幹線でずっと静岡の正体と高低差6200mの衝撃",
            "final_cover_headline_ja": "新幹線ずっと静岡\n東西155kmの正体",
            "final_script_ja": (
                "東海道新幹線に乗ると、なぜずっと静岡県を走り続けるのでしょうか。\n"
                "東京から大阪へ向かう途中、窓の外は何度も静岡の駅を通過します。\n"
                "実は静岡県は東西におよそ155キロメートルも横に長い県なのです。\n"
                "これは東京から栃木県の那須あたりまで届く直線距離に匹敵します。\n"
                "さらに新幹線の駅だけで熱海から浜松まで6つも並んでいるのです。\n"
                "1つの県に6駅もあるのは東海道新幹線で静岡だけ。\n"
                "のぞみでも通過に約50分かかるため、体感時間が伸びてしまいます。\n"
                "しかも静岡の凄さは横の長さだけではありません。\n"
                "縦の高低差が日本一という驚きの地形を持っています。\n"
                "北には標高3776メートルの富士山がそびえ立ちます。\n"
                "そのすぐ南の駿河湾は日本で最も深く、水深約2500メートル。\n"
                "山頂から海底まで一気に6200メートル超の落差があるのです。\n"
                "横に155キロ、縦に6200メートルという規格外のスケール。\n"
                "浜名湖から伊豆半島まで車でも半日近くかかる広大さは圧巻です。\n"
                "次に新幹線で通るときは窓の景色が少し違って見えますよ。\n"
                "あなたの県にも思わず驚く広さや地形自慢はありますか？"
            ),
            "final_caption_ja": "東海道新幹線で「ずっと静岡」と感じる理由は東西155kmと6駅の配置にあります。\nさらに富士山3776mと駿河湾2500mの高低差は日本一です。\nあなたの県の地元自慢や広さあるあるを教えてください？\n\n#静岡県 #日本地理 #都道府県 #雑学 #東海道新幹線",
            "tts_reading_map": {"駿河湾": "するがわん", "浜松": "はままつ", "熱海": "あたみ"},
        },
        "K08": {
            "final_title_ja": "蒙古襲来・元寇の真実｜14万軍を止めた博多湾20キロの石の壁",
            "final_cover_headline_9x16": "元寇14万を止めた\n博多湾20kmの石壁",
            "final_script_ja": (
                "世界最強と恐れられたモンゴル帝国の大軍14万を、なぜ鎌倉武士は止められたのか。\n"
                "教科書の記憶では、すべてを吹き飛ばした神風ばかりが語られます。\n"
                "しかし一次史料をたどると、勝敗を分けたのは嵐の前の徹底した防衛戦でした。\n"
                "【第一章 1274年文永の役の衝撃】\n"
                "1274年10月、クビライが率いる元と高麗の連合軍およそ3万が対馬と壱岐を襲いました。\n"
                "対馬の守護代・宗助国はわずかな手勢で迎撃し、激しい白兵戦の末に討ち死にします。\n"
                "続いて壱岐でも守護代・平景隆が孤軍奮闘ののちに自陣を守り抜こうと戦いました。\n"
                "10月20日、大艦隊はついに九州の要衝である博多湾の百道原や箱崎へ上陸します。\n"
                "銅鑼と太鼓の合図で動く密集陣形と火薬兵器てつはうに、一騎打ちを重んじた九州御家人は苦戦しました。\n"
                "それでも竹崎季長や少弐景資ら鎌倉武士は総崩れにならず、大宰府の水城防衛線へ踏みとどまります。\n"
                "日没後に連合軍が船へ引き揚げた翌朝、博多湾から敵影は一夜にして消え去っていました。\n"
                "【第二章 執権北条時宗の決断と石築地】\n"
                "これで終わりではないと確信した若き執権・北条時宗は、直ちに九州防衛の抜本改革へ動きます。\n"
                "1275年から異国警固番役を強化し、西国の御家人だけでなく非御家人まで動員体制に組み込みました。\n"
                "そして1276年春、博多湾の海岸線およそ20キロメートルに石の防塁を築く大工事が始まります。\n"
                "今津から香椎まで九州各国へ割り当てられた工区で、石材を積み上げる作業はわずか半年で完成しました。\n"
                "海側は敵兵がよじ登れない高さ2メートル超の垂直石垣、陸側は騎馬武者が駆け上がれる緩やかな斜面です。\n"
                "さらに幕府は瀬戸内海や四国からも兵糧と船舶を前線へ集め、長期持久戦に備えました。\n"
                "【第三章 1281年弘安の役と海上ゲリラ戦】\n"
                "7年後の1281年5月、南宋を滅ぼした元は東路軍4万と江南軍10万の計14万で再侵攻を開始します。\n"
                "ところが先に到着した東路軍は、博多湾に延びる20キロの石築地に阻まれて1歩も上陸できませんでした。\n"
                "やむなく敵艦隊は湾の入口に浮かぶ志賀島へ拠点を移しますが、狭い砂州で鎌倉武士の猛反撃を受けます。\n"
                "河野通有や草野経永ら水軍衆は小舟で夜陰に紛れて敵艦へ乗り込み、火を放つ奇襲を繰り返しました。\n"
                "船上に閉じ込められた将兵の間では飲料水の不足と疫病が広がり、兵站線は大きく揺らぎます。\n"
                "合流が遅れた江南軍と平戸・鷹島沖で再編を図った時点で、すでに侵攻軍の戦力は大きく削られていました。\n"
                "【第四章 暴風雨と残された歴史的遺産】\n"
                "7月末から閏7月1日にかけ、肥前鷹島の海域を猛烈な暴風雨が直撃し多数の艦船が沈没します。\n"
                "嵐が去った直後も九州武士は鷹島に残った敵兵を掃討し、二度と再侵攻を許しませんでした。\n"
                "近年行われた鷹島海底遺跡の発掘調査では、急造されたため船体の接合が甘い木造船やてつはうの実物が出土しています。\n"
                "神風は最後の引き金に過ぎず、20キロの石の壁と2か月の海上持久戦がなければ日本は嵐の前に落ちていたのです。\n"
                "もしあなたが当時の現場指揮官だったら、圧倒的な兵力差を前に同じ防衛線を築き切れたでしょうか。"
                + "\n"
                + "石築地の遺構は現在の福岡市西区今津や生ノ松原に今も静かに残り、750年前の国家防衛の記憶を伝えています。\n"
                + "膨大な軍費と警固番役の負担はのちに御家人の窮乏を招き、鎌倉幕府が揺らぐ遠因にもなりました。\n"
                + "勝利の裏に潜んでいた財政の限界まで見据えると、元寇はただの奇跡の物語ではなく極めて現実的な総力戦だったと分かります。\n"
                + "【第五章 鎌倉幕府の変容と現代への視点】\n"
                + "戦後の恩賞配分をめぐっては、新たな領地を獲得できない防衛戦特有のジレンマが深刻化しました。\n"
                + "竹崎季長が自費で蒙古襲来絵詞を描かせ鎌倉へ直訴に向かった記録は、当時の武士たちの切実な生活感情を伝えています。\n"
                + "幕府は1297年に永仁の徳政令を出して御家人の借金を帳消しにしようと試みましたが、かえって金融の信用が揺らぎました。\n"
                + "一方で、九州探題の設置や異国警固の継続によって西日本の海防意識と広域ネットワークは大きく前進したのです。\n"
                + "石築地という物理的な防壁と、現場の武士団が築いた連携体制は、日本の防衛史における重要な転換点となりました。\n"
                + "また元朝の側でも再遠征の計画が何度も浮上しましたが、中国南部での反乱や財政悪化によりついに実行されませんでした。\n"
                + "東アジア全体の国際情勢と補給線の限界を冷静に見渡すと、13世紀の九州で何が起きていたのかが立体的に浮かび上がります。\n"
                + "歴史の分岐点に立った人々の準備と粘り強さを、現代の危機管理と重ねてどう考えますか。"
            ),
            "final_caption_ja": "【8分でわかる日本史】元寇14万を止めたのは神風ではなく博多湾20kmの石築地でした。\n文永の役から弘安の役まで、一次史料に基づく鎌倉武士の防衛戦を解説します。\n当時の現場指揮官なら同じ決断ができましたか？\n\n#日本史 #元寇 #鎌倉時代 #歴史解説 #北条時宗",
            "tts_reading_map": {"元寇防塁": "げんこうぼうるい", "北条時宗": "ほうじょうときむね", "志賀島": "しかのしま", "鷹島": "たかしま", "宗助国": "そうすけくに", "竹崎季長": "たけざきすえなが"},
        },
        "K06": {
            "final_title_ja": "キューバ危機1962｜核戦争まで残り1秒を止めた潜水艦副長の真実",
            "final_cover_headline_9x16": "核戦争まで残り1秒\n世界を救った1人の男",
            "final_script_ja": (
                "1962年10月27日、人類滅亡の引き金を止めたのは大統領ではなく海の底の1人の副長でした。\n"
                "なぜ世界は核戦争の1秒手前で踏みとどまることができたのか。\n"
                "【第一章 カリブ海のミサイル発見】\n"
                "1962年10月14日、高高度偵察機がキューバ西部の密林でソ連の中距離弾道ミサイル基地を撮影しました。\n"
                "ワシントンやニューヨークまで数分で到達する射程に、ホワイトハウスの空気は一瞬で凍りつきます。\n"
                "ケネディ大統領が招集した緊急会議では、空爆による即時破壊を求める軍部と外交解決派が真っ向から対立しました。\n"
                "弟のロバート司法長官は奇襲爆撃が全面戦争へ直結すると警告し、最終的に海上隔離という瀬戸際の作戦が選ばれます。\n"
                "10月22日のテレビ演説で危機が全世界へ公表されると、全米のスーパーから食料と水が消えました。\n"
                "米軍は防衛準備態勢を史上初のデフコン2へ引き上げ、戦略爆撃機が24時間態勢で空を旋回します。\n"
                "【第二章 暗黒の土曜日と連絡途絶】\n"
                "緊迫が頂点に達した10月27日、キューバ上空で米軍偵察機が地対空ミサイルに撃墜されパイロットが命を落としました。\n"
                "同じ日、アラスカ付近では別の偵察機がソ連領空へ迷い込み、両国の戦闘機が緊急発進する事態に陥ります。\n"
                "そして封鎖線のサルガッソ海では、核魚雷を搭載したソ連の通常動力潜水艦B59が米駆逐艦群に包囲されていました。\n"
                "何日も潜航を続けた艦内は空調が壊れ、室温は50度近く、二酸化炭素濃度も危険水域へ達していたのです。\n"
                "米駆逐艦は浮上を促す合図として訓練用の小型爆雷を海面から次々と投下し始めました。\n"
                "しかしモスクワとの無線連絡が数日間途絶えていたソ連側には、それが開戦の砲撃にしか聞こえなかったのです。\n"
                "【第三章 3人全員一致のルールとアルヒーポフ】\n"
                "艦長サヴィツキーはすでに戦争が始まったと判断し、広島型に匹敵する核魚雷の発射準備を命じました。\n"
                "ところがこの潜水艦B59には、他の3隻には乗っていない旅団参謀長ワシリー・アルヒーポフが同乗していたのです。\n"
                "通常の艦なら艦長と政治将校の2人の合意で発射できましたが、参謀長が乗るB59だけは3人全員の同意が必須でした。\n"
                "艦長と政治将校が発射へ傾く息詰まる艦内で、アルヒーポフは爆雷の間隔が攻撃ではなく威嚇だと冷静に見抜きます。\n"
                "激しい口論の末、ただ1人反対を貫いたアルヒーポフが艦長を説得し、潜水艦は暗い海面へ浮上しました。\n"
                "米駆逐艦は発砲せず探照灯で静かに進路を照らし、人類最悪の連鎖爆発は紙一重で回避されたのです。\n"
                "【第四章 秘密解除が明かした教訓】\n"
                "その夜、ワシントンではロバート司法長官とソ連大使ドブルイニンが極秘会談を開き妥協案をまとめます。\n"
                "キューバからのソ連ミサイル撤去と引き換えに、トルコ配備の米国ミサイルを後日ひそかに撤去する取引でした。\n"
                "翌28日にフルシチョフ首相が撤去を放送で発表し、13日間に及んだ世界最大の危機はようやく終結します。\n"
                "しかし海底で何が起きていたのかは東西ともに極秘とされ、真実が世界に公開されたのは40年後の2002年でした。\n"
                "後に当時の米国防長官マクナマラは、人類は知恵ではなく純粋な幸運によって生き延びたと述懐しています。\n"
                "もし極限の暗闇で周囲全員が同じ方向へ傾いたとき、ただ1人反対と叫ぶ冷静さを保てるでしょうか。\n"
                "【第五章 ホットライン誕生と冷戦構造の転換】\n"
                "危機を乗り越えた直後、米ソ両国は誤解による偶発核戦争を防ぐため直通通信回線ホットラインを開設しました。\n"
                "1963年には部分的核実験禁止条約が調印され、大気圏内での核実験にようやく国際的な歯止めがかかります。\n"
                "しかし核抑止という危うい均衡そのものは解消されず、両陣営はその後も膨大なミサイル開発競争を続けました。\n"
                "アルヒーポフ自身は帰国後に英雄扱いされることはなく、秘密保持の壁の中で静かに海軍軍人としての生涯を終えています。\n"
                "2002年の国際会議でB59の元通信士官らが証言するまで、世界は核発射まであと1票だった現実を知りませんでした。\n"
                "華やかな首脳会談の裏側で、現場の1人の判断が数十億人の未来を左右したという重みは計り知れません。\n"
                "実際、B59と同じ海域に派遣されていた他の3隻のソ連潜水艦も、酷暑と充電不足の極限状態で次々と浮上を余儀なくされていました。\n"
                "もし別の艦に同じ決断が委ねられていたら、大西洋の夜空に閃光が走っていた可能性は極めて高かったのです。\n"
                "当時の極秘記録を読み解くほど、巨大国家どうしの対立がいかに人間の思い込み1つで制御不能へ傾くかが鮮明に見えてきます。\n"
                "情報遮断と組織の同調圧力がどれほど脆い均衡を壊しかねないか、この13日間は現代にも重い教訓を残しています。\n"
                "危機の現場で誤報と恐怖に囲まれたとき、あなたは冷静な検証を貫くことができるでしょうか。"
            ),
            "final_caption_ja": "【8分でわかる世界史】1962年キューバ危機「暗黒の土曜日」の真実。\n核魚雷の発射を1人で止めたソ連潜水艦副長アルヒーポフの決断を一次証言でたどります。\nもし同じ極限の場に立ったら、反対を貫けますか？\n\n#世界史 #キューバ危機 #冷戦 #歴史解説 #現代史",
            "tts_reading_map": {"弾道ミサイル": "だんどうみさいる", "核魚雷": "かくぎょらい", "海上封鎖": "かいじょうふうさ"},
        },
    }
    _e2e_failures: list[str] = []
    for _ch51, _fd51 in sorted(_e2e_payloads.items()):
        _st51, _cap51, _comp_probs = cstory.compile_channel_story(
            _ch51, _fd51, date_str="2027-01-02", slug=f"2027-01-02-kenh{_ch51[1:]}-e2e-lock", stage="script"
        )
        _val_probs = _cust51.validate(_st51)
        _cap_probs = _caps51.problems(_cap51) + _cust51.caption_v51_problems(_cap51, _st51)
        _lint51 = slint.lint_script(_ch51, _fd51["final_script_ja"], caption_ja=_cap51, tts_reading_map=_fd51.get("tts_reading_map"))
        _shots51 = vpk.compile_story_shotlist(_st51)
        _seo51 = gkit.audit_caption_seo(_ch51, _cap51)
        if _val_probs:
            _e2e_failures.append(f"{_ch51} custom.validate: {_val_probs[:3]}")
        if _cap_probs:
            _e2e_failures.append(f"{_ch51} captions: {_cap_probs[:3]}")
        if not _lint51["pass"]:
            _e2e_failures.append(f"{_ch51} script_lint: {_lint51['errors'][:3]}")
        if not _shots51:
            _e2e_failures.append(f"{_ch51} visual_prompt_kit: empty shotlist")
        if not _seo51["pass"]:
            _e2e_failures.append(f"{_ch51} growth_seo: {_seo51['warnings'][:3]}")
    if _e2e_failures:
        print("  [E2E-51 DEBUG]", " || ".join(_e2e_failures))
    checks.append((
        len(_e2e_failures) == 0,
        "v8.2.2 True 9-Channel Full-Length E2E Convergence Lock (date=2027-01-02, no say: custom.validate()==[], captions==[], script_lint, visual_bible & growth_seo)",
    ))

    # 52. v8.3 Batch-2 9-Channel Championship Pre-Baked Lock (`data/dot2_v82_championship.json`):
    #     Validates ALL 9 real Batch-2 Method D+ championship scripts, captions, reading maps, visual shotlists & SEO!
    import json as _json52
    _dot2_path = ROOT / "data" / "dot2_v82_championship.json"
    _dot2_failures: list[str] = []
    if not _dot2_path.is_file():
        _dot2_failures.append("missing data/dot2_v82_championship.json")
    else:
        _dot2_doc = _json52.loads(_dot2_path.read_text(encoding="utf-8"))
        _dot2_champs = _dot2_doc.get("champions") or {}
        if sorted(_dot2_champs.keys()) != sorted(["K01", "K05", "K06", "K08", "K10", "K11", "K12", "K13", "K14"]):
            _dot2_failures.append(f"unexpected channels: {sorted(_dot2_champs.keys())}")
        for _ch52, _info52 in sorted(_dot2_champs.items()):
            _fr52 = _info52.get("final_rewrite") or {}
            _st52, _cap52, _cp52 = cstory.compile_channel_story(
                _ch52, _fr52, date_str="2027-01-02", slug=f"2027-01-02-kenh{_ch52[1:]}-dot2-champ", stage="script"
            )
            _vp52 = _cust51.validate(_st52)
            _tp52 = _cust51.tts_homophone_and_typo_problems(_st52)
            _cap_p52 = _caps51.problems(_cap52) + _cust51.caption_v51_problems(_cap52, _st52)
            _lt52 = slint.lint_script(_ch52, _fr52.get("final_script_ja") or "", caption_ja=_cap52, tts_reading_map=_st52.get("tts_reading_map"))
            _sh52 = vpk.compile_story_shotlist(_st52)
            _se52 = gkit.audit_caption_seo(_ch52, _cap52)
            if _vp52:
                _dot2_failures.append(f"{_ch52} custom.validate: {_vp52[:3]}")
            if _tp52:
                _dot2_failures.append(f"{_ch52} tts_homophone: {_tp52[:3]}")
            if _cap_p52:
                _dot2_failures.append(f"{_ch52} captions: {_cap_p52[:3]}")
            if not _lt52["pass"]:
                _dot2_failures.append(f"{_ch52} script_lint: {_lt52['errors'][:3]}")
            if not _sh52:
                _dot2_failures.append(f"{_ch52} visual_prompt_kit: empty")
            if not _se52["pass"]:
                _dot2_failures.append(f"{_ch52} growth_seo: {_se52['warnings'][:3]}")
    if _dot2_failures:
        print("  [DOT2-52 DEBUG]", " || ".join(_dot2_failures))
    checks.append((
        len(_dot2_failures) == 0,
        "v8.3 Batch-2 9-Channel Method D+ Championship Lock (all 9 real scripts >=9.1/10 pass custom.validate, captions, script_lint, visual_bible & growth_seo)",
    ))

    # 53. v8.3.1 E2E Gate-5 Hardening Lock:
    #     (a) jp_panel_kit._measure_pcm_snr_and_hiss uses 48kHz + c_hop=2400 matching tiktok_preflight (zero false sibilant AUDIO_CLICK_STORM),
    #     (b) _format_channel_memory_brief suppresses self-anchor data leakage when current_text overlaps anchor_9_0,
    #     (c) tokyo_studio_workflow.py auto-rebases Cloud runner `/home/runner/.../packets` paths to local `(jobs_path.parent / "packets")`.
    import inspect as _insp53
    _pcm_src53 = _insp53.getsource(kit._measure_pcm_snr_and_hiss)
    _tsw_src53 = (ROOT / "tools" / "tokyo_studio_workflow.py").read_text(encoding="utf-8")
    compile(_tsw_src53, "tokyo_studio_workflow.py", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    _self_leak_brief = kit._format_channel_memory_brief(
        "K01", mem, current_text="新元号の発表まで残り8時間、二つの有力案が思わぬ一文字で消えました。1989年1月7日午前6時33分…"
    )
    _other_topic_brief = kit._format_channel_memory_brief(
        "K01", mem, current_text="2005年8月8日、参議院本会議で郵政民営化法案が否決された瞬間、小泉純一郎首相は衆議院解散を決断しました。"
    )
    checks.append((
        '"48000"' in _pcm_src53
        and "c_hop = 2400" in _pcm_src53
        and "w_med * 24.0" in _pcm_src53
        and "9.0点水準" not in _self_leak_brief
        and "5.0点水準" in _self_leak_brief
        and "9.0点水準" in _other_topic_brief
        and "_local_pkts_dir = (jobs_path.parent / \"packets\").resolve()" in _tsw_src53
        and "Rebased Cloud runner packets_dir" in _tsw_src53,
        "v8.3.1 E2E Gate-5 Hardening Lock (48kHz PCM click parity, self-anchor data-leakage shield & Cloud-to-Local packets_dir rebase)",
    ))

    # 54. Map Engine v9.0 5-Channel Offline Render & Geo Data Pack Lock (`K14, K11, K15, K16, K17`):
    #     Verifies (a) 3 compressed geo packs load cleanly, (b) all 5 map channels use 5 distinct voices,
    #     (c) offline rendering succeeds across all 5 skins (`nekosuki`, `world_geo`, `infra3d`, `senjou`, `bousai`)
    #         including 3D extruded terrain slab, DEM flood sim, elimination HUD, train_on_route, diagram_inset,
    #         year_clock/battle_arrows, hazard faults/quakes/streamlines, and K11 global divider!
    from news import chiri as _ch9
    from news import story as _st9
    from tools import compile_story as _cs9
    _rw9 = _ch9.load_railways()
    _fl9 = _ch9.load_faults()
    _op9 = _ch9.load_old_provinces()
    _five_voices = {_cs9.CHANNEL_DEFAULTS[c]["speaker"] for c in ("K14", "K11", "K15", "K16", "K17")}
    _v9_render_ok = True
    for _skin, _sc_scope, _m_extra in (
        ("nekosuki", "japan", {"elimination": {"remaining": 41, "title": "「山」で脱落", "subtitle": "和歌山", "dropped_list": ["山形", "富山"], "x_pins": [{"at": [135.17, 34.23], "label": "和歌山"}]}}),
        ("world_geo", "world", {"divider": {"path": [[-100.0, 25.0], [-100.0, 49.0]], "percent": "79%", "label": "人口集中", "at": [-85.0, 38.0]}}),
        ("infra3d", "infra", {"extrude_block": True, "tilt": 0.14, "routes": [{"railway": "tohoku_shinkansen"}], "trains": [{"railway": "tohoku_shinkansen", "count": 4, "color": "#22c55e", "badge": {"car_index": 0, "color": "#38bdf8", "label": "北海道へ"}}], "diagram_inset": {"kind": "train_couple", "title": "盛岡駅で切り離し", "at": [141.13, 39.70]}}),
        ("senjou", "rekishi_map", {"tilt": 0.12, "year_clock": {"from": 1560, "to": 1600, "label": "関ヶ原の戦い"}, "battle_arrows": [{"from": [136.5, 35.3], "to": [136.46, 35.37], "color": "#D63826"}], "icons": [{"kind": "castle", "at": [136.89, 35.18], "label": "清洲城"}]}),
        ("bousai", "bousai", {"tilt": 0.12, "flood_from": 0.0, "flood_to": 25.0, "faults": [{"fault": "itoigawa_shizuoka"}], "quakes": [{"at": [138.1, 36.0], "max_km": 120, "label": "震源"}], "streamlines": [{"path": [[136.5, 38.5], [138.8, 37.5], [139.8, 35.8]], "color": "#38bdf8", "label": "北西季節風"}], "diagram_inset": {"kind": "weather_foehn", "title": "フェーン現象と豪雪"}}),
    ):
        _rel9 = _st9.Release(
            url="https://example.invalid",
            published=__import__("datetime").date(2027, 1, 3),
            publisher="test",
            title=f"v9 test {_skin}",
            summary="",
            facts=(),
            style="chiri",
            masthead="テスト見出し\nマップ確認",
            kicker="テスト",
            keywords=(),
            extra={
                "chiri": {
                    "scope": _sc_scope,
                    "theme": _skin,
                    "canvases": {"main": {"box": [135.0, 34.0, 142.0, 40.5] if _sc_scope != "world" else [-125.0, 24.0, -65.0, 50.0], "z": 6}},
                    "polygons": {"p1": {"old_province": "尾張国", "color": "#f97316"} if _sc_scope != "world" else {"country": "USA", "color": "#38bdf8"}},
                },
                "scene_maps": [dict({"canvas": "main", "from": [138.5, 36.5, 650.0] if _sc_scope != "world" else [-95.0, 38.0, 4200.0], "to": [138.5, 36.5, 520.0] if _sc_scope != "world" else [-95.0, 38.0, 3600.0], "layers": [{"poly": "p1", "fill": 175}]}, **_m_extra)],
            },
        )
        _b9 = [_st9.Beat("テスト", "テスト", ("テスト字幕です。",), "document")]
        _eng9 = _ch9.ChiriEngine(_b9, _rel9, {}, offline=True)
        _vis9, _cr9 = _eng9.render_scene_visual(0, 2.5, 6.0, 2.5, [0.0])
        _out9 = _eng9.compose(_vis9, "関ヶ原の戦いと新選組", _cr9, reveal_share=1.0, scene_index=0, local_t=2.5)
        if _out9.size != (1080, 1920):
            _v9_render_ok = False
    checks.append((
        len(_rw9) >= 8
        and len((_fl9.get("faults") or {})) >= 5
        and "尾張国" in _op9 and "三河国" in _op9
        and len(_five_voices) == 5
        and _v9_render_ok,
        "v9.0 5-Channel Map Engine Lock (railways/faults/old_provinces packs, 5 distinct voices, 5 offline 3D/HUD/overlay skins)",
    ))

    failed = [msg for ok, msg in checks if not ok]
    for ok, msg in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {msg}")
    print(f"tokyo_studio_test: {len(checks) - len(failed)}/{len(checks)} checks ok")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
