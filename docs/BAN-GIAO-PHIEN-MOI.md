# 🚀 HỒ SƠ BÀN GIAO PHIÊN MỚI — JAPAN VIDEO STUDIO v7.0 (`14 KÊNH`)

> **Ngày cập nhật:** `31/12/2026` · **Kho chính thức:** `https://github.com/maihaianh2911-bit/japan-video-studio-v6` (`branch: main`)
> **Commit đã kiểm chứng CI xanh 100%:** `1a00313` (Ubuntu CI Run `#52856075833` — `SUCCESS`, vượt trọn bộ `tokyo_studio_test 25/25`, `cinema_v6_test 12/12`, `rekishi_test 5/5`, `reup_test 13/13`, `encode_test`, `fx_test`, `post_render_gate`).

---

## 1. Môi Trường Máy Cục Bộ & Luật Bảo Vệ Phần Cứng
- **Máy cục bộ:** Windows 10, `Core i3-12100F` (4C/8T), `15.78 GB` RAM (~6 GB trống). **KHÔNG cài ONNX / VOICEVOX / AivisSpeech local** — 100% tìm ảnh và render chạy trên **Cloud GitHub Actions** (`news-video.yml`, `reup-video.yml`).
- **PowerShell 5.1 PATH chuẩn** (không dùng `&&` / `||`):
  ```powershell
  $env:PATH = "C:\Program;C:\Program\Scripts;$env:USERPROFILE\.cache\news-tools\ffmpeg;C:\Program Files\Git\cmd;C:\Program Files\GitHub CLI;" + $env:PATH
  $env:PYTHONUTF8 = "1"
  ```
- **Giới hạn đồng thời an toàn RAM:** Gate 2 `max_concurrent=3`, Gate 3 `max_concurrent=2`, Gate 5 `max_concurrent=2` (Short) / `long_max_concurrent=1` (Long `K06/K08`), chia 3 sóng (`K01/K05/K10`, `K11/K12/K13/K14`, `K08/K06`), bật `resume=True`, proxy `qc_video.mp4` `<= 15 MB`.
- **Phân quyền rõ ràng:** Hạn mức AI không giới hạn — AI + Hội đồng Nhật tự chấm điểm & tự chốt kịch bản/hook/âm thanh gốc/chia Part, không bắt chủ kênh duyệt kịch bản tay.

## 2. Tài Liệu Quy Chuẩn Đã Đóng Băng
- **9 Kênh Content Tự Xây (`Tokyo Studio v7.0 + Cinema v6.1`):** [`docs/QUY-TRINH-9-KENH-CHUAN.md`](QUY-TRINH-9-KENH-CHUAN.md), [`docs/SCORECARD-9-KENH.md`](SCORECARD-9-KENH.md), [`docs/CALIBRATION-MEMORY.json`](CALIBRATION-MEMORY.json), [`DA-LAM.md`](../DA-LAM.md).
- **5 Kênh Reup Bình Luận (`Reup Studio v1.0`):** [`docs/QUY-TRINH-5-KENH-REUP-CHUAN.md`](QUY-TRINH-5-KENH-REUP-CHUAN.md), [`docs/SCORECARD-5-REUP.md`](SCORECARD-5-REUP.md), [`docs/CALIBRATION-MEMORY-REUP.json`](CALIBRATION-MEMORY-REUP.json), [`DA-LAM-REUP.md`](../DA-LAM-REUP.md).

## 3. Đã Hoàn Thành Tới `31/12/2026`
- Hoàn tất chấm mù Đợt 1 (`2027-01-01`, 9 kênh, **45/45 tác tử, 0 lỗi**), cập nhật `docs/SCORECARD-9-KENH.md` (`855cb24`) và xuất `dot1_qc_board.png`.
- Vá triệt để **8 lỗi gốc của engine & bộ tự kiểm tra** trong `Cinema v6.1` (`1a00313`, CI Ubuntu `#52856075833` xanh 100%): bản đồ 3D ngoài Nhật (`rekishi.py`), phụ đề mở đầu `0:00–0:24` (`rekishi.py`), AivisSpeech đọc theo `ruby` (`voice.py`), hỗ trợ `voicevox:No.7` & hạ pitch `まお -0.08` (`voice.py`), chống tràn mép phải phụ đề K13 & chống cụt bìa K12 (`kotoba.py`), bật phụ đề `0–3.5s` K05 (`fushi.py`), chống cắt chữ Frame 0 & chồng đôi chữ chuyển cảnh K01 (`render.py`), bộ tự chặn trước render `date >= 2027-01-02` (`custom.py`) và nén proxy QC `15 MB` (`jp_panel_kit.py`).
- Chốt chuẩn `Reup Studio v1.0` (`1378b04`, 13/13 test + demo 20s `The Good Doctor` Run `#52850563152` thành công).

## 4. Bước Tiếp Theo
- Chạy **Đợt 2 (`2027-01-02`)** đầy đủ **Gate 1 → Gate 2 → Gate 3 (soi ảnh trước render) → Gate 4 (Cloud render) → Gate 5 (chấm lại 9 kênh + bảng 3×3 PNG)** để kiểm chứng toàn bộ bản vá `Cinema v6.1` + chuẩn `Tokyo Studio v7.0` trên video thật, hoặc khởi chạy tập Reup hoàn chỉnh đầu tiên theo `Reup Studio v1.0`.
