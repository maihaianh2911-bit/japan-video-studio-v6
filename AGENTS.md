# Antigravity Workspace Rules — Japan Video Studio (`Cinema v8.3 + Tokyo Studio v8.3` — 9 Active Content Channels + 5 Reup)

1. **ĐỌC ĐẦU TIÊN KHI MỞ PHIÊN MỚI / ĐỔI MÁY (`100% TỰ HIỂU TỪ GITHUB`)**:
   - **[`docs/BAN-GIAO-PHIEN-MOI.md`](docs/BAN-GIAO-PHIEN-MOI.md)** — Trạng thái mới nhất, những gì đã hoàn thành và quy trình chạy ngay **Đợt 2 (`2027-01-02`)**.
   - **[`docs/DOT2-V82-CHAMPIONSHIP.md`](docs/DOT2-V82-CHAMPIONSHIP.md)** & **[`data/dot2_v82_championship.json`](data/dot2_v82_championship.json)** — Trọn bộ **9 kịch bản Đợt 2 chuẩn `Method D+` (`Mean 9.27/10`)** đã qua 27 biên kịch + 45 giám khảo Nhật chấm mù + khóa cứng bằng `Check #52` (`0 lỗi` validator).
   - **[`docs/QUY-TRINH-9-KENH-CHUAN.md`](docs/QUY-TRINH-9-KENH-CHUAN.md)** *(9 Kênh Content Tự Xây)* và **[`docs/QUY-TRINH-5-KENH-REUP-CHUAN.md`](docs/QUY-TRINH-5-KENH-REUP-CHUAN.md)** *(5 Kênh Reup)*.

2. **MÔI TRƯỜNG `100% CLOUD-FIRST` & AN TOÀN MÁY CỤC BỘ**:
   - Máy cục bộ không cần cài Git, Python, FFmpeg, ONNX, VOICEVOX hay AivisSpeech; mọi tác vụ test, tìm ảnh, `stills-gate.yml`, dựng MP4 4 nhân (`60fps` Shorts / `30fps` Long) và `gate5-prep.yml` đều chạy trên **GitHub Actions `ubuntu-24.04` (4 vCPU, 16 GB RAM)**, đẩy code qua Git Data API (`UTF-8 LF no-BOM`).
   - Giới hạn đồng thời an toàn RAM khi gọi subagent/workflow: **Gate 2 text** `max_concurrent=9`, **Gate 3 ảnh** `max_concurrent=2`, **Gate 5 video** `tier="triage"`, `max_concurrent=2` (Short) / `long_max_concurrent=1` (Long `K06/K08`), luôn bật `resume=True`.

3. **ĐẶC TẢ KỸ THUẬT `Cinema v8.3` (Đã thử lửa MP4 thật + nghe đa phương thức trên ĐỦ 7/7 Engine)**:
   - **CapCut-Smooth 60fps Engine (`news/motion.py`, `sharded.py`, `clips.py`):** 7 kênh Short chạy gốc **`60fps`** (`rekishi` 16:9 giữ **`30fps`** + xuất kèm bìa dọc `cover_9x16.png`); đường cong động lượng `capcut_curve()`, biến đổi `float32` sub-pixel, đa giác bản đồ `shift=4` (`1/16 px`), chuyển cảnh quang học (`zoom_whip`, `whip_pan`, `film_dissolve`), cắt cảnh bám nhịp thở phụ đề, 4-core Linux `fork()` Closed-GOP, hạt phim `12 Hz` độc lập framerate.
   - **Zero-Misread Japanese TTS `1.718` Mục (`data/tts_user_dict.json` + `news/voice.py`):** Nạp đồng bộ 14 trường `UserDictWord` qua `/import_user_dict` cho cả VOICEVOX 0.26.1 lẫn AivisSpeech 1.3.1 + `_apply_reading_map`; tự mở ngoặc thoại bao ngoài (`_unwrap_outer_dialogue_quote`, `LAW-14`) trước khi tách câu đơn nguyên tử cho AivisSpeech chống lắp bắp 100%; bảo vệ biến âm số/giá tiền (`10万8千円`, `1,800円`); khóa `pitchScale=0.0`.
   - **Thread-Safe Quality Shield (`news/faces.py`, `tools/post_render_gate.py`, `tools/tiktok_preflight.py`):** Khóa luồng `threading.Lock()` cho OpenCV 5.0 YuNet `FaceDetectorYN` (`LAW-15`); Stereo Mid-Side + 2-pass linear `-14.5 LUFS` (`SNR05 >= 13.0 dB`); bộ đo click siêu âm `48 kHz` + `freezedetect=-60dB`.

4. **BỘ NÃO KỊCH BẢN `Tokyo Studio v8.3` (`Method D+`) & KHO DỮ LIỆU**:
   - **Method D+ (`data/script_playbooks.json`, `tools/script_lint.py`, `tools/script_tournament_workflow.py`):** Khiên cứng chặn lỗi + Phase 0.5 cắt may riêng từng video từ 9 lối kể mở + cấm chép nguyên văn brief + đấu trường đa góc kể + mài đọc thành tiếng (`音読`) + cấm đuôi CTA công nghiệp trên `K01, K06, K08, K12, K13`.
   - **15 Luật Thực Nghiệm & Chuẩn Vàng 9 Kênh:** [`docs/CALIBRATION-MEMORY.json`](docs/CALIBRATION-MEMORY.json) (`LAW-01` → `LAW-15` + 9 `anchor_9_0` đạt `9.12–9.42/10`).
   - **Kho 90 Đề Tài, Visual Bible & Growth SEO:** [`data/viral_topic_bank.json`](data/viral_topic_bank.json), [`data/visual_prompt_bible.json`](data/visual_prompt_bible.json), [`data/growth_seo_playbook.json`](data/growth_seo_playbook.json), sổ chống trùng [`DA-LAM.md`](DA-LAM.md).
