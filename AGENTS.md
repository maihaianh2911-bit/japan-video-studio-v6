# Antigravity Workspace Rules — Japan Video Studio (`Cinema v8.1.1 + Tokyo Studio v8.2` — 9 Active Content Channels + 5 Reup)

1. **NGUỒN QUY CHUẨN DUY NHẤT (`CINEMA v8.1.1 + TOKYO STUDIO v8.2` — `maihaianh2911-bit/japan-video-studio-v6`)**:
   - **ĐỌC ĐẦU TIÊN:** [`docs/QUY-TRINH-9-KENH-CHUAN.md`](docs/QUY-TRINH-9-KENH-CHUAN.md) *(9 Kênh Content Tự Xây — `Cinema v8.1.1 + Tokyo Studio v8.2`)* và [`docs/QUY-TRINH-5-KENH-REUP-CHUAN.md`](docs/QUY-TRINH-5-KENH-REUP-CHUAN.md) *(5 Kênh Transformative Commentary Reup — `Reup Studio v1.0 Frozen`)*.
   - **MÔI TRƯỜNG 100% CLOUD-FIRST:** Máy Windows cục bộ (`Core i3-12100F`, `16 GB` RAM) không cài local Python/Git/FFmpeg/ONNX; toàn bộ render, CI test và xuất MP4/Release chạy trên **GitHub Actions `ubuntu-24.04` (4 vCPU, 16 GB RAM)**, đồng bộ mã bằng Git Data API (`UTF-8 LF no-BOM`).
   - **NÂNG CẤP CỐT LÕI `Cinema v8.1.1` (Đã chứng minh thực tế trên 60fps Cloud render `Run #53133786408` — 0 lỗi Gate 4):**
     1. **CapCut-Smooth 60fps Engine (`news/motion.py`, `sharded.py`, `clips.py` + 6 Renderers):** 7 kênh Short 9:16 chạy gốc **`60fps`** (`short_fps() == 60`, 2 kênh Long 16:9 `rekishi` giữ **`30fps`** điện ảnh); đường cong động lượng liên tục `capcut_curve()` không phanh khựng trước lát cắt; biến đổi `float32` sub-pixel (`warp_subpixel_rgb`, `render_contain_subpixel`) + đa giác bản đồ OpenCV `shift=4` (`1/16 px`); chuyển cảnh quang học (`zoom_whip`, `whip_pan`, `whip_up`, `film_dissolve`); cắt cảnh bám nhịp thở phụ đề (`snap_shot_cuts_to_captions`); dựng song song **4 nhân Closed-GOP** (`open-gop=0:scenecut=0`).
     2. **Zero-Misread Japanese TTS `1.100+` Thuật Ngữ (`data/tts_user_dict.json` + `news/voice.py`):** Giữ văn bản Kanji+Kana tự nhiên (không ép biến toàn bộ `say` sang thuần Hiragana làm gãy ngữ nghĩa DeBERTa), nạp đồng bộ `/import_user_dict`, khóa biên chữ Hán 2 ký tự, tách câu đơn nguyên tử cho AivisSpeech chống lặp tiếng, bảo vệ biến âm số đếm (`8千円→はっせんえん`, `3千円→さんぜんえん`, `800円/600円/300円`), khóa **`pitchScale=0.0`** + `tempoDynamicsScale` dịu (`0.96–1.06`) trên AivisSpeech.
     3. **Stereo Mid-Side + 2-Pass Linear `-14.5 LUFS` + Bộ Đo Siêu Âm `48 kHz` (`news/render.py`, `sharded.py`, `tiktok_preflight.py`):** Giữ rộng Stereo BGM (chỉ khoét Mid `1.2/2.8 kHz`), sidechain `間` (`3.4:1, 18ms/580ms`), 2-pass `linear=true`, đo `SNR05 >= 13.0 dB` + bộ bắt click/pop siêu âm `48 kHz` (không bắt nhầm phụ âm gió tiếng Nhật `さ/し/つ/き`), `blackdetect + freezedetect`, OCR chặn watermark tiếng Nhật.
   - **BỘ NÃO KỊCH BẢN `Tokyo Studio v8.2` (`Method D+` — Đã kiểm chứng mù 12 kịch bản đạt `8.58/10`, vượt trội luật cứng `4.15` và tự do `6.95`):**
     - **Xương cứng (Chỉ chặn lỗi, không ép khuôn 5 nhịp):** Độ dài ký tự theo kênh (`455–505` Short / `2050–2320` Long), Hook 0.0s sắc (`<= 36–38` chữ), cấm từ sáo AI & khung liệt kê `"理由は大きく3つあります／まず1つ目は"`, chặn bẫy đọc TTS, bắt buộc `tts_reading_map` thuần Hiragana (`tools/script_lint.py`).
     - **Hồn mềm (Cắt may riêng từng video):** `Phase 0.5 Story Blueprint` chọn phong cách kể riêng từ 9 lối kể mở + **Cấm chép nguyên văn `topic_brief`** (*Digest-Before-Write*) + **Đấu trường 2–4 góc độ** + **Mài đọc thành tiếng (`音読リライト`)** + **Kết theo khí chất kênh** (*CẤM `"コメントで教えてください。"` / `"保存しておいてください。"` trên `K01, K06, K08, K12, K13`*) + chấm mù xoay vòng vị trí và mổ vi phẫu 1 vòng cuối.
   - **Toàn bộ 7 kênh nghỉ hưu (`K02 kagaku, K03 jintai, K04 yasei, K06 showa_cinema, K07 okane, K08 edo, K09 shoku, ura, jinja, tabi, koshitsu`) đã `git rm` sạch và bị tường lửa `CINEMA_V5_ACTIVE_STYLES` khóa vĩnh viễn.**

2. **Danh Mục 9 Kênh Content Tự Xây (`7 Short 9:16 @ 60fps` + `2 Long 16:9 @ 30fps`)**:
   - **Kho đề tài sẵn sàng:** [`data/viral_topic_bank.json`](data/viral_topic_bank.json) (90 đề tài xác minh web, 0 trùng `DA-LAM.md`, bốc 1 đợt 9 bài bằng `tools/topic_radar.py --from-bank`).
   - **Visual Prompt Bible & Growth SEO:** [`data/visual_prompt_bible.json`](data/visual_prompt_bible.json) (`tools/visual_prompt_kit.py`), [`data/growth_seo_playbook.json`](data/growth_seo_playbook.json) (`tools/growth_kit.py` — lịch đăng JST↔VN, 4–5 hashtag phân tầng, comment ghim 2 phút, chẩn đoán KPI 48h).
   - **Nhóm A — 7 Kênh Short (`9:16` `1080×1920 @ 60fps`, `60–69s`):**
     - **K01 (`magazine`, `VOICEVOX:青山龍星`)**: [`docs/KENH-01-KOSHITSU-SEIJIKA.md`](docs/KENH-01-KOSHITSU-SEIJIKA.md) — Hoàng thất & Chính trị gia Nhật (`100%` ảnh tư liệu thật, `0%` AI).
     - **K05 (`fushi`, `aivis:Shinjou Tomoharu` hoặc `VOICEVOX:青山龍星`)**: [`docs/KENH-05-FUSHI-KEIZAI.md`](docs/KENH-05-FUSHI-KEIZAI.md) — Kinh tế thực chiến, Thuế & BHXH Nhật, bảng so sánh Yên `scene.fushi.card`.
     - **K10 (`misuteri`, `VOICEVOX:青山龍星`)**: [`docs/KENH-10-MISUTERI.md`](docs/KENH-10-MISUTERI.md) — Bí ẩn lịch sử Nhật, `禁足地`, `オーパーツ` (`>= 50%` AI dark-cinema + khiên chống lệch niên đại).
     - **K11 (`chiri`, `scope: "world"`, `VOICEVOX:青山龍星`)**: [`docs/KENH-11-SEKAI-CHIRI.md`](docs/KENH-11-SEKAI-CHIRI.md) — Bản đồ vệ tinh Thế giới, đa giác cầu OpenCV `shift=4`, 250 quốc kỳ.
     - **K12 (`kotoba`, `aivis:まお/おちつき` `pitchScale=0.0` hoặc `voicevox:No.7`)**: [`docs/KENH-12-KOTOBA.md`](docs/KENH-12-KOTOBA.md) — Anime màu nước tâm lý chữa lành 23:30 (1 bối cảnh duy nhất, không giảng đạo tâm lý học).
     - **K13 (`otona`, 2 vai `voice_role`)**: [`docs/KENH-13-OTONA-KAZOKU.md`](docs/KENH-13-OTONA-KAZOKU.md) — Điện ảnh 35mm Kodak Portra Gia đình/Vợ chồng (6 góc máy né miệng Ozu/Kore-eda).
     - **K14 (`chiri`, `scope: "japan"`, `VOICEVOX:青山龍星`)**: [`docs/KENH-14-NIHON-CHIRI.md`](docs/KENH-14-NIHON-CHIRI.md) — Bản đồ 47 tỉnh thành Nhật Bản + mặt cắt địa hình `cross_section`.
   - **Nhóm B — 2 Kênh Long Documentary (`16:9` `1920×1080 @ 30fps`, `7.5–8.5 phút` + Bìa `9:16`):**
     - **K08 (`rekishi`, `theme: "nihonshi"`, `aivis:阿井田 茂/Calm`)**: [`docs/KENH-LONG-01-NIHONSHI.md`](docs/KENH-LONG-01-NIHONSHI.md) — `8分でわかる日本史`.
     - **K06 (`rekishi`, `theme: "sekaishi"`, `aivis:Shinjou Tomoharu/ノーマル`)**: [`docs/KENH-LONG-02-SEKAISHI.md`](docs/KENH-LONG-02-SEKAISHI.md) — `8分でわかる世界史` (0.0s mở bằng câu hỏi nghịch lý trực diện).

3. **5 Kênh Transformative Commentary Reup (`Reup Studio v1.0 Frozen`)**: Xem [`docs/QUY-TRINH-5-KENH-REUP-CHUAN.md`](docs/QUY-TRINH-5-KENH-REUP-CHUAN.md) (Hollywood / K-Drama / Western-Pixar `0%` Japanese Anime / Animal Rescue / Humanist Courtroom; 5 khóa kỹ thuật Beat-Locked `<= 1/3` nguồn, micro-clips `<= 3.5s`, tắt 100% âm gốc, Live-Motion `10×10` guard).

4. **Kiểm Định Bắt Buộc Trước Mọi Lần Push & Giới Hạn An Toàn RAM**:
   - Tra [`DA-LAM.md`](DA-LAM.md) chống trùng 100%.
   - Mọi push code phải vượt xanh 100% Cloud CI (`cinema_v6_test` + `tokyo_studio_test` + `encode_test` + `post_render_gate` + `rekishi_test` + `reup_test`).
   - Giới hạn đồng thời an toàn cho máy 16 GB RAM: **Gate 2 text** `max_concurrent=9`, **Gate 3 ảnh** `max_concurrent=2`, **Gate 5 video** `tier="triage"`, `max_concurrent=2` (Short) / `long_max_concurrent=1` (Long 16:9), luôn bật `resume=True`.
