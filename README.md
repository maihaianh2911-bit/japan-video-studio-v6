# Japan Video Studio (`Cinema v8.1.2 + Tokyo Studio v8.2`)

Kho sản xuất **100% Cloud-First** trên GitHub Actions (`ubuntu-24.04` 4 vCPU / 16 GB RAM) cho **14 Kênh Video Nhật Bản**:
- **9 Kênh Content Tự Xây (`7 Kênh Short 9:16 @ 60fps` + `2 Kênh Tài Liệu Lịch Sử 16:9 @ 30fps`)**
- **5 Kênh Reup Bình Luận Khóa Phách (`Transformative Beat-Locked Commentary 9:16`)**

---

## 1. Kiến Trúc 14 Kênh

### A. 7 Kênh Short Tự Xây (`9:16` · `1080×1920 @ 60fps` · `60–69s`)

| Kênh | Định vị nội dung | Style Engine | Hồ sơ kênh |
| :---: | :--- | :---: | :--- |
| **K01** | Lịch sử Hoàng thất & Chính trị gia Nhật (`100%` ảnh tư liệu thật) | `magazine` | [`docs/KENH-01-KOSHITSU-SEIJIKA.md`](docs/KENH-01-KOSHITSU-SEIJIKA.md) |
| **K05** | Kinh tế, Thuế, BHXH & Đời sống Nhật | `fushi` | [`docs/KENH-05-FUSHI-KEIZAI.md`](docs/KENH-05-FUSHI-KEIZAI.md) |
| **K10** | Bí ẩn Lịch sử, Cấm địa & Di tích Nhật | `misuteri` | [`docs/KENH-10-MISUTERI.md`](docs/KENH-10-MISUTERI.md) |
| **K11** | Bí ẩn Địa lý & Bản đồ Thế giới | `chiri` (`scope: "world"`) | [`docs/KENH-11-SEKAI-CHIRI.md`](docs/KENH-11-SEKAI-CHIRI.md) |
| **K12** | Tâm lý & Chữa lành Đêm khuya | `kotoba` | [`docs/KENH-12-KOTOBA.md`](docs/KENH-12-KOTOBA.md) |
| **K13** | Tâm lý Gia đình, Vợ chồng & Cha mẹ – Con cái (`35mm`) | `otona` | [`docs/KENH-13-OTONA-KAZOKU.md`](docs/KENH-13-OTONA-KAZOKU.md) |
| **K14** | Bí ẩn Bản đồ 47 Tỉnh thành Nhật Bản | `chiri` (`scope: "japan"`) | [`docs/KENH-14-NIHON-CHIRI.md`](docs/KENH-14-NIHON-CHIRI.md) |

### B. 2 Kênh Phim Tài Liệu Lịch Sử Dài (`16:9` · `1920×1080 @ 30fps` · `7.5–8.5 phút` + Bìa `9:16`)

| Kênh | Định vị nội dung | Style Engine | Hồ sơ kênh |
| :---: | :--- | :---: | :--- |
| **K08** | Bước ngoặt Lịch sử Nhật Bản (`nihonshi`) | `rekishi` | [`docs/KENH-LONG-01-NIHONSHI.md`](docs/KENH-LONG-01-NIHONSHI.md) |
| **K06** | Đại chiến & Đế chế Thế giới (`sekaishi`) | `rekishi` | [`docs/KENH-LONG-02-SEKAISHI.md`](docs/KENH-LONG-02-SEKAISHI.md) |

### C. 5 Kênh Reup Bình Luận Khóa Phách (`9:16` · `.github/workflows/reup-video.yml`)

1. **Reup 1** — Hollywood 考察 (`洋画・海外ドラマ考察`)
2. **Reup 2** — K-Drama / Netflix 考察 (`韓ドラ・Netflix考察`)
3. **Reup 3** — Western / Pixar 3D Animation 考察 (`0%` Anime Nhật)
4. **Reup 4** — Animal Rescue Story (`保護動物救出ドキュメント`)
5. **Reup 5** — True Stories & Courtroom (`海外の感動実話・人情法廷`)

---

## 2. Tài Liệu Chuẩn Duy Nhất (`v8.2`)

1. [`docs/BAN-GIAO-PHIEN-MOI.md`](docs/BAN-GIAO-PHIEN-MOI.md) — Tóm tắt bàn giao phiên mới / chuyển máy mới.
2. [`AGENTS.md`](AGENTS.md) & [`CLAUDE.md`](CLAUDE.md) — Đặc tả kiến trúc `Cinema v8.1.2 + Tokyo Studio v8.2`.
3. [`docs/QUY-TRINH-9-KENH-CHUAN.md`](docs/QUY-TRINH-9-KENH-CHUAN.md) — Quy trình 6 cổng (`Gate 1 → Gate 6`) cho 9 kênh tự xây.
4. [`docs/QUY-TRINH-5-KENH-REUP-CHUAN.md`](docs/QUY-TRINH-5-KENH-REUP-CHUAN.md) — Quy trình cho 5 kênh Reup.
5. [`DA-LAM.md`](DA-LAM.md) & [`DA-LAM-REUP.md`](DA-LAM-REUP.md) — Sổ chống trùng đề tài.
6. [`docs/SCORECARD-9-KENH.md`](docs/SCORECARD-9-KENH.md) & [`docs/CALIBRATION-MEMORY.json`](docs/CALIBRATION-MEMORY.json) — Bảng điểm thực chiến & bộ nhớ tự hiệu chuẩn 45 tác tử Nhật.
7. **Kho dữ liệu chuẩn v8.2 (`data/`):** `tts_user_dict.json` (`1,074` từ), `viral_topic_bank.json` (`90` đề tài), `script_playbooks.json` (`Method D+`), `visual_prompt_bible.json`, `growth_seo_playbook.json`.

---

## 3. Vận Hành 100% Cloud-First (GitHub Actions)

- **Kiểm tra & Render 9 kênh:** đẩy kịch bản `stories/<slug>.json` + `captions/<slug>.txt` lên `main` → `.github/workflows/news-video.yml` tự kiểm định, tìm ảnh/dựng 60fps 4 nhân, chạy Gate 4 (`48 kHz` click shield + `freezedetect -60dB` + `-14.5 LUFS`) và lưu lên nhánh `renders` / Releases.
- **Soi khung hình trước khi render (Gate 3):** chạy `.github/workflows/stills-gate.yml`.
- **Chuẩn bị proxy & bảng QC (Gate 5):** chạy `.github/workflows/gate5-prep.yml`.
- **Tải bàn giao 1 lệnh về `Downloads`:** chạy `tools/deliver_batch.ps1`.
