# 🗼 QUY TRÌNH CHUẨN CHO 9 KÊNH TỰ XÂY (`CINEMA v8.1.1 + TOKYO STUDIO v8.2`)

> [!IMPORTANT]
> **NÂNG CẤP TOÀN DIỆN `CINEMA v8.1.1 + TOKYO STUDIO v8.2` (Mượt Chuẩn CapCut 60fps + 1.100+ Từ Điển TTS + Bộ Não Kịch Bản `Method D+` Xương Cứng/Hồn Mềm + Kho 90 Đề Tài + Visual Prompt Bible + Growth/SEO Nhật):**
> - Giữ nguyên kiến trúc **9 Kênh Content Tự Xây (`7 Short 9:16 @ 60fps` + `2 Long 16:9 @ 30fps`)** + **100% Cloud-First** (GitHub Actions `ubuntu-24.04` 4 nhân lo 100% render/CI \$0 + Antigravity chạy thẳng Hội đồng Đa phương thức AI \$0 phí API ngoài).
> - **10 Nâng Cấp Thực Chiến `v8.0 → v8.2` đã khóa cứng bằng bộ test tự động (`cinema_v6_test` + `tokyo_studio_test`) và kiểm chứng thực tế trên bản render 25s 60fps (`Run #53133786408`, 81s, 0 lỗi Gate 4):**
>   1. **Cinema v8.1 CapCut-Smooth Engine (`news/motion.py` + 6 Renderers):** Nâng mượt **60fps native** trên cả 7 kênh Short 9:16 (giữ **30fps** điện ảnh trên 2 kênh Long 16:9 `rekishi`), đường cong tốc độ `capcut_curve` vận tốc thoát khác 0 (triệt tiêu giật dừng trước mỗi lát cắt), 100% biến đổi ảnh `float32` sub-pixel (`warp_subpixel_rgb`, `render_contain_subpixel`) + đa giác bản đồ OpenCV `shift=4` (`1/16 px`), chuyển cảnh quang học linear-light (`zoom_whip`, `whip_pan`, `film_dissolve`), cắt cảnh khớp nhịp thở phụ đề (`snap_shot_cuts_to_captions`), nội suy clip nguồn nguyên gốc (`probe_fps` + xoay vòng cosine), và **Closed-GOP** (`open-gop=0:scenecut=0`) ở bộ tách 4 nhân `news/sharded.py`.
>   2. **4-Core Sharded Parallel Encoder (`news/sharded.py`) + Diệt 190 GB Memcpy:** Chia đều render khung hình ra 4 tiến trình `fork()` CoW song song trên runner 4 nhân (kể cả `magazine` K01) + ghép không mất chất lượng `ffmpeg -f concat -c copy`; sửa bug K12 vô tình nạp ONNX `Parallax`; hạt phim 35mm + nhịp thở máy quay K13 `otona`; vector hóa NumPy bản đồ cầu + `cv2.LINE_AA` + bóng đổ độ cao K11/K14 `chiri.py`; chuẩn hóa tương phản địa hình `percentile(2,98)` K06/K08.
>   3. **CI Cache & Storage Chống Phình Kho (`4.53 GB → ~640 MB`):** Cache FFmpeg tĩnh + Noto CJK độc lập (`~2s`), tách cache AivisSpeech theo từng giọng kênh (`~200 MB`), chỉ tải ONNX khi `depth=yes`, bỏ double-publish `find/` cho kênh `file:`, dọn `renders` tự động **hằng ngày** (`keep_days=5`) và lưu gương MP4 lên **GitHub Releases `batch-<YYYY-MM-DD>`**.
>   4. **Zero-Misread Japanese TTS `1.100+` Từ (`data/tts_user_dict.json` + `news/voice.py`):** Mở rộng từ điển phát âm chuẩn NHK/MHLW/GSI lên **hơn 1.100 thuật ngữ** nạp thẳng `/import_user_dict`, khóa ranh giới chữ Hán 2 ký tự chống đè cụm từ, hỗ trợ `tts_reading_map` riêng từng bài, **tách câu đơn nguyên tử cho AivisSpeech chống lặp tiếng**, **chạy tuần tự 1 luồng mặc định cho AivisSpeech**, khóa `pitchScale=0.0` + `tempoDynamicsScale` dịu (`0.96–1.06`), bảo vệ biến âm số đếm (`8千円→はっせんえん`, `3千円→さんぜんえん`, `800円/600円/300円`), sửa tách số `41県` & khoảng `10〜20分`, làm mượt cuối âm hữu thanh diệt 100% click/pop, căn phụ đề DP theo thung lũng im lặng PCM.
>   5. **Mastering Âm Thanh Broadcast Stereo Mid-Side + 2-Pass Linear `-14.5 LUFS`:** Giữ trọn không gian Stereo BGM (chỉ khoét Mid `1.2/2.8 kHz` làm hốc giọng), EQ theo giới tính + `de-ess`, sidechain `間` (`3.4:1, 18ms/580ms`), chuẩn hóa 2-pass `linear=true` trong `sharded.py`, tách chuông chuyển chương `doc_chime` & `cut_whoosh` sang `[sfx_bus]` độc lập.
>   6. **Khiên Toán Học Gate 4 (`post_render_gate.py` + `tiktok_preflight.py` + `ocr_guard.py`):** Quét `blackdetect` + `freezedetect` 1 pass, xác thực `60/1 fps` Short & `30/1 fps` Long, **bộ bắt click/pop siêu âm `48 kHz`** (không bắt nhầm phụ âm gió tiếng Nhật `さ/し/つ/き`) + `max_dead_air_s` thống nhất giữa Gate 4 & Gate 5, khóa độ phủ SRT & vùng giao diện mép phải TikTok, quét watermark tiếng Nhật (`写真AC`, `アマナ`, `時事通信`, `無断転載禁止`).
>   7. **Bộ Não Kịch Bản v8.2 `Method D+` ("Xương Cứng – Hồn Mềm" — Đã kiểm chứng mù `8.58/10` vs Luật cứng `4.15` & Tự do `6.95`):** Chọn ngay đợt 9 bài không trùng từ kho **90 đề tài xác minh web** (`topic_radar.py --from-bank`); **Phase 0.5** cắt may lối kể & nhịp thở riêng cho từng đề tài (9 phong cách mở, **cấm chép nguyên văn `topic_brief`**); `script_lint.py` chặn lỗi ký tự/sáo rỗng/khung liệt kê `"理由は大きく3つあります"`/bẫy TTS/rò đuôi CTA công nghiệp trên `K01, K06, K08, K12, K13`; đấu trường `4W×5J` + **mài đọc thành tiếng (`音読リライト`)** + đấu mù Anti-`LAW-12` + biên dịch thẳng `compile_story.py`.
>   8. **Visual Prompt Bible 9 Kênh (`data/visual_prompt_bible.json` + `tools/visual_prompt_kit.py`):** Khóa công thức ánh sáng/chất liệu/Safe Zone/Character Consistency Sheet/Negative Shield (kể cả luật cú máy giấu miệng Ozu/Kore-eda trên K13 & chống sai niên đại K10), tự động bơm quy tắc kiểm ảnh thẳng vào **Gate 3** Đạo diễn & `stills-gate.yml` 4 luồng Cloud.
>   9. **Gate 5 v8.0 Two-Tier Director Triage + Full-Res Audit:** Mặc định `--tier triage` + `--panel-mode full` (9 Đạo diễn lọc Tầng 1 trước), Long 16:9 `FPS=0.5 / MediaResolution='medium'`, bơm `stills_sheet.jpg` độ phân giải cao cả 9 kênh, tách `fatal_flaws (minItems=0)` vs `polish_suggestions`.
>   10. **Growth, SEO Nhật & Vòng Lặp Tự Học 48h (`data/growth_seo_playbook.json` + `tools/growth_kit.py` + Gate 6):** Kiểm chuẩn SEO caption & 4–5 hashtag phân tầng (chặn `#fyp/#おすすめ`), sinh **bình luận ghim 2 phút đầu**, xuất lịch đăng chuẩn giờ **JST & giờ Việt Nam (ICT = JST - 2h)** cho cả 9 kênh, tạo biểu mẫu `truth_48h.json` & chẩn đoán tự động điểm nghẽn KPI (`HOOK_DROP / MID_DRAG / NO_COMMENT_CTA / AUDIO_SUPPRESSION`) nối thẳng vào Gate 6 Empirical-Bayes đối xứng `[-1.5, +1.5]` + Cohen's $\kappa$.

---

## 1. Bản Đồ 9 Kênh Tự Xây (1 Kênh = 1 Studio Riêng = 45 Tác Tử Nhật)

| Nhóm | Mã kênh | Style Engine | Thời lượng chuẩn | Đạo diễn chuyên ngành (`9`) |
| :---: | :---: | :--- | :---: | :--- |
| **Short 9:16** | **K01** | `magazine` (Hoàng thất & Chính trị gia Nhật `1860s–2020s`, 100% ảnh thật, Skia Mincho) | `60–74s` | 黒田誠 (`director_k01_kuroda`) |
| **Short 9:16** | **K05** | `fushi` (Kinh tế thực chiến, Thuế & BHXH Nhật, bảng Yên) | `60–74s` | 森下亮 (`director_k05_morishita`) |
| **Short 9:16** | **K10** | `misuteri` (Bí ẩn Lịch sử, Cấm địa & Cổ vật Nhật, sương mù tách lớp nhẹ) | `60–74s` | 神谷怜 (`director_k10_kamiya`) |
| **Short 9:16** | **K11** | `chiri` (`scope: "world"`, Bản đồ Thế giới `LINE_AA` + 250 quốc kỳ + bóng độ cao) | `60–74s` | 早川駿 (`director_k11_hayakawa`) |
| **Short 9:16** | **K12** | `kotoba` (Anime màu nước Tâm lý chữa lành, `voicevox:No.7` hoặc `aivis:まお` `pitchScale=0.0`) | `60–74s (mục tiêu 60–69s)` | 白石彩乃 (`director_k12_shiraishi`) |
| **Short 9:16** | **K13** | `otona` (Điện ảnh 35mm hạt phim Kodak Portra + 2 giọng + vạch màu phân vai) | `60–74s` | 藤本健太 (`director_k13_fujimoto`) |
| **Short 9:16** | **K14** | `chiri` (`scope: "japan"`, Bản đồ 47 tỉnh Nhật `LINE_AA` + mặt cắt) | `60–74s` | 吉村拓海 (`director_k14_yoshimura`) |
| **Long 16:9** | **K08** | `rekishi` (`nihonshi`, Tài liệu 8 phút Lịch sử Nhật + bìa `9:16` + chuông `[sfx_bus]`) | `6–8.5 phút` | 西村正樹 (`director_k08_nishimura`) |
| **Long 16:9** | **K06** | `rekishi` (`sekaishi`, Tài liệu 8 phút Lịch sử Thế giới + 3D địa hình `percentile(2,98)`) | `6–8.5 phút` | 高柳悠人 (`director_k06_takayanagi`) |

---

## 2. Đường Ray 6 Cổng Khép Kín v8.0 (Mỗi Đợt 9 Video)

| Cổng | Tên Cổng | Công cụ thực thi | Giới hạn nhẹ RAM/CPU | Tiêu chuẩn qua cổng (`PASS`) |
| :---: | :--- | :--- | :---: | :--- |
| **Gate 1** | **Radar Đề Tài & Chống Trùng** | `python tools/topic_radar.py --candidates raw.json --out topics.json` | Text thuần (`0%` RAM video) | `0%` trùng `DA-LAM.md` / `stories/*.json` (`similarity < 0.42`) |
| **Gate 2** | **Xưởng Kịch Bản v8.0 (`4W × 5J` + Swap Rotation + Anti-`LAW-12` Duel)** | `jp_panel_kit.py prepare-tournament --mode v8 --topics topics.json --out tournament_spec.json` $\rightarrow$ `run_workflow` với [`tools/script_tournament_workflow.py`](../tools/script_tournament_workflow.py) $\rightarrow$ `python tools/compile_story.py` | `max_concurrent=9`, `resume=True` | Short `>= 7.5` (`AI <= 3.5`), Long `>= 7.8` (`AI <= 3.0`), 4/4 khóa nhị phân PASS, qua đấu mù Anti-`LAW-12`; rớt 2 vòng $\rightarrow$ `SWAP_TOPIC_TO_GATE_1` |
| **Gate 3** | **Soi Ảnh + Pre-Render Stills Gate (4 luồng Cloud)** | Push 9 `stories/<slug>.json` $\rightarrow$ chạy [`.github/workflows/stills-gate.yml`](../.github/workflows/stills-gate.yml) (tự sync ảnh `file:`, kiểm 100% `validate + post_render_gate --pre-render`, xuất `sheet.jpg`) $\rightarrow$ Gate 3 Đạo diễn (kèm Sổ Bẫy) | **100% Cloud (~45s)** + `max_concurrent=2` | `0` lỗi validator/caption/OCR watermark, `must_regenerate_before_render = false` **trước khi render MP4** |
| **Gate 4** | **Render 4-Core Sharded + Stereo M/S 2-Pass + Khiên Toán Học** | Push commit `stage: "render"` $\rightarrow$ [`news-video.yml`](../.github/workflows/news-video.yml) (9 job song song, mỗi job 4 nhân sharded + cache TTS 2 luồng + mirror MP4 lên GitHub Release) + [`post_render_gate.py`](../tools/post_render_gate.py) | **100% Cloud GitHub Actions** (`0%` CPU máy) | `-17.5..-12.0 LUFS` (`linear=true`), `TP <= -0.5 dBTP`, `SNR05 >= 13.0 dB`, `clicks < 12`, `dead_air <= 3.2s`, `0` black/freeze gap, Short `<= 74.5s`, `0` tràn mép phải TikTok |
| **Gate 5** | **Two-Tier Director Triage + Hội Đồng Full 45 Tác Tử + Bảng Duyệt 60s** | `gate5-prep.yml` (`mode=prepare`, `panel_mode=full`) $\rightarrow$ `run_workflow` với [`tools/tokyo_studio_workflow.py`](../tools/tokyo_studio_workflow.py) (`tier="triage"`: Tầng 1 9 Đạo diễn trước $\rightarrow$ Tầng 2 4 Khán giả chỉ chạy cho kênh đạt ngưỡng; Long `FPS=0.5/medium`, `stills_sheet.jpg` cả 9 kênh) $\rightarrow$ `aggregate` + `side_by_side_qc.py` $\rightarrow$ [`tools/deliver_batch.ps1`](../tools/deliver_batch.ps1) | **`max_concurrent=2` (Short)**, **`long_max_concurrent=1` (Long 16:9)**, `resume=True` | Short: `Median >= 7.8`, `Dir >= 7.5`, `3s >= 75%`, `Watch >= 18s`, `Save/Cmt >= 40%`, `0` cờ đỏ.<br>Long 16:9: `Median >= 8.0`, `Dir >= 7.8`, `15s >= 75%`, `Watch >= 120s`, `Save/Cmt >= 45%`, phủ kín `0:00 → hết video` + `cover_9x16.png`, `0` cờ đỏ. |
| **Gate 6** | **Tự Học Đối Xứng 48 Giờ + Cohen's $\kappa$** | Chủ kênh gửi ảnh số liệu 48h $\rightarrow$ `jp_panel_kit.py score-backtest --update-memory` | Nhẹ tức thì | Hiệu chuẩn đối xứng `[-1.5, +1.5]` (Empirical-Bayes), đo Cohen's $\kappa$, tự động giữ nóng `CALIBRATION-MEMORY.json <= 15 KB` |

---

## 3. Bộ Lệnh Chuẩn Vận Hành v8.1

```powershell
# Kiểm tra khóa toàn vẹn hệ thống trước mọi lần push (100% PASS: cinema_v6_test 17/17 + tokyo_studio_test 44/44):
python tools/cinema_v6_test.py
python tools/tokyo_studio_test.py

# Gate 1 — Bốc ngay 9 đề tài sạch từ Kho 90 Đề Tài Viral (hoặc lọc danh sách mới chống trùng DA-LAM.md):
python tools/topic_radar.py --from-bank data/viral_topic_bank.json --pick-batch 1 --out topics.json

# Gate 2 — Đóng gói Giải đấu Kịch bản v8.1 (Phase 0.5 Cắt May Riêng + 4W×5J + script_lint + Anti-LAW-12 Duel) & Biên dịch 9 JSON:
python tools/jp_panel_kit.py prepare-tournament --mode v8 --topics topics.json --out tournament_spec.json
# -> Chạy run_workflow với tools/script_tournament_workflow.py (max_concurrent=9, resume=True)
python tools/compile_story.py --tournament tournament_out.json --date 2027-01-02 --out-dir .
python tools/script_lint.py --story stories/<slug>.json

# Gate 3 — Biên dịch Prompt Ảnh AI 9 kênh (Character Sheet + Safe Zone) & Soi ảnh trước khi bấm render Cloud:
python tools/visual_prompt_kit.py compile-story --story stories/<slug>.json --out shotlist.json
python tools/jp_panel_kit.py prepare-image-qc --items image_qc_items.json --out image_qc_spec.json
# -> Chạy run_workflow với tools/image_qc_workflow.py (max_concurrent=2, resume=True)

# Gate 5 — Two-Tier Director Triage (mặc định tier="triage", panel_mode="full" 45 tác tử):
python tools/jp_panel_kit.py prepare-blind-jobs --packets-dir <dir>/packets --out <dir>/blind_jobs.json --panel-mode full --use-calibration-notes
# -> Chạy run_workflow với tools/tokyo_studio_workflow.py (tier="triage", max_concurrent=2, long_max_concurrent=1)
python tools/jp_panel_kit.py aggregate --verdicts <dir>/verdicts.json --out <dir>/report.json
python tools/side_by_side_qc.py --packets-dir <dir>/packets --report <dir>/report.json --out <dir>/qc_board.png

# Giao 9 MP4 hoàn thiện kèm caption + hashtag sẵn trong tên file thẳng vào Downloads + Xuất Lịch Đăng JST/VN & Comment Ghim:
powershell -ExecutionPolicy Bypass -File tools/deliver_batch.ps1 -DatePrefix 2027-01-02 -BatchName dot2
python tools/growth_kit.py schedule --date 2027-01-02 --out publish_schedule.md

# Gate 6 — Tạo mẫu truth_48h.json, Chẩn đoán KPI 48h & Nạp số liệu thật vào bộ nhớ tự học v8.1:
python tools/growth_kit.py intake-template --batch batch_2 --date 2027-01-04 --out truth_48h.json
python tools/growth_kit.py diagnose --truth truth_48h.json
python tools/jp_panel_kit.py score-backtest --verdicts <dir>/verdicts.json --truth truth_48h.json --out <dir>/backtest.json --update-memory
```

---

## 4. Luật Bảo Vệ Phần Cứng Máy Cục Bộ (16 GB RAM / 4 Nhân)

1. **Tuyệt đối không chạy `parallel` không giới hạn** cho tác vụ mở `video.mp4` — luôn giữ mặc định `max_concurrent=2` (Short) và `long_max_concurrent=1` (Long 16:9).
2. Dùng mặc định **`tier="triage"`** ở Gate 5 để Đạo diễn lọc bản lỗi ngay từ Tầng 1 trước khi mở video cho Khán giả.
3. Mọi workflow (`Gate 2`, `Gate 3`, `Gate 5`) đều bật sẵn **`resume=True`** và lưu checkpoint sau từng tác tử — dừng giữa chừng không bao giờ mất tiến độ.
