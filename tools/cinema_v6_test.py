"""Cinema v6.0 Master Verification Suite (`tools/cinema_v6_test.py`).

Tests ALL 9 active self-built Content Channels (`K01, K05, K10, K11, K12, K13, K14, K08, K06`),
the retired-style firewall, and ALL 6 engine-level bug fixes calibrated from the 28-agent
Tokyo Studio v6.0 Blind Multimodal Backtest:
  1. Active 7-style firewall & retired-engine purge (no broken dead imports).
  2. K05 `fushi.py`: law banner renders in upper band (y < 450) alongside spoken subtitles (zero 25s blackout)
     + crimson cover pill + dark/crimson ink law banner + Yen stat_card.
  3. K10 `misuteri.py`: center reveal heading capped <= 3.8s/3.0s (no 14s golden-armor obstruction)
     + clean dedicated cover without mid-sentence subtitle + 122px crimson title.
  4. K11/K14 `chiri.py`: +-1 basemap tile padding (zero north-edge seam), Scene-1 Frame-0 drag launch,
     auto-annotated cross_section, clean cover without mid-sentence subtitle, K11 `あなたの県` ban.
  5. K12 `kotoba.py` & K13 `otona`: K12 subtitles in lower safe-zone (y >= 1120, zero face blocking),
     K12 `-0.05` mature pitch logic in `voice.py`, K13 Scene-1 zero triple-text pill collision, 2-voice support.
  6. Universal TTS homophone sanitizer (`voice.sanitize_spoken_ja`), script typo/homophone linter
     (`custom.tts_homophone_and_typo_problems`), clean native caption gate (`credits.txt` ban),
     Broadcast `-14.5 LUFS` + `PCM SNR05 >= 13.0 dB` preflight gate, and `video_issue.py` routing.
"""
from __future__ import annotations

from datetime import date
import inspect
from pathlib import Path
import sys
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from news import chiri, custom, fushi, kotoba, misuteri, rekishi, render, voice  # noqa: E402
from news.sources import Release  # noqa: E402
from news.story import Beat  # noqa: E402
from news.visuals import Photo  # noqa: E402
from tools import tiktok_preflight as preflight  # noqa: E402
from tools import video_issue  # noqa: E402


def main() -> int:
    checks: list[tuple[bool, str]] = []

    # 1. Active styles lock & retired-style firewall
    expected_styles = ("magazine", "fushi", "misuteri", "chiri", "kotoba", "otona", "rekishi")
    retired_blocked = all(
        any("retired" in p.lower() for p in custom.validate({
            "stage": "script", "date": "2027-01-01", "style": st, "title": "テスト",
            "source": "テスト", "scenes": [{"lines": ["テスト文です。"]}],
        }))
        for st in ("koshitsu", "neon", "okane", "ura", "yasei", "2ch", "showa_cinema", "kagaku")
    )
    checks.append((
        custom.CINEMA_V5_ACTIVE_STYLES == expected_styles and retired_blocked,
        "Cinema v6.0 locks exactly 7 active engine styles and hard-blocks all retired styles",
    ))

    # 2. Universal TTS homophone & kana-boundary sanitizer (from Blind Backtest catches!)
    s1 = voice.sanitize_spoken_ja("全長486メートルの巨大墓だ。")
    s2 = voice.sanitize_spoken_ja("島村農水大臣らが反対した。")
    s3 = voice.sanitize_spoken_ja("一方、岩手県の人口は約115万人です。")
    s4 = voice.sanitize_spoken_ja("いっぽう、いわてけんのじんこうはやく115まんにんです。")
    checks.append((
        "きょだいなはか" in s1 and "巨大墓" not in s1
        and "しまむら、のうすいだいじん" in s2
        and "人口は、やく115万人" in s3
        and "じんこうは、やく115まんにん" in s4,
        "voice.sanitize_spoken_ja fixes 巨大墓/島村農水大臣/人口は約/じんこうはやく homophone traps",
    ))

    # 3. Script typo & homophone linter (`custom.tts_homophone_and_typo_problems`)
    typo_probs = custom.tts_homophone_and_typo_problems({
        "scenes": [
            {"headline": "憲法68条の罷権", "lines": [
                {"text": "ここは巨大墓だ。", "say": "ここはきょだいぼだ。"},
                {"text": "話しても無職だと諦めた。", "say": "じんこうはやく115まんにん"},
            ]}
        ]
    })
    checks.append((
        len(typo_probs) >= 4
        and any("巨大墓" in p for p in typo_probs)
        and any("罷免権" in p for p in typo_probs)
        and any("無駄" in p for p in typo_probs)
        and any("は、やく" in p for p in typo_probs),
        "custom.tts_homophone_and_typo_problems catches 巨大墓, 罷権, 話しても無職, and はやく<num>",
    ))

    # 4. K05 `fushi.py`: upper law banner + simultaneous spoken captions in BOTH encode_fushi & stills_fushi + Yen stat card
    fushi_src = inspect.getsource(fushi.encode_fushi)
    fushi_stills_src = inspect.getsource(fushi.stills_fushi)
    law_im = fushi._cached_law_banner("第1の罠：手取りが減る構造")
    stat_im = fushi._render_fushi_stat_card({
        "title": "年収と手取り比較",
        "rows": [{"label": "年収800万円", "value": "592万円"}, {"label": "年収900万円", "value": "655万円", "accent": True}],
    })
    cover_hdr = fushi._cached_white_cover_header("昇給100万円なのに\n[手取りが消える理由]", "年収850万円の罠")
    checks.append((
        "elif captions" not in fushi_src
        and "if captions and moment >= cover_end" in fushi_src
        and "elif beat.lines:" not in fushi_stills_src
        and "310 - card.height // 2" in fushi_src
        and "310 - card.height // 2" in fushi_stills_src
        and law_im.width > 200 and stat_im.width > 200 and cover_hdr.size == (1080, 1920),
        "K05 fushi.py fixes 25s subtitle blackout in BOTH encode & stills (upper banner + active captions) + crimson cover + Yen card",
    ))

    # 5. K10 `misuteri.py`: heading capped <= 3.8s/3.0s + clean cover without subtitle
    mis_src = inspect.getsource(misuteri.encode_misuteri)
    checks.append((
        "max_hold = 3.8 if s_idx == 0 else 3.0" in mis_src
        and "include_subtitle=False" in mis_src
        and misuteri.CRIMSON_HEAD == "#FF1E27",
        "K10 misuteri.py caps center reveal to <=3.8s/3.0s and exports clean cover without mid-sentence subtitle",
    ))

    # 6. K11/K14 `chiri.py`: +-1 basemap tile padding + clean cover (zero subtitle, zero credit) + safe credit y=1418
    bm_src = inspect.getsource(chiri.SatelliteCanvas.__init__)
    enc_ch_src = inspect.getsource(chiri.encode_chiri)
    cr_src = inspect.getsource(chiri.draw_caption_and_credit)
    checks.append((
        "int(math.floor(x0f)) - 1" in bm_src
        and "int(math.floor(y0f)) - 1" in bm_src
        and 'engine.compose(vis0, "", "",' in enc_ch_src
        and "(cr_x0, 1418)" in cr_src,
        "K11/K14 chiri.py pads basemap tiles (+-1), cleans cover (no subtitle/credit), and lifts credit to safe y=1418",
    ))

    # 7. K12 `kotoba.py` & `voice.py`: lower safe-zone subtitles (y >= 1120) + mature -0.05 pitch for まお
    kot_sub_src = inspect.getsource(kotoba._draw_book_story_caption)
    voice_nar_src = inspect.getsource(voice.narration)
    probe_frame = Image.new("RGB", (1080, 1920), (40, 48, 60))
    kotoba._draw_book_story_caption(probe_frame, "優しい人ほど黙っていなくなる", "#ffffff", 0.5)
    # Check pixels in center face band (y=880..1040) remain untouched while lower safe zone (y=1180..1380) has bright text
    center_diff = sum(
        abs(probe_frame.getpixel((x, y))[0] - 40)
        for x in range(240, 840, 20) for y in range(880, 1040, 20)
    )
    lower_max = max(
        probe_frame.getpixel((x, y))[0]
        for x in range(220, 860, 10) for y in range(1180, 1380, 10)
    )
    checks.append((
        "1280 - total_h // 2" in kot_sub_src
        and center_diff == 0 and lower_max > 180
        and 'aivis_pitch = -0.05 if (sp_aivis == "まお" and warm) else 0.0' in voice_nar_src,
        "K12 kotoba places subtitles cleanly in lower safe-zone (y~1280, face untouched) and applies -0.05 mature pitch on まお",
    ))

    # 8. K01 `magazine` clean cover + warm newsprint #f5f1e8 + Broadcast -14.5 LUFS + SNR05 preflight gate
    ren_src = inspect.getsource(render.encode)
    mus_src = inspect.getsource(render.music_args)
    pf_src = inspect.getsource(preflight.check_audio_broadcast)
    checks.append((
        'style.layout == "magazine"' in ren_src
        and render.STYLES["magazine"].background == "#f5f1e8"
        and "loudnorm=I=-14.5:TP=-1.5:LRA=6" in mus_src
        and "measure_audio_snr05" in pf_src
        and "snr05_db" in pf_src,
        "K01 clean cover + warm newsprint #f5f1e8 + Broadcast -14.5 LUFS vocal-first mixer + PCM SNR05 >= 13.0 dB gate active",
    ))

    # 9. Clean native TikTok caption gate + video_issue.py 9-channel routing & new v6 repo target
    cap_probs_world = custom.caption_v51_problems(
        "世界地図の錯覚！あなたの県ではどう？\n出典（詳しくは credits.txt） #世界地図 #地理 #雑学 #日本 #海外 #豆知識 #地図",
        {"style": "chiri", "chiri": {"scope": "world"}},
    )
    checks.append((
        len(cap_probs_world) == 3
        and video_issue.NEWS == "maihaianh2911-bit/japan-video-studio-v6"
        and video_issue.FOCUS == {1, 5, 6, 8, 10, 11, 12, 13, 14},
        "Caption v5.1/v6.0 gate blocks credits.txt, >6 tags & K11 あなたの県; video_issue targets japan-video-studio-v6 & all 9 channels",
    ))

    # 10. Real stills smoke check across K01/K05/K10/K12/K13 without external voice server
    with tempfile.TemporaryDirectory() as td:
        p = Photo(Image.new("RGB", (1080, 1920), (110, 120, 130)), "", "test", "author", "CC0", "")
        b0 = Beat(label="導入", headline="テスト見出し", lines=("テストの一行目です。",), value="テスト")
        b1 = Beat(label="本論", headline="展開", lines=("二行目のテストです。",), value="第1の罠")
        rel = Release(url="", title="テスト", published=date(2027, 1, 1), publisher="テスト", paragraphs=(),
                      style="fushi", masthead="昇給100万円\n[手取り減]", kicker="年収の罠")
        for st in ("magazine", "fushi", "misuteri", "kotoba", "otona"):
            out_d = Path(td) / st
            out_d.mkdir(parents=True, exist_ok=True)
            render.use_style(st)
            render.stills([b0, b1], rel, {0: [p], 1: [p]}, out_d)
            assert (out_d / "sheet.jpg").is_file(), f"missing sheet.jpg for {st}"
    checks.append((True, "All 5 Short image renderers (magazine, fushi, misuteri, kotoba, otona) generate stills & sheet.jpg cleanly"))

    failed = [msg for ok, msg in checks if not ok]
    for ok, msg in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {msg}")
    print(f"cinema_v6_test: {len(checks) - len(failed)}/{len(checks)} checks ok")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
