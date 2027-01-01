# japan-video-studio-v6 — Production Specs (`Cinema v8.1.1 + Tokyo Studio v8.2`)

## 1. Kiến Trúc Tổng Thể (`100% Cloud-First` — 9 Kênh Content + 5 Kênh Reup = 14 Kênh)
- **Đọc quy trình vận hành chuẩn tại:** [`docs/QUY-TRINH-9-KENH-CHUAN.md`](docs/QUY-TRINH-9-KENH-CHUAN.md) và [`AGENTS.md`](AGENTS.md).
- **7 Kênh Short Tự Xây (`9:16` `1080×1920 @ 60fps native`, `60–69s` BKT):** `K01` (`magazine`), `K05` (`fushi`), `K10` (`misuteri`), `K11` (`chiri/world`), `K12` (`kotoba`), `K13` (`otona`), `K14` (`chiri/japan`).
- **2 Kênh Phim Tài Liệu Lịch Sử Dài (`16:9` `1920×1080 @ 30fps`, `7.5–8.5 phút` + Bìa `9:16`):** `K08` (`rekishi/nihonshi`), `K06` (`rekishi/sekaishi`).
- **5 Kênh Transformative Commentary Reup (`9:16` `1080×1080/1920`, `tools/reup_pipeline.py`):** `Reup 1..5` (xem [`docs/QUY-TRINH-5-KENH-REUP-CHUAN.md`](docs/QUY-TRINH-5-KENH-REUP-CHUAN.md)).
- Nếu cài trên máy mới có GPU NVIDIA cục bộ, chạy 1 lệnh `python tools/setup_local.py` (kiểm tra: `python tools/setup_local.py --check`). Trên máy yếu 16 GB không GPU, vận hành **100% Cloud** trên GitHub Actions (`news-video.yml`, `stills-gate.yml`, `gate5-prep.yml`, `reup-video.yml`).

---

## 2. Đặc Tả Kỹ Thuật `Cinema v8.1.1` (Đã Kiểm Chứng 100% Cloud CI & Thực Tế 60fps)

1. **CapCut-Smooth 60fps Motion (`news/motion.py`, `news/sharded.py`, `news/clips.py`):**
   - `short_fps()` trả mặc định **`60`** (có thể ép `NEWS_SHORT_FPS=30` khi cần); `rekishi` giữ **`30fps`**.
   - Đường cong `capcut_curve()` (`momentum` / `continuous_drift`) có vận tốc thoát `v(1) > 0.45`, triệt tiêu hoàn toàn hiện tượng phanh khựng trước lát cắt.
   - 100% phóng thu/pan dùng `float32` sub-pixel (`warp_subpixel_rgb`, `render_contain_subpixel`) + OpenCV `shift=4` (`1/16 px`) cho đa giác bản đồ `chiri.py`.
   - Chuyển cảnh quang học mượt (`zoom_whip`, `whip_pan`, `whip_up`, linear-light `film_dissolve`, `light_flash`) và cắt cảnh bám nhịp thở phụ đề (`snap_shot_cuts_to_captions`).
   - Dựng song song **4 nhân Linux `fork()` CoW** trong `news/sharded.py` với **Closed-GOP** (`open-gop=0:scenecut=0`) và ghép `ffmpeg -f concat -c copy` không mất chất lượng.

2. **Zero-Misread Japanese TTS & Audio Mastering (`news/voice.py`, `data/tts_user_dict.json`, `news/render.py`, `tools/tiktok_preflight.py`):**
   - Giữ văn bản Kanji+Kana tự nhiên cho AivisSpeech/VOICEVOX, đồng bộ tự động hơn **1.100 thuật ngữ** chuẩn NHK/MHLW/GSI qua `/import_user_dict` + hỗ trợ `tts_reading_map` thuần Hiragana riêng từng bài.
   - **3 khóa an toàn v8.1.1 (từ kiểm chứng thực tế MP4 60fps):**
     - Tự động tách từng câu đơn nguyên tử cho AivisSpeech (`_AIVIS_SENT_SPLIT_RE`) + chạy tuần tự 1 luồng mặc định cho AivisSpeech để triệt tiêu 100% lỗi lặp tiếng Style-Bert-VITS2.
     - Khóa `pitchScale=0.0` và `tempoDynamicsScale` dịu (`0.96–1.06`) trên AivisSpeech + lớp bảo vệ biến âm số đếm (`8千円→はっせんえん`, `3千円→さんぜんえん`, `800円/600円/300円`).
     - Mastering **Stereo Mid-Side Vocal Pocket + 2-Pass Linear `-14.5 LUFS`** + bộ đo **siêu âm `48 kHz`** trong `tools/tiktok_preflight.py` (phát hiện chính xác click/pop PCM thực sự mà không bắt nhầm phụ âm gió tiếng Nhật `さ/し/つ/き`).

---

## 3. Bộ Não Kịch Bản `Tokyo Studio v8.2` (`Method D+`), Visual Bible & Growth Kit

- **Công thức viết kịch bản vô địch (`Method D+` — thực nghiệm mù đạt `8.58/10`, đánh bại Luật cứng `4.15` & Tự do `6.95`):**
  1. **Khiên cứng chống lỗi (`tools/script_lint.py`):** Kiểm tra tự động ngân sách ký tự, độ dài hook 0.0s, từ cấm AI sáo rỗng, khung liệt kê cứng `"理由は大きく3つあります／まず1つ目は"`, bẫy đồng âm TTS, `tts_reading_map` thuần Hiragana, rò đuôi CTA công nghiệp trên kênh nghệ thuật/chính luận (`K01, K06, K08, K12, K13`).
  2. **Phase 0.5 Bản thiết kế riêng từng video (`tools/script_tournament_workflow.py`):** Đạo diễn chuyên ngành chọn/lai ghép 1 trong 9 lối kể mở (`data/script_playbooks.json`), cấm chép nguyên văn `topic_brief` (*Digest-Before-Write*), đấu trường 2–4 góc độ + mài đọc thành tiếng (`音読リライト`) + mổ vi phẫu mù 1 vòng cuối.
  3. **Kho 90 đề tài viral (`data/viral_topic_bank.json`), Visual Prompt Bible 9 kênh (`data/visual_prompt_bible.json` + `tools/visual_prompt_kit.py`), và JP Growth/SEO/48h KPI Diagnosis (`data/growth_seo_playbook.json` + `tools/growth_kit.py`).**

---

## 4. Lệnh Kiểm Tra Chuẩn Trước Khi Xuất Bản

```powershell
# Bộ test toàn vẹn cốt lõi (bắt buộc 100% PASS):
python tools/cinema_v6_test.py
python tools/tokyo_studio_test.py
python tools/rekishi_test.py
python tools/reup_test.py

# Kiểm tra 1 kịch bản / câu chuyện trước khi push:
python tools/script_lint.py --story stories/<slug>.json
python -m news.custom stories/<slug>.json
python tools/post_render_gate.py --pre-render --story stories/<slug>.json

# Sau khi Cloud render xong:
python tools/tiktok_preflight.py --dist dist --story stories/<slug>.json --caption captions/<slug>.txt
python tools/growth_kit.py schedule --date 2027-01-02 --out publish_schedule.md
```
