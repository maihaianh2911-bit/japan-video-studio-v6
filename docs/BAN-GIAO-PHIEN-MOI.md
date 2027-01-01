# 🚀 HỒ SƠ BÀN GIAO PHIÊN MỚI — JAPAN VIDEO STUDIO (`CINEMA v8.1.1 + TOKYO STUDIO v8.2`)

> **Ngày cập nhật:** `01/01/2027` · **Kho chính thức:** `https://github.com/maihaianh2911-bit/japan-video-studio-v6` (`branch: main`)
> **Trạng thái kiểm chứng:** 100% Cloud CI XANH (`cinema_v6_test`, `tokyo_studio_test`, `encode_test` 60fps cả 6 engine Short + 30fps `rekishi`, `post_render_gate`, `rekishi_test`, `reup_test`) + Đã nghiệm thu mẫu render thật **25s 60fps** (`Run #53133786408`, 81 giây render Cloud, Gate 4 `0 lỗi`).

---

## 1. Môi Trường 100% Cloud-First & Bảo Vệ Máy Cục Bộ
- **Máy cục bộ:** Windows 10 (`Core i3-12100F`, `16 GB` RAM), **KHÔNG cài local Git/Python/FFmpeg/ONNX** — toàn bộ test, tìm ảnh, kiểm định `stills-gate.yml`, render 4 nhân 60fps và xuất MP4 lên Release chạy trên **GitHub Actions `ubuntu-24.04` (4 vCPU, 16 GB RAM)**, đẩy code bằng PowerShell 5.1 Git Data API (`UTF-8 LF no-BOM`).
- **Giới hạn đồng thời an toàn RAM:** Gate 2 text `max_concurrent=9`, Gate 3 ảnh `max_concurrent=2`, Gate 5 video `tier="triage"`, `max_concurrent=2` (Short) / `long_max_concurrent=1` (Long `K06/K08`), bật `resume=True`.
- **Phân quyền:** Hạn mức AI rộng — AI + Hội đồng Nhật chủ động chấm mù, sửa lỗi và chốt kịch bản/âm thanh/hình ảnh đạt chuẩn trước khi bàn giao.

## 2. Tài Liệu Quy Chuẩn Mới Nhất (`v8.2`)
- **9 Kênh Content Tự Xây (`Cinema v8.1.1 + Tokyo Studio v8.2`):** [`docs/QUY-TRINH-9-KENH-CHUAN.md`](QUY-TRINH-9-KENH-CHUAN.md), [`AGENTS.md`](../AGENTS.md), [`CLAUDE.md`](../CLAUDE.md), [`docs/SCORECARD-9-KENH.md`](SCORECARD-9-KENH.md), [`docs/CALIBRATION-MEMORY.json`](CALIBRATION-MEMORY.json), [`DA-LAM.md`](../DA-LAM.md).
- **Kho Dữ Liệu & Công Cụ v8.2:** `data/tts_user_dict.json` (`1,100+` từ), `data/viral_topic_bank.json` (`90` đề tài Đợt 3–12), `data/script_playbooks.json`, `data/visual_prompt_bible.json`, `data/growth_seo_playbook.json`, `tools/script_lint.py`, `tools/visual_prompt_kit.py`, `tools/growth_kit.py`, `tools/compile_story.py`.
- **5 Kênh Reup Bình Luận (`Reup Studio v1.0`):** [`docs/QUY-TRINH-5-KENH-REUP-CHUAN.md`](QUY-TRINH-5-KENH-REUP-CHUAN.md), [`DA-LAM-REUP.md`](../DA-LAM-REUP.md).

## 3. Những Gì Đã Nâng Cấp Xong Trước Đợt 2
- **Cinema v8.1.1 CapCut-Smooth:** 60fps native cho cả 7 kênh Short (`30fps` cho 2 kênh Long), đường cong động lượng liên tục `capcut_curve`, biến đổi `float32` sub-pixel + bản đồ `shift=4`, chuyển cảnh quang học `zoom_whip/whip_pan/film_dissolve`, cắt cảnh bám nhịp thở phụ đề, 4-core sharded Closed-GOP, Stereo M/S + 2-pass linear `-14.5 LUFS`, bộ đo click siêu âm `48 kHz`.
- **Zero-Misread TTS v8.1.1:** Từ điển `1,100+` thuật ngữ nạp `/import_user_dict`, khóa biên Kanji 2 chữ, tách câu đơn nguyên tử cho AivisSpeech chống lặp tiếng, bảo vệ biến âm số đếm (`8千円`, `3千円`, `800円/600円/300円`), khóa `pitchScale=0.0`.
- **Script Brain v8.2 (`Method D+`):** Đã kiểm chứng mù trên 12 kịch bản thật (`Method D: 8.58/10` vs `Method C: 8.10` vs `Tự do: 6.95` vs `Luật cứng: 4.15`); khóa cứng Phase 0.5 cắt may riêng từng video + cấm chép nguyên văn brief + cấm khung liệt kê `"理由は大きく3つあります"` + cấm đuôi CTA công nghiệp trên `K01/K06/K08/K12/K13` + mài đọc thành tiếng `音読`.

## 4. Bước Tiếp Theo
- Bắt đầu **Đợt 2 (`9` video)** theo đường ray `Cinema v8.1.1 + Tokyo Studio v8.2` (`Gate 1 → Gate 2 Method D+ → Gate 3 Visual Bible & stills-gate.yml → Gate 4 Cloud 60fps Render & 48kHz Shield → Gate 5 Two-Tier Triage → Giao 9 MP4 + Lịch đăng JST/VN + Comment ghim 2 phút`).
