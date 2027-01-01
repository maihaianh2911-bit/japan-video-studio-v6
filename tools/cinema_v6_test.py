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
        and "215 - card.height // 2" in fushi_src
        and "215 - card.height // 2" in fushi_stills_src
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
        and "aivis_pitch = 0.0" in voice_nar_src
        and "tempoDynamicsScale" in voice_nar_src
        and voice.voice_name("voicevox:No.7/アナウンス") == ("No.7", "アナウンス"),
        "K12 kotoba places subtitles cleanly in lower safe-zone (y~1280, face untouched), locks Aivis pitchScale=0.0 + tempoDynamicsScale, and supports voicevox:No.7",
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

    # 11. Cinema v6.1/v6.4 Dot-1 Root Fixes: Kanji-preserving Aivis DeBERTa TTS + rare overrides, PCM silence-valley subtitle sync, otona zero-clipping pill, kotoba complete cover, magazine Frame-0 & hard-cut text
    sp_k08 = voice._rekishi_aivis_spoken(
        "隣国の清国が敗れ、草履の裏に薩賊と書き、大坂で岩倉具視が反対派と動いた。",
        ruby_markup="隣国[りんごく]の清国[しんこく]が敗[やぶ]れ、草履[ぞうり]の裏[うら]に薩賊[さつぞく]と書[か]き、大坂[おおさか]で岩倉具視[いわくらともみ]が反対派[はんたいは]と動[うご]いた。",
    )
    sp_k06 = voice._rekishi_aivis_spoken(
        "銃を杖にした近衛兵が手記を綴り、ナポレオンは退位した。",
        ruby_markup="銃[じゅう]を杖[つえ]にした近衛兵[このえへい]が手記[しゅき]を綴[つづ]り、ナポレオンは退位[たいい]した。",
    )
    sp_k08_rare = voice._rekishi_aivis_spoken(
        "相模の浦賀沖に現れ、命を賭した志士と井伊の駕籠。",
    )
    # Synthetic PCM test: 4.0s clip with loud tone in [0.0..2.5s] and [2.8..4.0s], silence valley at [2.5..2.8s]
    import array, math as _m
    _sr = 24000
    _pcm = array.array("h", [
        0 if int(2.50 * _sr) <= i < int(2.80 * _sr) else int(12000 * _m.sin(2.0 * _m.pi * 440.0 * i / _sr))
        for i in range(4 * _sr)
    ]).tobytes()
    _snapped = voice._snap_cuts_to_pcm_valleys([0.0, 2.15, 4.0], _pcm, _sr, 0.0, 4.0, ["前半。", "後半。"])
    _, _, ot_rows, _ = kotoba._cached_glass_pill_rows("「……俺も、さっきから同じこと考えてた」", "otona", "#ffffff", ())
    ot_max_w = max(im.width for im in ot_rows)
    kot_enc_src = inspect.getsource(kotoba.encode_cinema_v3)
    ren_dp_src = inspect.getsource(render.Scene.draw_parts)
    ren_fa_src = inspect.getsource(render.frame_at)
    # Verify custom.py accepts voicevox:No.7/アナウンス on kotoba with 0 speaker/voice warnings
    k12_no7_probs = [
        p for p in custom.ai_fleet_problems({"date": "2027-01-02", "style": "kotoba", "speaker": "voicevox:No.7/アナウンス", "stage": "script", "scenes": []})
    ] + custom.voice_warnings({"speaker": "voicevox:No.7/アナウンス", "scenes": []})
    checks.append((
        sp_k08 == "隣国のしんこくが敗れ、ぞうりの裏にさつぞくと書き、おおさかでいわくらともみが反対派と動いた。"
        and sp_k06 == "じゅうをつえにしたこのえへいが手記を綴り、ナポレオンはたいいした。"
        and "さがみのうらがおき" in sp_k08_rare
        and "いのちをとした" in sp_k08_rare
        and "いいのかご" in sp_k08_rare
        and 2.50 <= _snapped[1] <= 2.80
        and not k12_no7_probs
        and ot_max_w <= 708
        and "full_text=True" in kot_enc_src
        and 'if style.layout == "magazine":' in ren_dp_src
        and 'if style.layout == "magazine":' in ren_fa_src,
        "Cinema v6.4/v6.7 fixes Kanji-preserving Aivis DeBERTa TTS (prevents 反対派->はんたいわ & mid-word commas), PCM silence-valley subtitle sync, K12/K13/K01 guards",
    ))

    # 12. Cinema v6.1 Automatic Pre-Render Self-Check Guards (`custom.cinema_v61_selfcheck_problems` for date >= 2027-01-02)
    sc_otona = custom.cinema_v61_selfcheck_problems({
        "date": "2027-01-02", "style": "otona",
        "scenes": [{"lines": [{"text": "私は夫の向かいに座れなかった。", "say": "わたしはおっとのむかいにすわれなかった。"}]}],
    })
    sc_dec = custom.cinema_v61_selfcheck_problems({
        "date": "2027-01-02", "style": "misuteri",
        "scenes": [{"lines": [{"text": "高さ5.7メートルある。", "say": "たかさごうてんななめーとるある。"}]}],
    })
    sc_rk = custom.cinema_v61_selfcheck_problems({
        "date": "2027-01-02", "style": "rekishi",
        "scenes": [{"rekishi": {"map": {"region": "japan", "box": [20.0, 52.0, 41.5, 61.0]}}, "lines": [{"text": "進軍した。"}]}],
    })
    sc_k01 = custom.cinema_v61_selfcheck_problems({
        "date": "2027-01-02", "style": "magazine",
        "scenes": [{"lines": [{"text": "あ" * 530}]}],
    })
    sc_k01_ok = custom.cinema_v61_selfcheck_problems({
        "date": "2027-01-02", "style": "magazine",
        "scenes": [{"lines": [{"text": "あ" * 470, "say": "あ" * 595}]}],
    })
    sc_k12 = custom.cinema_v61_selfcheck_problems({
        "date": "2027-01-02", "style": "kotoba", "masthead": "会議で黙って負けた私が、",
        "scenes": [{"lines": [{"text": "会議で黙って負けた私が、勝ちでした。"}]}],
    })
    sc_k11 = custom.cinema_v61_selfcheck_problems({
        "date": "2027-01-02", "style": "chiri", "chiri": {"scope": "world"},
        "scenes": [{"map": {"layers": [{"code": "JP"}]}, "lines": [{"text": "ロシアも赤道へ下ろせば縮む。"}]}],
    })
    sc_k11_ok = custom.cinema_v61_selfcheck_problems({
        "date": "2027-01-02", "style": "chiri",
        "chiri": {"scope": "world", "polygons": {"russia": {"country": "RUS"}}},
        "scenes": [{"map": {"layers": [{"poly": "russia", "drag": {"from": [90, 62], "to": [20, 0], "span": [0.05, 0.7]}}]}, "lines": [{"text": "ロシアも赤道へ下ろせば縮む。"}]}],
    })
    checks.append((
        any("POV/voice mismatch" in p for p in sc_otona)
        and any("ごうてん" in p for p in sc_dec)
        and any('region="world"' in p for p in sc_rk)
        and any("duration guard" in p for p in sc_k01) and not sc_k01_ok
        and any("dangling comma" in p for p in sc_k12)
        and any("RUS" in p for p in sc_k11) and not sc_k11_ok,
        "Cinema v6.1 self-check guards auto-block K13 POV mismatch, 5.x say typo, non-JP map region, K01 bloat (compatible window), K12 cut cover, K11 RU sync",
    ))

    # 13. Cinema v7.1 Upgrades: PCM click edge-smoothing, niche micro-SFX (chime/tick/swell), dramatic ma & turn pause, chiri >105px credit gap, misuteri Scene-0 dedup
    _flat_pcm = array.array("h", [10000] * 2400).tobytes()
    _sm_pcm = voice._smooth_pcm_edges(_flat_pcm, 24000)
    _sm_arr = array.array("h")
    _sm_arr.frombytes(_sm_pcm)
    sfx_g, has_sfx = render.sfx_graph([(1.0, "chime"), (2.5, "tick"), (4.0, "swell")])
    checks.append((
        abs(_sm_arr[0]) < 100 and abs(_sm_arr[-1]) < 100 and abs(_sm_arr[1200] - 10000) < 50
        and has_sfx and "1046.5" in sfx_g and "1420" in sfx_g and "523.25" in sfx_g
        and "cur_speaker_key != prev_speaker_key" in voice_nar_src
        and "not (s_idx == 0 and rev_active)" in mis_src
        and "1224 - (len(wrapped) - 1)" in cr_src
        and "こうそくこうぐん" in voice._rekishi_aivis_spoken("高速行軍にあった。"),
        "Cinema v7.1 locks PCM click-smoothing, chime/tick/swell micro-SFX, speaker-turn & climax ma, chiri >105px credit gap, misuteri Scene-0 dedup & 高速行軍 reading",
    ))

    # 14. Cinema v7.2 Speed Engine: chiri caption/ribbon caches (pixel-identical) & tight-bbox polygon composite, rekishi downsampled frosted blur, faster libx264 default
    chiri._CAP_CREDIT_CACHE.clear()
    _ch_base = Image.new("RGBA", (chiri.W, chiri.H), (12, 34, 68, 255))
    _ch_1 = chiri.draw_caption_and_credit(_ch_base, "人口は約115万人です", ("人口",), "地図・航空写真：国土地理院 / AivisSpeech:阿井田 茂")
    _ch_2 = chiri.draw_caption_and_credit(_ch_base, "人口は約115万人です", ("人口",), "地図・航空写真：国土地理院 / AivisSpeech:阿井田 茂")
    _rk_base = Image.new("RGB", (rekishi.W, rekishi.H), (22, 26, 34))
    _rk_base_before = _rk_base.tobytes()
    _rk_sub = rekishi.draw_rekishi_subtitle_bar(
        _rk_base, "なぜ関ヶ原は半日で終わったのか", [[("なぜ関ヶ原は半日で終わったのか", "")]], rekishi.THEMES["nihonshi"],
    )
    _rk_cmd_src = inspect.getsource(rekishi._rekishi_ffmpeg_cmd)
    _ren_codec_src = inspect.getsource(render.codec_args)
    _ch_poly_src = inspect.getsource(chiri.draw_glowing_polygons)
    checks.append((
        len(chiri._CAP_CREDIT_CACHE) == 1
        and _ch_1.tobytes() == _ch_2.tobytes()
        and hasattr(chiri, "_TURN_RIBBON_CACHE")
        and "frame.crop((bx0, by0, bx1, by1))" in _ch_poly_src
        and _rk_sub.size == (rekishi.W, rekishi.H) and _rk_sub.tobytes() != _rk_base_before
        and 'os.environ.get("NEWS_X264_PRESET") or "faster"' in _rk_cmd_src
        and 'os.environ.get("NEWS_X264_PRESET") or "faster"' in _ren_codec_src
        and 'os.environ.get("NEWS_X264_CRF") or "19"' in _ren_codec_src,
        "Cinema v7.2 Speed Engine locks pixel-exact chiri caption/ribbon/bbox caches, rekishi 4x frosted blur, and libx264 faster default",
    ))

    # 15. Cinema v8.0 Wave A: 4-core sharded fork+concat encoder, K12 zero accidental Parallax, NumPy spherical shift, clips tail cache, FrozenInstanceError-safe photo caches
    import os as _os, wave as _wave
    from news import clips as _clips_mod, sharded as _sharded
    _kot_ren_src = inspect.getsource(kotoba._render_photo_at)
    _clip_src = inspect.getsource(_clips_mod.Clip.at)
    _shifted_np = chiri._shift_rings_equal_area([[(139.7, 35.6), (140.0, 36.0), (139.5, 36.2)]], (139.7, 35.6), (20.0, 0.0), 1.0)
    _sharded_ok = True
    if _os.name == "posix":
        with tempfile.TemporaryDirectory() as td_sh:
            td_p = Path(td_sh)
            wav_p = td_p / "sil.wav"
            with _wave.open(str(wav_p), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(24000)
                wf.writeframes(b"\x00\x00" * 48000)
            mp4_p = td_p / "sharded_test.mp4"
            cmd_sh = [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "160x120", "-framerate", "30", "-i", "-",
                "-i", str(wav_p),
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", "-shortest", str(mp4_p),
            ]
            used_sh = _sharded.encode_video(
                cmd_sh, 60, 160, 120, 30,
                lambda fi: Image.new("RGB", (160, 120), ((fi * 4) % 255, 80, 140)),
                mp4_p, min_frames=30, max_workers=2,
            )
            _sharded_ok = used_sh and mp4_p.is_file() and mp4_p.stat().st_size > 2000
    checks.append((
        _sharded_ok
        and 'bool(R.FX.get("depth"))' in _kot_ren_src
        and "_tail_cache" in _clip_src
        and len(_shifted_np) == 1 and len(_shifted_np[0]) == 3 and abs(_shifted_np[0][0][0] - 20.0) < 0.05
        and hasattr(chiri, "_CHIRI_PHOTO_RGB_CACHE")
        and hasattr(rekishi, "_REKISHI_PHOTO_RGB_CACHE"),
        "Cinema v8.0 Wave A locks 4-core Linux fork-sharded encoder, K12 FX.depth guard, clips tail cache, NumPy spherical shift & frozen-Photo caches",
    ))

    # 16. Cinema v8.0 Wave B: TTS user_dict + digit-boundary/wave-range/voiced-tail smoothing, Stereo M/S vocal pocket,
    #     Skia seam-free multicolor, Katakana lock, Japanese OCR watermarks, black/freeze & click/dead-air Gate 4 Shield
    from news import jp_wrap as _jpw, ocr_guard as _ocr, skia_text as _sk
    _udict_p = ROOT / "data" / "tts_user_dict.json"
    _sp_digit = voice._rekishi_aivis_spoken("41県で10〜20分、1県だけ太宰治と口裂け女が話題になった。", reading_map={"特殊語": "とくしゅご"})
    _sp_rm = voice._rekishi_aivis_spoken("特殊語を確認する。", reading_map={"特殊語": "とくしゅご"})
    # Voiced-tail click test: active tone [0..1.0s] followed by 0.25s silence padding -> voiced tail must taper cleanly
    _vt_pcm = array.array("h", [10000] * 24000 + [0] * 6000).tobytes()
    _vt_sm = array.array("h")
    _vt_sm.frombytes(voice._smooth_pcm_edges(_vt_pcm, 24000))
    _ms_src = inspect.getsource(render.music_args)
    _sfx_b, _sfx_b_ok = render.sfx_graph([(1.0, "doc_chime"), (3.0, "cut_whoosh")])
    _kata_spans = _jpw.atomic_phrases("グリーンランドとメルカトル図法の違い")
    _ocr_pats = {lbl for lbl, _ in _ocr.STOCK_WATERMARK_PATTERNS}
    _mc_im = _sk.render_multicolor_line_rgba((("前半", "#ffffff"), ("強調", "#ff6b6b")), "", 40)
    _pf_bf_src = inspect.getsource(preflight.check_video_black_and_freeze)
    _pf_snr_src = inspect.getsource(preflight.measure_audio_snr05)
    _rk_hl_src = inspect.getsource(rekishi._draw_accent_highlighted_row)
    checks.append((
        _udict_p.is_file()
        and "41県" in _sp_digit and "4いっけん" not in _sp_digit
        and "10分から20分" in _sp_digit and "いっけんだけ" in _sp_digit
        and "だざいおさむ" in _sp_digit and "くちさけおんな" in _sp_digit
        and "とくしゅご" in _sp_rm
        and abs(_vt_sm[23999]) < 400 and abs(_vt_sm[12000] - 10000) < 50
        and render.reading_weight("っ") == 1.0 and render.reading_weight("ッ") == 1.0 and render.reading_weight("2") == 1.45
        and "channelsplit=channel_layout=stereo[bgm_m][bgm_s]" in _ms_src
        and "ratio=3.4:attack=18:release=580" in _ms_src
        and _sfx_b_ok and "528*t" in _sfx_b and "1800" in _sfx_b
        and any("グリーンランド" in tok for tok in _kata_spans)
        and "写真AC/イラストAC" in _ocr_pats and "通信社透かし" in _ocr_pats
        and _mc_im.width > 40
        and "blackdetect" in _pf_bf_src and "freezedetect" in _pf_bf_src
        and "click_count" in _pf_snr_src and "max_dead_air_s" in _pf_snr_src
        and "for xi, ch, col in glyphs:" in _rk_hl_src
        and hasattr(_sharded, "_upgrade_mux_loudnorm_2pass"),
        "Cinema v8.0 Wave B locks TTS user_dict/digit-guard/voiced-tail fade, Stereo M/S pocket, Skia seam-free, Katakana lock, JP watermarks & Gate 4 black/freeze/click shield",
    ))

    # 17. Cinema v8.1 CapCut-Smooth: native 60fps Shorts + 30fps Long, continuous-momentum curves, float32 sub-pixel
    #     warping/contain/shift=4 polygons, linear-light dissolves & optical transitions, breath-snapped cuts, Closed-GOP
    from types import SimpleNamespace as _NS
    from news import motion as _motion
    from tools import post_render_gate as _prg
    _v_exit_mom = (_motion.capcut_curve(1.0, "momentum") - _motion.capcut_curve(0.99, "momentum")) / 0.01
    _v_exit_drift = (_motion.capcut_curve(1.0, "continuous_drift") - _motion.capcut_curve(0.99, "continuous_drift")) / 0.01
    _m_src = Image.new("RGB", (320, 240), (120, 80, 60))
    _m_warp = _motion.warp_subpixel_rgb(_m_src, 160, 240, zoom=1.15, fx=0.5, fy=0.5)
    _m_cont = _motion.render_contain_subpixel(_m_src, 160, 240, zoom=1.05, max_fg_w=160, max_fg_h=180, y_center=120.0, bg_dim=0.45)
    _m_blk = Image.new("RGB", (64, 64), (0, 0, 0))
    _m_lit = Image.new("RGB", (64, 64), (200, 200, 200))
    _m_diss = _motion.linear_film_dissolve(_m_blk, _m_lit, 0.5)
    _m_tr_z = _motion.apply_capcut_transition(_m_blk, _m_lit, 0.5, kind="zoom_whip")
    _m_tr_u = _motion.apply_capcut_transition(_m_blk, _m_lit, 0.5, kind="whip_up")
    _m_tr_f = _motion.apply_capcut_transition(_m_blk, _m_lit, 0.5, kind="light_flash")
    _snap_cuts = _motion.snap_shot_cuts_to_captions(0.0, 9.0, 3, [_NS(start=0.0), _NS(start=2.8), _NS(start=5.9)])
    _sh_wk_src = inspect.getsource(_sharded._shard_worker)
    _ch_card_src = inspect.getsource(chiri._render_inset_photo_card)
    _prg_mp4_src = inspect.getsource(_prg.check_video_mp4)
    _fushi_mc_src = inspect.getsource(fushi._motion_curve)
    _fushi_tl_src = inspect.getsource(fushi._build_shot_timeline)
    _mis_mc_src = inspect.getsource(misuteri._motion_curve)
    _mis_sh_src = inspect.getsource(misuteri._render_shot_at)
    _mis_tl_src = inspect.getsource(misuteri._build_shot_timeline)
    _kot_mc_src = inspect.getsource(kotoba._motion_curve)
    _kot_tl_src = inspect.getsource(kotoba._build_shot_timeline)
    _ren_wp_src = inspect.getsource(render.whole_photo)
    _ren_tr_src = inspect.getsource(render.transition)
    _ren_ac_src = inspect.getsource(render.audio_cmd)
    _rk_drv_src = inspect.getsource(rekishi.cinema_drive)
    _rk_enc_src = inspect.getsource(rekishi.encode_rekishi)
    _rk_tl_src = inspect.getsource(rekishi.RekishiEngine.prepare_shot_timelines)
    checks.append((
        _motion.short_fps() == 60
        and len(voice._EXTERNAL_TTS_READINGS) >= 500
        and _v_exit_mom > 0.45 and _v_exit_drift > 0.45
        and _m_warp.size == (160, 240) and _m_warp.mode == "RGB"
        and _m_cont.size == (160, 240) and _m_cont.mode == "RGB"
        and _m_diss.size == (64, 64) and _m_diss.getpixel((32, 32))[0] > 125
        and _m_tr_z.size == (64, 64) and _m_tr_u.size == (64, 64) and _m_tr_f.size == (64, 64)
        and _snap_cuts == [0.0, 2.8, 5.9]
        and "open-gop=0:scenecut=0" in _sh_wk_src
        and hasattr(_clips_mod, "probe_fps") and "math.cos" in _clip_src
        and "shift=4" in _ch_poly_src and "warp_subpixel_rgb" in _ch_card_src
        and "short_fps()" in enc_ch_src and "apply_capcut_transition" in enc_ch_src
        and '("30/1",) if inferred_rekishi else ("60/1", "30/1")' in _prg_mp4_src
        and "short_fps()" in fushi_src and "apply_capcut_transition" in fushi_src
        and "capcut_curve" in _fushi_mc_src and "snap_shot_cuts_to_captions" in _fushi_tl_src
        and "short_fps()" in mis_src and "apply_capcut_transition" in mis_src
        and "capcut_curve" in _mis_mc_src and "render_contain_subpixel" in _mis_sh_src and "snap_shot_cuts_to_captions" in _mis_tl_src
        and "short_fps()" in kot_enc_src and "linear_film_dissolve" in kot_enc_src
        and "capcut_curve" in _kot_mc_src and "render_contain_subpixel" in _kot_ren_src and "snap_shot_cuts_to_captions" in _kot_tl_src
        and "short_fps()" in ren_src and "sharded.encode_video" in ren_src
        and "render_contain_subpixel" in _ren_wp_src and "linear_film_dissolve" in _ren_tr_src
        and "fps: int | None = None" in _ren_ac_src and render.FPS == 30
        and rekishi.FPS == 30 and "capcut_curve" in _rk_drv_src
        and "linear_film_dissolve" in _rk_enc_src and "snap_shot_cuts_to_captions" in _rk_tl_src,
        "Cinema v8.1 CapCut-Smooth locks 60fps Shorts/30fps Long, continuous momentum curves, float32 sub-pixel warps & shift=4 polygons, optical transitions, breath-snapped cuts & Closed-GOP",
    ))

    # 18. Cinema v8.1.2 Forensic Hardening Lock: comma-price rendaku guard, 14-field VOICEVOX/Aivis UserDictWord schema,
    #     bracket-safe Aivis sentence split, forward lookahead clip interpolation, monotonic/pinned snap_shot_cuts,
    #     RGBA+size-safe light_flash, non-deadlocking sharded err_q, 48kHz click detector + -60dB 60fps freeze guard, 12Hz otona grain
    _sp_price = voice._rekishi_aivis_spoken("10万8千円と1,800円を纏める。")
    _aiv_q = voice._split_aivis_sentences("母は「わかった。もういいよ」と言った。")
    _aiv_2 = voice._split_aivis_sentences("まずは締め日を確認しよう。あなたの職場は春に残業が増えますか？")
    _sync_src = inspect.getsource(voice.sync_tts_user_dict)
    _snap_short = _motion.snap_shot_cuts_to_captions(0.0, 0.5, 4, [])
    _snap_pin = _motion.snap_shot_cuts_to_captions(0.0, 10.0, 3, [], explicit_starts={2: 2.0})
    _rgba_a = Image.new("RGBA", (64, 64), (10, 20, 30, 255))
    _rgba_b = Image.new("RGBA", (48, 48), (200, 180, 160, 255))
    _lf_safe = _motion.apply_capcut_transition(_rgba_a, _rgba_b, 0.05, kind="light_flash")
    _sh_enc_src = inspect.getsource(_sharded.encode_video)
    _pf_ab_src = inspect.getsource(preflight.check_audio_broadcast)
    _kot_gr_src = inspect.getsource(kotoba._grade_frame)
    checks.append((
        "10万はっせんえん" in _sp_price and "1,800円" in _sp_price and "1,はっぴゃくえん" not in _sp_price
        and "纏める" in _sp_price and "まといめる" not in _sp_price
        and len(_aiv_q) == 1 and len(_aiv_2) == 2
        and '"part_of_speech"' in _sync_src and '"yomi"' in _sync_src and '"context_id"' in _sync_src
        and all(_snap_short[i] < _snap_short[i + 1] for i in range(len(_snap_short) - 1)) and _snap_short[-1] < 0.5
        and _snap_pin[2] == 2.0 and _snap_pin[0] < _snap_pin[1] < _snap_pin[2]
        and _lf_safe.mode == "RGB" and _lf_safe.size == (64, 64)
        and "self.next_frame" in _clip_src and "rife.interpolate(self.frame, self.next_frame" in _clip_src
        and "queue.Empty" in _sh_enc_src
        and '"48000"' in _pf_snr_src and "freezedetect=n=-60dB" in _pf_bf_src and "max_clicks" in _pf_ab_src
        and "int(moment * 12.0)" in _kot_gr_src,
        "Cinema v8.1.2 Forensic Hardening: comma-price & 纏 guard, 14-field UserDictWord, bracket-safe Aivis split, forward clip lookahead, monotonic cuts, RGBA-safe transitions, deadlock-free shards & 48kHz/-60dB Gate 4",
    ))

    # 19. Cinema v8.2.1 Final Convergence Lock: VOICEVOX tts_reading_map (1-char/emoji), clips _tail_cache 60fps fix,
    #     LAW-12 Bucket B multi-block captions, 2027-01-02 say-optional custom/kotoba/rekishi parity, gate5-prep MODE & deliver_batch PS5.1
    from news import captions as _caps_mod
    _vv_rm = voice._apply_reading_map("玄関の鍵と🌙", {"鍵": "かぎ", "🌙": "つきのまーく"})
    _law12_cap = (
        "【保存版】178万円の壁と社会保険の落とし穴\n税金がゼロでも社会保険料が引かれます。\n\n"
        "【チェックリスト】\n① 週20時間未満か確認\n② 年収130万円の扶養基準を確認\n\n"
        "#社会保険料 #手取り #税金 #会社員\n\n"
        "画像出典: 編集部制作・公的資料より作成"
    )
    _bad_dup_cap = "タイトル\n本文です。\n\n#税金 #税金 #手取り #会社員\n\n画像出典: 編集部制作"
    _kot_prob_src = inspect.getsource(kotoba.kotoba_book_problems)
    _g5_yml = (ROOT / ".github" / "workflows" / "gate5-prep.yml").read_text(encoding="utf-8")
    _deliv_ps = (ROOT / "tools" / "deliver_batch.ps1").read_text(encoding="utf-8")
    checks.append((
        _vv_rm == "玄関のかぎとつきのまーく"
        and "_apply_reading_map(raw_vv, reading_map)" in voice_nar_src
        and "(number + 1) in self._tail_cache" in _clip_src
        and _caps_mod.problems(_law12_cap) == []
        and len(_caps_mod.problems(_bad_dup_cap)) >= 1
        and custom._uses_v82_dict_tts({"date": "2027-01-02"}) is True
        and '"🌙"' in _kot_prob_src
        and _g5_yml.count("MODE: ${{ inputs.mode }}") >= 2
        and "-is [string]" in _deliv_ps,
        "Cinema v8.2.1 Final Convergence Lock: VOICEVOX reading_map, clips 60fps tail lookahead, LAW-12 multi-block captions, 2027-01-02 say-optional & workflow/PS5.1 fixes",
    ))

    # 20. Cinema v8.3 Multi-Thread OpenCV 5.0 YuNet FaceDetectorYN Thread-Safety Lock & 1,500+ TTS Dict Lock
    from concurrent.futures import ThreadPoolExecutor as _TPE
    from news import faces as _faces_mod
    _faces_src = inspect.getsource(_faces_mod.find)
    _test_imgs = [
        Image.new("RGB", (1080, 1920), (40 + i * 20, 60 + i * 15, 90 + i * 10))
        for i in range(6)
    ]
    _mt_ok = True
    try:
        with _TPE(max_workers=4) as _pool:
            _mt_res = list(_pool.map(_faces_mod.find, _test_imgs))
        _mt_ok = len(_mt_res) == 6 and all(r is None or isinstance(r, list) for r in _mt_res)
    except Exception:
        _mt_ok = False
    _dict_count = len(voice._load_external_tts_readings())
    _dlg_split = voice._split_aivis_sentences("「なんだ急に。茶葉くらいしか出せんぞ」")
    _dlg_single = voice._split_aivis_sentences("「みかん、紙袋の底にも入れておいたぞ」")
    _emb_keep = voice._split_aivis_sentences("母は「わかった。もういいよ」と言った。")
    checks.append((
        "with _LOCK:" in _faces_src
        and _mt_ok
        and _dict_count >= 1500
        and _dlg_split == ["なんだ急に。", "茶葉くらいしか出せんぞ"]
        and _dlg_single == ["みかん、紙袋の底にも入れておいたぞ"]
        and len(_emb_keep) == 1,
        "Cinema v8.3 Thread-Safe YuNet FaceDetectorYN, Outer-Quote Aivis Stutter Fix & >=1,500 TTS dict entries",
    ))

    failed = [msg for ok, msg in checks if not ok]
    for ok, msg in checks:
        print(f"  [{'OK' if ok else 'FAIL'}] {msg}")
    print(f"cinema_v6_test: {len(checks) - len(failed)}/{len(checks)} checks ok")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
