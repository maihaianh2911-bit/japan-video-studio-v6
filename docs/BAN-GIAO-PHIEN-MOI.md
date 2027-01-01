# 🚀 HỒ SƠ BÀN GIAO TỰ ĐỘNG — JAPAN VIDEO STUDIO (`CINEMA v8.3 + TOKYO STUDIO v8.3`)

> **Ngày cập nhật:** `01/01/2027` · **Kho chính thức:** `https://github.com/maihaianh2911-bit/japan-video-studio-v6` (`branch: main`)
> **Chỉ thị cho AI phiên mới / máy mới:** Chỉ cần kết nối GitHub vào repo này và đọc file này + [`docs/DOT2-V82-CHAMPIONSHIP.md`](DOT2-V82-CHAMPIONSHIP.md) + [`AGENTS.md`](../AGENTS.md) là nắm trọn **100% bối cảnh, kiến trúc, dữ liệu và bước chạy tiếp theo** mà không cần chủ kênh giải thích lại.

---

## 1. Trạng Thái Hiện Tại (`v8.3` — Đã Dọn Sạch Repo, Thử Lửa Đủ 7/7 Engine & Đúc Sẵn 9 Kịch Bản Đợt 2 `9.27/10`)

1. **Repo `main` đã dọn gọn sạch (`~31 MB`, giảm >55% dung lượng rác):**
   - Đã xóa sạch `40.7 MB` ảnh tạm Đợt 1, 18 JSON/caption Đợt 1 đã hoàn tất (lịch sử chống trùng lưu đầy đủ trong [`DA-LAM.md`](../DA-LAM.md) và điểm số trong [`docs/SCORECARD-9-KENH.md`](SCORECARD-9-KENH.md)), 7 tài liệu cũ thời `v4–v6` dễ gây nhiễu luật, và 13 script local chết.
   - Vận hành **100% Cloud-First** trên GitHub Actions `ubuntu-24.04` (`4 vCPU, 16 GB RAM`) — máy cục bộ **không cần cài** Git, Python, FFmpeg, ONNX, VOICEVOX hay AivisSpeech.

2. **Đã thử lửa thực tế MP4 + nghe kiểm chứng đa phương thức trên ĐỦ 7/7 ENGINE (`0 lỗi Gate 4`):**
   - `K05` (`fushi` 60fps — `Run #53133786408`), `K01` (`magazine` 60fps — `Run #53150655206`), `K10` (`misuteri` 60fps — `Run #53149727669`), `K11/K14` (`chiri` 60fps đa giác `shift=4` — `Run #53149727669`), `K12` (`kotoba` 60fps hạt phim 12Hz + `voicevox:No.7/アナウンス` — `Run #53152540166`), `K13` (`otona` 60fps hội thoại 2 giọng `凛音エル` × `阿井田 茂` — `Run #53152540166`), `K08/K06` (`rekishi` 30fps 16:9 + bìa dọc `cover_9x16.png` + bản đồ 3D + Furigana `ruby` không cần `say` — `Run #53149727669`).
   - *(Các gói MP4 mẫu vẫn lưu trên nhánh `renders` tại `2027-01-02-test-*`).*
   - **2 lỗi thực chiến bắt được qua MP4 thật và đã vá vĩnh viễn (`LAW-14` & `LAW-15`):**
     - `news/voice.py`: Mở ngoặc thoại bao ngoài (`_unwrap_outer_dialogue_quote`) trước khi tách câu đơn AivisSpeech + nâng cache `"8.3.1"` → **diệt 100% lỗi lắp bắp lặp chữ đầu câu thoại nhiều câu** (`「なんだ急に。茶葉くらいしか出せんぞ」`) và chống nuốt âm đầu câu thoại đơn.
     - `news/faces.py`: Khóa luồng `_LOCK = threading.Lock()` quanh `cv2.FaceDetectorYN` → **diệt 100% lỗi crash đa luồng OpenCV 5.0 `forwardGraph`** khi `post_render_gate.py` kiểm tra nhiều ảnh `stills/`.

3. **Từ điển phát âm TTS nâng lên `1.718` mục chuẩn Hiragana (`data/tts_user_dict.json`):**
   - Quét toàn bộ **90 đề tài** trong `data/viral_topic_bank.json` + toàn bộ **9 kịch bản Đợt 2**, nạp trực tiếp qua `/import_user_dict` (14 trường `UserDictWord`) trên cả VOICEVOX 0.26.1 và AivisSpeech 1.3.1 + `_apply_reading_map` dự phòng.

4. **ĐÃ ĐÚC SẴN & KHÓA VALIDATOR TRỌN BỘ 9 KỊCH BẢN ĐỢT 2 (`MEAN 9.27/10` — `Method D+`):**
   - Đã chạy giải đấu **27 Biên kịch đối kháng (3 góc kể/kênh) + 45 Giám khảo Nhật chấm mù (36 Khán giả + 9 Đạo diễn chuyên kênh) + Biên tập đọc thành tiếng (`音読`)**:
     - `K01` (`9.20/10`), `K05` (`9.15/10`), `K10` (`9.20/10`), `K11` (`9.12/10`), `K12` (`9.35/10`), `K13` (`9.42/10`), `K14` (`9.20/10`), `K08` (`9.40/10`), `K06` (`9.42/10`).
   - Lưu đầy đủ kịch bản, caption Bucket B, `tts_reading_map`, comment ghim 2 phút, khung giờ đăng JST/VN và storyboard hình ảnh tại:
     - File máy đọc (tương thích thẳng `compile_story.py --tournament`): **[`data/dot2_v82_championship.json`](../data/dot2_v82_championship.json)**
     - File báo cáo đầy đủ: **[`docs/DOT2-V82-CHAMPIONSHIP.md`](DOT2-V82-CHAMPIONSHIP.md)**
   - Đã khóa cứng bằng **`Check #52` trong `tools/tokyo_studio_test.py`** (chạy Python thật kiểm tra cả 9 kịch bản qua `compile_story → custom.validate() == [] → captions.problems() == [] → script_lint → visual_prompt_kit → growth_kit`).

---

## 2. Việc Cần Làm Ngay Khi Chủ Kênh Ra Lệnh "Làm Đợt 2"

> **KHÔNG cần viết lại kịch bản Gate 2** (trừ khi chủ kênh muốn đổi đề tài). Bộ 9 kịch bản vô địch (`9.27/10`) đã nằm sẵn ở [`data/dot2_v82_championship.json`](../data/dot2_v82_championship.json)!

1. **Bước 1 (Biên dịch 9 kịch bản vô địch sang `stories/` & `captions/` ở `stage: "script"`):**
   - Dùng `tools/compile_story.py --tournament data/dot2_v82_championship.json --date 2027-01-02 --out-dir .` (hoặc biên dịch trên workflow/script).
2. **Bước 2 (Gate 3 — Tạo ảnh AI & Tìm ảnh tư liệu thật + Đạo diễn chuyên kênh duyệt ảnh TRƯỚC khi render):**
   - Ảnh tư liệu thật (`K01, K08, K06` + phần thực tế `K10`): chạy `stage: "find"` hoặc ảnh tư liệu chuẩn Public Domain/Wikimedia + kiểm chứng niên đại.
   - Ảnh AI chuyên biệt (`K05` tranh châm biếm màu nước không chữ, `K10` dark cinema luma 75–105, `K12` màu nước 23:30 một không gian duy nhất, `K13` phim 35mm Kore-eda/Ozu giấu miệng 100%): tạo theo đúng `visual_storyboard` trong `data/dot2_v82_championship.json` & [`data/visual_prompt_bible.json`](../data/visual_prompt_bible.json).
   - Bản đồ GIS (`K11` Chile→Châu Âu/Nhật, `K14` Hokkaido→Tây Nhật/Bản đồ 11 tỉnh): cấu hình đa giác cầu `chiri` (lưu ý đặt `map_labels` tránh vùng phụ đề dưới `y=1200..1450`).
   - Duyệt sạch qua `stills-gate.yml` / `tools/image_qc_workflow.py` (`max_concurrent=2`).
3. **Bước 3 (Gate 4 — Dựng 9 Video 60fps/30fps trên GitHub Actions):**
   - Chuyển 9 file sang `stage: "render"` và đẩy lên `main` → `news-video.yml` dựng song song 4 nhân trên Cloud (`0%` CPU máy cục bộ) và vượt khiên hậu kiểm `post_render_gate.py`.
4. **Bước 4 (Gate 5 — Hội đồng Nhật chấm mù MP4 + Giao hàng 1 lệnh về `Downloads`):**
   - Chạy `gate5-prep.yml` (`prepare`) → chấm `tools/tokyo_studio_workflow.py` (`tier="triage"`, `max_concurrent=2` Short / `1` Long, `resume=True`) → xuất `qc_board.png` → tải đủ 9 MP4 đặt tên kèm caption sẵn về `Downloads` bằng `tools/deliver_batch.ps1` + ghi sổ `DA-LAM.md` & `SCORECARD-9-KENH.md`.
