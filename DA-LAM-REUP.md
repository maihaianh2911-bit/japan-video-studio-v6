# Video Reup Đã Làm — Hệ thống 5 Kênh TikTok Nhật Bản (`Cloud Reup Localization Pipeline`)

Trang này lưu lịch sử toàn bộ các video đã dựng qua hệ thống **Cloud Reup Localization Pipeline** (`.github/workflows/reup-video.yml` + `tools/reup_pipeline.py` + `tools/reup_dispatch.py`) để **không bao giờ dựng trùng một trích đoạn phim / câu chuyện hai lần**.

## Quy trình vận hành chuẩn (`Beat-Locked Voice-to-Shot Sync` + `Live-Motion Guard`)

1. **Bước 1 — Bóc băng hội thoại `faster-whisper` + xuất bảng thước đo Hardsub (`_frames.jpg`) & lưới 48 cảnh (`_timeline.jpg`)**:
   ```powershell
   python tools/reup_dispatch.py transcribe --input "C:\Users\Administrator\Downloads\reup_inbox\1_phim_my\clip.mp4" --job-id 2026-12-30-reup1-good-doctor-kousatsu-20s
   ```
2. **Bước 2 — Soạn kịch bản `beats: [{"say": ..., "shots": [...]}]` khóa khớp từng khung hình âm thanh–hình ảnh (`0.000s` drift, `<= 1/3` thời lượng nguồn, trộn cảnh phi tuyến, kiểm duyệt chuyển động thật `Live-Motion Guard`) & dựng `1080x1920`**:
   ```powershell
   python tools/reup_dispatch.py render --spec spec.json --job-id 2026-12-30-reup1-good-doctor-kousatsu-20s --out "C:\Users\Administrator\Downloads\reup_done\reup_live_action_kousatsu_demo_20s.mp4"
   ```

---

## Bảng theo dõi 5 Kênh Reup Nhật Bản (`Reup Studio v1.0`)

### Reup 1 (`R01`) — Hollywood / US Drama 考察 (`映画考察・海外ドラマ考察`)

- **Thư mục nhận video thô**: `C:\Users\Administrator\Downloads\reup_inbox\1_hollywood_kousatsu\`

| Ngày | Nguồn / Phim gốc | Tiêu đề Hook (tiếng Nhật) | Ý chính & Cách xử lý | Mã Job |
| --- | --- | --- | --- | --- |
| 30/12/2026 | The Good Doctor (`グッド・ドクター 名医の条件`) | 手術中に突然オペ室を逃げ出した研修医 / 彼が見抜いた「日本の手術法」の真実 | Demo v0 20s (tắt 100% âm gốc, `5` beats, `10` cảnh phi tuyến) | `2026-12-30-reup1-good-doctor-kousatsu-20s` |
| 31/12/2026 | The Good Doctor (`グッド・ドクター 名医の条件`) | 米国ドラマで突然「日本の手術名」を叫んだ研修医 / オペ室から逃げた本当の理由に鳥肌 | Demo v1.0 Hybrid Hook (`4.1s <= 5.0s` giọng gốc `"Japan / Yuri Kucho Saiken"` + BGM `-33.5 dB` trễ qua Hook, `SNR05=39.4 dB`, câu hỏi tranh luận cuối) | `2026-12-31-reup1-good-doctor-moi-v1-20s` |

---

### Reup 2 (`R02`) — K-Drama / Netflix 考察 (`韓国ドラマ・Netflix考察`)

- **Thư mục nhận video thô**: `C:\Users\Administrator\Downloads\reup_inbox\2_kdrama_kousatsu\`

| Ngày | Nguồn / Phim gốc | Tiêu đề Hook (tiếng Nhật) | Ý chính & Cách xử lý | Mã Job |
| --- | --- | --- | --- | --- |

---

### Reup 3 (`R03`) — Western / Pixar 3D Animation 考察 (`海外3Dアニメ考察` · CẤM `0%` ANIME NHẬT)

- **Thư mục nhận video thô**: `C:\Users\Administrator\Downloads\reup_inbox\3_pixar3d_kousatsu\`

| Ngày | Nguồn / Phim gốc | Tiêu đề Hook (tiếng Nhật) | Ý chính & Cách xử lý | Mã Job |
| --- | --- | --- | --- | --- |

---

### Reup 4 (`R04`) — Animal Rescue Story (`動物救出ドキュメント`)

- **Thư mục nhận video thô**: `C:\Users\Administrator\Downloads\reup_inbox\4_animal_rescue\`

| Ngày | Nguồn / Phim gốc | Tiêu đề Hook (tiếng Nhật) | Ý chính & Cách xử lý | Mã Job |
| --- | --- | --- | --- | --- |

---

### Reup 5 (`R05`) — Humanist Courtroom & True Story (`実話・人情法廷`)

- **Thư mục nhận video thô**: `C:\Users\Administrator\Downloads\reup_inbox\5_courtroom_truestory\`

| Ngày | Nguồn / Phim gốc | Tiêu đề Hook (tiếng Nhật) | Ý chính & Cách xử lý | Mã Job |
| --- | --- | --- | --- | --- |
