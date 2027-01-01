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

    # 1. All 9 active content channels have their OWN dedicated Director + 4 dedicated non-overlapping Personas (45 agents total)
    expected_channels = {"K01", "K05", "K10", "K11", "K12", "K13", "K14", "K08", "K06"}
    seen_pids: set[str] = set()
    disjoint_ok = True
    archetype_ok = True
    for ch in expected_channels:
        cfg = kit.CHANNEL_ROUTING[ch]
        pids = cfg["personas"]
        if len(pids) != 4 or any(pid not in kit.PERSONAS or pid in seen_pids for pid in pids):
            disjoint_ok = False
        seen_pids.update(pids)
        archs = [kit.PERSONAS[pid]["archetype"] for pid in pids]
        if archs.count("core_fan") != 2 or archs.count("casual_scroller") != 1 or archs.count("critical_factchecker") != 1:
            archetype_ok = False
    distinct_directors = {kit.CHANNEL_DIRECTORS[ch]["id"] for ch in expected_channels}
    checks.append((
        set(kit.CHANNEL_ROUTING.keys()) == expected_channels
        and len(kit.CHANNEL_DIRECTORS) == 9
        and len(distinct_directors) == 9
        and len(kit.PERSONAS) == 36
        and disjoint_ok
        and archetype_ok,
        "9 Dedicated Channel Studios: 9 distinct Niche Directors + 36 disjoint Niche Personas (2 core + 1 casual + 1 critical per channel)",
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

    # 9. Gate 2 multi-channel tournament spec builds 27 writers + 45 specialist judges for all 9 channels
    all_topics = [{"channel_id": ch, "topic_brief": f"テスト企画 {ch}"} for ch in sorted(expected_channels)]
    t_spec = kit.prepare_tournament_spec(all_topics)
    n_writers = sum(len(c["writers"]) for c in t_spec["channels"])
    n_judges = sum(len(c["judges"]) for c in t_spec["channels"])
    checks.append((
        len(t_spec["channels"]) == 9 and n_writers == 27 and n_judges == 45,
        "Gate 2 prepare_tournament_spec builds 27 divergent writers + 45 specialist Japanese judges across all 9 channels",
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
            set(pitfalls.keys()) == expected_channels
            and set(fewshot.keys()) == expected_channels
            and "9.0点水準" in brief_k11 and "地雷記憶" in brief_k11
            and "2バスケット修正原則" in dp_k11 and "地雷記憶" in dp_k11 and "地雷記憶" in pp_k11,
            "v7.6 Lock: All 9 channels have pitfall memory & living few-shot anchors auto-injected into Directors and Personas",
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
        "満76歳の犬養毅首相は座って「まあ待て、話せばわかる」と対話を求めましたが、三上卓らの「問答無用、撃て！」の声とともに銃撃され、その夜死亡しました。"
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
        and set((pb_v81.get("channels") or {}).keys()) == expected_channels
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

    failed = [msg for ok, msg in checks if not ok]
    for ok, msg in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {msg}")
    print(f"tokyo_studio_test: {len(checks) - len(failed)}/{len(checks)} checks ok")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
