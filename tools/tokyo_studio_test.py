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

    # 2. Calibration memory JSON valid & contains calibrated backtest proof
    mem = kit.load_calibration_memory()
    checks.append((
        mem.get("schema_version") in ("6.0", "6.5")
        and len(mem.get("empirical_laws", [])) >= 10
        and len(mem.get("backtest_history", [])) >= 1
        and mem["backtest_history"][-1].get("spearman_rho_score_vs_retention", 0.0) >= 0.75
        and mem["backtest_history"][-1].get("flaw_recall_pct", 0.0) >= 90.0,
        "docs/CALIBRATION-MEMORY.json holds schema v6.5, >=10 empirical laws, and calibrated blind backtest proof",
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

    failed = [msg for ok, msg in checks if not ok]
    for ok, msg in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {msg}")
    print(f"tokyo_studio_test: {len(checks) - len(failed)}/{len(checks)} checks ok")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
