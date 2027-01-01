# Japan Video Studio (`Cinema v8.3 + Tokyo Studio v8.3`)

Kho sản xuất **100% Cloud-First** trên GitHub Actions (`ubuntu-24.04` 4 vCPU / 16 GB RAM) cho **14 Kênh Video Nhật Bản**:
- **9 Kênh Content Tự Xây (`7 Kênh Short 9:16 @ 60fps` + `2 Kênh Tài Liệu Lịch Sử 16:9 @ 30fps`)**
- **5 Kênh Reup Bình Luận Khóa Phách (`Transformative Beat-Locked Commentary 9:16`)**

> 🚀 **BẮT ĐẦU PHIÊN MỚI / MÁY MỚI:** Đọc ngay **[`docs/BAN-GIAO-PHIEN-MOI.md`](docs/BAN-GIAO-PHIEN-MOI.md)** và **[`docs/DOT2-V82-CHAMPIONSHIP.md`](docs/DOT2-V82-CHAMPIONSHIP.md)** — toàn bộ **9 kịch bản Đợt 2 (`Mean 9.27/10`)** đã đúc sẵn tại [`data/dot2_v82_championship.json`](data/dot2_v82_championship.json), từ điển TTS **`1.718` từ** đã kiểm chứng thực tế trên đủ **7/7 engine**.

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

## 2. Tài Liệu Chuẩn Duy Nhất (`v8.3`)

1. [`docs/BAN-GIAO-PHIEN-MOI.md`](docs/BAN-GIAO-PHIEN-MOI.md) — Tóm tắt bàn giao tự động phiên mới / chuyển máy mới.
2. [`docs/DOT2-V82-CHAMPIONSHIP.md`](docs/DOT2-V82-CHAMPIONSHIP.md) & [`data/dot2_v82_championship.json`](data/dot2_v82_championship.json) — Bộ **9 kịch bản Đợt 2 vô địch (`Mean 9.27/10`)** sẵn sàng biên dịch & render.
3. [`AGENTS.md`](AGENTS.md) & [`CLAUDE.md`](CLAUDE.md) — Đặc tả kiến trúc `Cinema v8.3 + Tokyo Studio v8.3`.
4. [`docs/QUY-TRINH-9-KENH-CHUAN.md`](docs/QUY-TRINH-9-KENH-CHUAN.md) — Quy trình 6 cổng (`Gate 1 → Gate 6`) cho 9 kênh tự xây.
5. [`docs/QUY-TRINH-5-KENH-REUP-CHUAN.md`](docs/QUY-TRINH-5-KENH-REUP-CHUAN.md) — Quy trình cho 5 kênh Reup.
6. [`DA-LAM.md`](DA-LAM.md) & [`DA-LAM-REUP.md`](DA-LAM-REUP.md) — Sổ chống trùng đề tài.
7. [`docs/SCORECARD-9-KENH.md`](docs/SCORECARD-9-KENH.md) & [`docs/CALIBRATION-MEMORY.json`](docs/CALIBRATION-MEMORY.json) — Bảng điểm thực chiến & 15 luật thực nghiệm (`LAW-01 → LAW-15`) + 9 chuẩn vàng `Method D+`.
8. **Kho dữ liệu chuẩn v8.3 (`data/`):** `tts_user_dict.json` (`1,718` từ), `dot2_v82_championship.json` (`9` kịch bản Đợt 2), `viral_topic_bank.json` (`90` đề tài Đợt 3–12), `script_playbooks.json`, `visual_prompt_bible.json`, `growth_seo_playbook.json`.
