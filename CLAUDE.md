# japan-video-studio-v6 — Production Specs (`Cinema v8.3 + Tokyo Studio v8.3`)

> **Bắt đầu phiên mới:** Đọc ngay [`docs/BAN-GIAO-PHIEN-MOI.md`](docs/BAN-GIAO-PHIEN-MOI.md), [`docs/DOT2-V82-CHAMPIONSHIP.md`](docs/DOT2-V82-CHAMPIONSHIP.md) và [`AGENTS.md`](AGENTS.md).

## 1. Kiến Trúc Tổng Thể (`100% Cloud-First` — 9 Kênh Content + 5 Kênh Reup = 14 Kênh)
- **7 Kênh Short Tự Xây (`9:16` `1080×1920 @ 60fps native`, `60–69s`):** `K01` (`magazine`), `K05` (`fushi`), `K10` (`misuteri`), `K11` (`chiri/world`), `K12` (`kotoba`), `K13` (`otona`), `K14` (`chiri/japan`).
- **2 Kênh Phim Tài Liệu Lịch Sử Dài (`16:9` `1920×1080 @ 30fps`, `7.5–8.5 phút` + Bìa `9:16`):** `K08` (`rekishi/nihonshi`), `K06` (`rekishi/sekaishi`).
- **5 Kênh Transformative Commentary Reup (`9:16`, `tools/reup_pipeline.py`):** `Reup 1..5` ([`docs/QUY-TRINH-5-KENH-REUP-CHUAN.md`](docs/QUY-TRINH-5-KENH-REUP-CHUAN.md)).
- Vận hành **100% Cloud-First** trên GitHub Actions (`news-video.yml`, `stills-gate.yml`, `gate5-prep.yml`, `reup-video.yml`).

## 2. Đặc Tả Kỹ Thuật `Cinema v8.3` (Đã Kiểm Chứng MP4 Thật Trên Đủ 7/7 Engine)
1. **CapCut-Smooth 60fps Motion (`news/motion.py`, `news/sharded.py`, `news/clips.py`):** `60fps` Shorts / `30fps` Long, `capcut_curve()` không phanh khựng, `float32` sub-pixel warps + `shift=4` GIS polygons, chuyển cảnh quang học (`zoom_whip`, `whip_pan`, `film_dissolve`), cắt cảnh bám nhịp thở phụ đề, 4-core Linux `fork()` Closed-GOP.
2. **Zero-Misread TTS `1.718` Từ (`data/tts_user_dict.json`, `news/voice.py`):** Đồng bộ 14-field `UserDictWord` qua `/import_user_dict` trên VOICEVOX 0.26.1 & AivisSpeech 1.3.1; tự mở ngoặc thoại bao ngoài (`_unwrap_outer_dialogue_quote`, `LAW-14`) trước khi tách câu đơn nguyên tử chống lắp bắp thoại nhiều câu; bảo vệ biến âm số/giá tiền; khóa `pitchScale=0.0`.
3. **Thread-Safe Gate 4 Shield (`news/faces.py`, `tools/post_render_gate.py`, `tools/tiktok_preflight.py`):** Khóa luồng `threading.Lock()` quanh OpenCV 5.0 YuNet `FaceDetectorYN` (`LAW-15`); Stereo M/S + 2-pass linear `-14.5 LUFS`; bộ đo click siêu âm `48 kHz` + `freezedetect=-60dB`.

## 3. Bộ Não Kịch Bản `Tokyo Studio v8.3` & Đợt 2 Đúc Sẵn (`Mean 9.27/10`)
- **Trọn bộ 9 kịch bản Đợt 2 (`2027-01-02`)** đã chấm mù qua 45 giám khảo Nhật và khóa cứng bằng `Check #52` (`52/52` `tokyo_studio_test.py` + `20/20` `cinema_v6_test.py`), lưu sẵn tại [`data/dot2_v82_championship.json`](data/dot2_v82_championship.json) và [`docs/DOT2-V82-CHAMPIONSHIP.md`](docs/DOT2-V82-CHAMPIONSHIP.md) để biên dịch và dựng ngay khi chủ kênh ra lệnh.
