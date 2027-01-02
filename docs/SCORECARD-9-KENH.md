# 📊 BẢNG ĐIỂM SỐ LIỆU THỰC CHIẾN 9 KÊNH (`SCORECARD-9-KENH` — `Tokyo Studio v6.0`)

> **Nguồn sự thật duy nhất** theo dõi năng lực từng kênh trong **9 Kênh Content Tự Xây (`7 Short 9:16` + `2 Long 16:9`)** qua từng đợt đăng, song song với độ chính xác dự báo của **Máy Giả Lập Khán Giả Nhật (`Tokyo Studio v6.0`)**.

---

## 1. Đợt 0 — Baseline Trước Nâng Cấp (`30/12/2026` · `Cinema v5.0` · 7 Kênh Short `#434–#440`)

| Hạng Thật | Kênh | Issue | Views (5h) | Avg Watch | Full Watch | Giữ `0:02–0:03` | ❤️ / 🔖 / ↗ / 💬 | Cờ TikTok Studio | Nguyên Nhân Gốc Đã Vá Trong `Cinema v5.1` |
| :---: | :---: | :---: | ---: | ---: | ---: | ---: | :---: | :--- | :--- |
| **#1** | **K01** | `#434` | **1,064** | **20.88s** | **18.4%** | **55% (@0:02)** | `11 / 3 / 2 / 0` (+1FL) | 0 cờ | Chuẩn tốt nhất: cận mặt thật + thẻ đỏ + xung đột ngay 0.0s; vẫn cần âm thanh `-14.5 LUFS` & mồi bình luận (`0💬`). |
| **#2** | **K10** | `#436` | 165 | **14.67s** | **11.5%** | 35% (@0:03) | `0 / 0 / 0 / 0` | ⚠️ **`背景のノイズを減らす`** | Giữ chân #2 nhưng **bị bóp view bởi cờ nhiễu BGM** + âm lượng nén `-8.8 LUFS`. Đã hạ BGM `-36.5 LUFS` & Vocal-First Mixer. |
| **#3** | **K11** | `#437` | 325 | 8.84s | 3.6% | 41% (@0:03) | `1 / 0 / 0 / 0` | 0 cờ | Mở đầu ổn nhưng lỗi copy-paste caption `あなたの県では` & thân bài dài giảm nhịp. |
| **#4** | **K14** | `#440` | 126 | 7.89s | 3.2% | Rớt mạnh `@0:01` | `1 / 0 / 0 / 0` | 0 cờ | Đứng hình `1.3s` đầu (`drag.span[0]=0.16`) + `cross_section` tam giác trơn không nhãn số. |
| **#5** | **K12** | `#438` | 71 | 5.30s | 2.2% | 26% (@0:03) | `1 / 0 / 0 / 0` | 0 cờ | Treo ảnh sách tĩnh `~3.8s` + chữ `50px` nhạt mờ có chớp fade + thời lượng phình `79s`. |
| **#6** | **K05** | `#435` | 136 | 3.42s | 1.5% | Rớt mạnh `@0:02` | `2 / 0 / 0 / 0` | 0 cờ | Bìa trắng chữ nhỏ `50px` chìm giữa nền trắng + băng luật chữ trắng trên nền trắng + clip âm `+1.0 dBTP`. |
| **#7** | **K13** | `#439` | 111 | 3.15s | 0.8% | Rớt mạnh `@0:02` | **`5 / 0 / 0 / 0` (4.5% ❤️!)** | 0 cờ | Nội dung chạm tim mạnh nhất (`4.5%` like!), nhưng chết từ giây 2 vì **chồng 3 khối chữ Cảnh 1** + `16/16` khung tối đục. |

---

## 2. Kết Quả Kiểm Định Mù 100% (`Blind Multimodal Backtest` — `Tokyo Studio v6.0`, `31/12/2026`)

> **Thiết lập kiểm chứng:** Trộn ngẫu nhiên 7 file `video.mp4` thật của Đợt 0 vào 7 gói ẩn danh `CAND_A..CAND_G` (giấu sạch tên kênh, số issue, view, retention và toàn bộ audit cũ), cho **28 tác tử người Nhật độc lập** (21 Khán giả Nhật + 7 lượt Đạo diễn `黒田誠`) tự mở xem/nghe `video.mp4` thật rồi đối chiếu mù với ảnh chụp TikTok Studio thật:
> - **Tương quan hạng Spearman (`ρ`) giữa Điểm Mù vs Thời lượng xem thật:** **`+0.8214`** (rất cao!)
> - **Tương quan hạng Spearman (`ρ`) giữa Điểm Mù vs Lượt xem thật / Dự báo Avg Watch:** **`+0.7500`**
> - **Bắt trúng Quán quân (#1):** **ĐÚNG 100%** (`K01` hạng 1 mù vs hạng 1 thật `1,064 views / 20.88s`)
> - **Bắt trúng Đáy bảng (#7 & Bottom-3):** **ĐÚNG 100%** (`K13` hạng 7/7 mù vs hạng 7/7 thật; Bottom-3 mù `K12/K05/K13` khớp `3/3` với Bottom-3 thật!)
> - **Tỷ lệ tự phát hiện lỗi gốc (`Flaw Recall`):** **`8/8 = 100.0%`** · **Sai số TB thời lượng xem (`MAE`):** **`3.88 giây`** · **Tỷ lệ nịnh chủ/đậu giả (`False PASS`):** **`0/7 (0%)`**

| Hạng Thật | Kênh | Mã Mù | Điểm Mù (Hội Đồng / Đạo Diễn) | Hạng Mù | Dự Báo Avg Watch vs **Thật** | Nguy Cơ Nhiễu Mù vs **Cờ Thật** | Lỗi Mới Chưa Từng Biết Máy Tự Bóc Ra Khi Nghe `MP4` Thật |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **#1** | **K01** | `CAND_D` | **`5.23`** (`Dir 6.1`) | **#1** | `16.90s` vs **`20.88s`** | `MEDIUM` / 0 cờ | Bắt trúng TTS đọc nhầm `0:24 島村農水大臣` → **`しまむらの薄い大臣`** & lỗi chính tả **`憲法68条の罷権`** (thiếu chữ `免`)! |
| **#2** | **K10** | `CAND_F` | `4.06` (`Dir 4.4`) | #4 | `6.55s` vs **`14.67s`** | **`HIGH`** / ⚠️ **Cờ nhiễu thật** | Bắt trúng **cờ nhiễu TikTok `HIGH`** (đỉnh sáo `1050Hz` + nền ù `57%`) **VÀ** TTS đọc nhầm `0:05 巨大墓だ` → **`きょだいバカだ` ("thằng ngốc khổng lồ" — lý do 0 like!)**! |
| **#3** | **K11** | `CAND_G` | `4.74` (`Dir 4.6`) | **#3** | `9.14s` vs **`8.84s`** | `HIGH` / 0 cờ | Bắt trúng lỗi copy-paste `あなたの県では`, lỗi `credits.txt`, bôi xanh thừa `Egypt` phút `0:30–0:48` & lỗi đọc `全長は約` → `はやく`! |
| **#4** | **K14** | `CAND_C` | `5.17` (`Dir 5.7`) | #2 | `18.53s` vs **`7.89s`** | `LOW` / 0 cờ | Bắt trúng tam giác `cross_section` không nhãn, rách mép bản đồ phía Bắc `23s`, lỗi đọc `人口は約` → `じんこう はやく` & caption lệch `海なし県`! |
| **#5** | **K12** | `CAND_A` | `3.91` (`Dir 4.6`) | #6 | `6.25s` vs **`5.30s`** | `LOW` / 0 cờ | Bắt trúng sách tĩnh `4.4s`, chữ mờ `45px`, dài `79.2s` **VÀ 4/4 người Nhật đồng thanh chỉ ra giọng `aivis:まお` (~360Hz) quá trẻ con so với bài tâm lý người lớn**! |
| **#6** | **K05** | `CAND_B` | `3.97` (`Dir 3.4`) | #5 | `5.22s` vs **`3.42s`** | `HIGH` / 0 cờ | Bắt trúng bìa `66%` nền trắng, băng chữ trắng trên trắng, BGM drone `145Hz` ồn **VÀ mất sạch phụ đề >25 giây khi hiện banner chương**! |
| **#7** | **K13** | `CAND_E` | **`3.75`** (`Dir 4.0`) | **#7** | `4.54s` vs **`3.15s`** | `MEDIUM` / 0 cờ | Bắt trúng chồng 3 khối chữ Cảnh 1, ảnh tối tĩnh **VÀ lỗi phụ đề `0:36` viết sai `無駄だ` ("vô ích") thành `無職だ` ("thất nghiệp")**! |

---

## 3. Đợt 1 — Lô Kiểm Chứng Đồng Loạt 9 Kênh (`2027-01-01` · `Cinema v5.1` + `Tokyo Studio v7.0`)

> **Trạng thái Gate 5 (`31/12/2026`):** Đã hoàn tất kiểm định đa phương thức **45/45 tác tử Nhật (36 khán giả + 9 đạo diễn chuyên kênh), 0 lỗi** + bảng đối chiếu ảnh 3×3 (`dot1_qc_board.png`).
> - **Telemetry kỹ thuật FFmpeg:** **9/9 kênh đạt chuẩn âm lượng & chuyển động** (`-15.3` đến `-14.5 LUFS`, `SNR05 17.05–29.2 dB`, `Frame-0 Δ 4.58–28.43`, `0` lỗi caption). Không còn kênh nào dính lỗi âm lượng `-8.8 LUFS` hay cờ nhiễu nặng như Đợt 0.
> - **Ghi chú mô hình chấm Đợt 1 (chạy nhanh để xây quy trình):** `K01` chấm full `inherit`; `K05, K10, K11, K12, K13` chấm `flash`; `K14, K08, K06` chạy nhanh (`flash_lite` khán giả + `flash` đạo diễn) nên điểm khán giả của 3 kênh sau có xu hướng rộng tay hơn ~1.5–2 điểm, trong khi điểm **Đạo diễn chuyên kênh (`flash`)** giữ đúng độ khắt khe đồng nhất trên cả 9 kênh.
> - **Lưu ý nguồn gốc sản phẩm:** Toàn bộ 9 video Đợt 1 được render trước khi khóa chuẩn `Tokyo Studio v7.0` (chưa có Gate 2.5 soi ảnh AI/tư liệu lịch sử và Gate 4.5 kiểm giọng đọc chuyên biệt). Kết quả Gate 5 dưới đây chứng minh máy đã tự bóc trúng lỗi gốc ở cả 9 kênh.

| Kênh | Định Dạng | Đề Tài Đợt 1 (`2027-01-01`) | Thời Lượng / Audio | Điểm Mù (Panel / Dir) | Giữ (`3s`/`15s`) & Watch | Cờ Preflight | Gate 5 | Vấn Đề Gốc Chính & Hành Động |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **K05** | Short 9:16 | 4〜6月の残業で年10.8万円損する罠 | `68.5s` · `-14.7 LUFS` · `SNR 17.1` | `6.21` / **`Dir 8.6`** | `71.8%` · **`38.8s`** (`39%` full) | `LOW` (`0` cờ nặng) | **`REVISE`** *(Sạch nhất!)* | **0 lỗi chí mạng!** Chỉ cần sửa nhẹ: phụ đề viền đen dày hơn ở nền tối, thêm sub `0–3.5s`, chỉnh nhẹ phát âm `給料平均` (`0:12`). **Có thể đăng thử nghiệm ngay.** |
| **K08** | Long 16:9 | 黒船来航 — 実弾ゼロの4隻と幕府崩壊 | `401.5s` (`6m41s`) · `-14.7 LUFS` · `SNR 27.9` | `8.33` / `Dir 6.8` | `82.0%` (`15s`) · **`287.8s`** | `LOW` | **`REVISE`** | Nội dung rất mạnh nhưng **4 lỗi đọc TTS lịch sử** (`清国→きよくに`, `薩賊→さんぞく`, `大坂→だいさか`, `岩倉具視→いわくらとのみ`), thiếu sub `0:00–0:22`, nhầm ảnh Saigo thay Sakamoto Ryoma (`4:06`) & thiếu ảnh Ii Naosuke (`2:33`). |
| **K06** | Long 16:9 | ナポレオンのロシア遠征（1812） | `344.4s` (`5m44s`) · `-14.5 LUFS` · `SNR 29.2` | `8.04` / `Dir 6.4` | `84.0%` (`15s`) · **`230.7s`** | `LOW` | **`REVISE`** | Lỗi chữ/giọng **`銃を杖にした` → `銃を枕にした`** (`4:45`), thiếu sub `0:00–0:24`, bản đồ 3D tối tĩnh `77s` (`1:24–2:09`, `3:19–3:51`), nhãn năm `1812–1815` không đổi ở đoạn `1941` (`5:33`). |
| **K14** | Short 9:16 | 新潟県を太平洋側へ倒すと東京〜大阪手前 | `69.7s` · `-14.7 LUFS` · `SNR 17.1` | `7.59` / `Dir 6.8` | `84.0%` · **`38.6s`** | `MED` | **`REVISE`** | Hook bản đồ rất tốt nhưng hơi dài lặp (`69.7s` → cắt còn `~52s`), Scene 10 dùng lại map cũ thay vì map toàn quốc, thiếu highlight bờ biển `635km` & ranh `上越・中越・下越`, drone trầm hơi ù. |
| **K11** | Short 9:16 | グリーンランドを赤道へ動かすと14分の1 | `66.6s` · `-14.9 LUFS` · `SNR 17.5` | `5.83` / `Dir 7.4` | `71.5%` · `33.9s` | `LOW` | **`REVISE`** | Scene 9 nói Nga thu nhỏ ở xích đạo nhưng không có animation Nga; Scene 1 trễ `1s` mới kéo + Scene 2 tĩnh `7s`; nhãn `アフリカ大陸` đè sub lúc `0:03.5`. |
| **K10** | Short 9:16 | 500トンなのに水に浮く巨石『石の宝殿』 | `68.0s` · `-14.6 LUFS` · `SNR 22.8` | `5.32` / `Dir 7.6` | `59.2%` · `22.4s` | `LOW` | **`KILL`** | Nửa đầu tư liệu thật tốt, nhưng từ **`0:40` ảnh AI biến dạng hoàn toàn** (thành cột obelisk, thác nước, đá hình rùa...) phá vỡ tính xác thực + ngắt sub gãy ở `0:40`. |
| **K01** | Short 9:16 | 1972年沖縄返還・佐藤栄作の核密約 | `74.4s` · `-14.6 LUFS` · `SNR 21.8` | `5.08` / `Dir 7.4` | `64.0%` · `26.1s` | `LOW` | **`KILL`** | **Lệch niên đại tư liệu nghiêm trọng:** dùng ảnh thành Shuri phục dựng màu `1992` cho năm `1965` (`0:10`), dùng ảnh máy bay ném bom Thế chiến `1945` cho biểu tình `1965` (`0:20`), sót watermark `沖縄県公` (`0:48`), dài `74.4s`, TTS tách tên `若泉・敬`. |
| **K12** | Short 9:16 | 会議で黙って負けた私が、勝ちでした | `64.2s` · `-14.9 LUFS` · `SNR 26.2` | `4.62` / `Dir 6.4` | `27.0%` · `16.1s` | `LOW` | **`KILL`** | **Vẫn dùng giọng anime thiếu nữ (`aivis:まお`)** sai hoàn toàn tệp nữ `38–56` tuổi đêm khuya; bìa cắt cụt tiêu đề (mất vế `勝ちでした。`); mặt người nền đen thui (`0:04`) + đổi áo/lệch cảnh tàu điện. |
| **K13** | Short 9:16 | 20年ぶりに二人きりになった食卓 | `71.8s` · `-15.3 LUFS` · `SNR 22.4` | `4.33` / `Dir 6.4` | `29.0%` · `20.0s` | `LOW` | **`KILL`** | **Lệch giới tính giọng đọc** (giọng nam đọc độc thoại ngôi `私` của vợ) + giọng vợ `50` tuổi vẫn kiểu anime trẻ con; sub tràn khung rách mép phải (`0:44`, `0:52`); mặc tạp dề ra ga Shinkansen (`0:06`) & cười tươi ở cảnh ăn cơm im lặng (`0:14`). |

### Phân Loại Hành Động Đợt 1 (Sẵn Sàng Cho Đợt 2 Với Chuẩn `v7.0`)
- **Nhóm 1 — Đăng test ngay được (hoặc chỉnh siêu nhẹ):** **`K05`** (`0` lỗi nặng, Đạo diễn `8.6/10`), **`K14`** (hook mạnh, xem `38.6s`), **`K11`** (`Dir 7.4`).
- **Nhóm 2 — Đáng vá nhanh rồi đăng (giá trị xem rất cao):** **`K08`** & **`K06`** (2 phim tài liệu dài `6–7` phút có bộ khung cực tốt, chỉ cần sửa đúng 4 từ đọc TTS ở K08, 1 câu `杖/枕` ở K06, bật phụ đề `22–24s` đầu và đổi 2 ảnh lịch sử).
- **Nhóm 3 — KHÔNG nên đăng nguyên trạng (bỏ qua hoặc làm mới ở Đợt 2 bằng `v7.0`):** **`K01`** (sai ảnh lịch sử 1945/1992), **`K10`** (ảnh AI sai hình dáng di tích từ `0:40`), **`K12` & `K13`** (bắt buộc đổi giọng người lớn trầm ấm thay `aivis:まお` & kiểm ảnh Gate 2.5).

---

## 4. Đợt 1 — Vòng Chốt Sau Loạt Bản Vá `Cinema v6.6–v6.9` (`01/01/2027` · `45/45` Tác Tử Nhật + Cloud QC Board)

> **Trạng thái Gate 5 (`01/01/2027`):** Đã hoàn tất kiểm định mù đa phương thức **45/45 tác tử Nhật (`36` Khán giả bản xứ `flash` bật `--use-calibration-notes` + `9` Đạo diễn chuyên kênh `pro`), 0 lỗi**; FFmpeg telemetry + `aggregate` + bảng duyệt 3×3 (`dot1_v69_qc_board.png`) chạy 100% trên GitHub Actions Cloud (`gate5-prep.yml` Run `#53098966424`).
> - **Telemetry kỹ thuật FFmpeg:** **9/9 kênh sạch `0` cờ tự động (`auto_flags=[]`, `NoiseRisk=LOW`)**, `-15.1` đến `-14.6 LUFS`, `True Peak -1.8` đến `-1.5 dBTP`, **`SNR05 = 25.29 – 31.67 dB`** (vượt xa sàn `13.0 dB`!).
> - **Bước nhảy chất lượng so với bản cũ (`v5.1`):** Xóa sổ gần hết nhóm `KILL` cũ (từ `4 KILL` giảm xuống chỉ còn `1 KILL` ở `K13` do đồng hồ AI gãy kim `0:19–0:22` + ảnh tĩnh hội thoại); **Đạo diễn chuyên kênh tăng vọt lên `7.3 – 8.0`** ở `8/9` kênh (`K08 8.0`, `K12 8.0 PASS`, `K05 7.8`, `K10 7.6`, `K01 7.5`, `K13 7.4`, `K06 7.4`, `K11 7.3`).

| Kênh | Bản Render | Thời Lượng / Audio (`SNR05`) | Composite / Panel Med / Dir | Giữ `3s` / `15s` & Watch | Save/Cmt | AI Smell | Gate 5 | Vấn Đề Còn Lại Cần Vá Nhẹ (Từ `report.json`) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **K08** | `v6.6` (`65a0806`) | `415.6s` (`6m56s`) · `-14.6 LUFS` · `28.04 dB` | **`7.23`** / `7.10` / **`Dir 8.0`** | `84.5%` / `76.5%` · **`275.0s`** | **`75%`** | `3.12` | `REVISE` *(Top #1)* | Chỉ dính **1 cờ lỗi chính tả** `立体地図図` (`01:06`, `05:22`) thay vì `立体地形図` + ngắt nhẹ vài từ TTS (`留魂録`, `四杯`, `薩賊`). |
| **K06** | `v6.7` (`0fe360b`) | `341.7s` (`5m42s`) · `-14.9 LUFS` · `26.61 dB` | **`7.21`** / **`7.25`** / `Dir 7.4` | **`88.2%`** / **`79.0%`** · **`214.1s`** | `50%` | `3.45` | `REVISE` *(Top #2)* | `4` lỗi cụ thể: TTS `01:25 高速行軍` / `05:13 退位`, thiếu thẻ Chương 2 & 4, lệch sub `02:58–03:01`, lỗi chữ `銃を枕にした` (`04:46`). |
| **K11** | `v6.8` (`988bd78`) | `69.53s` · `-14.7 LUFS` · `25.29 dB` | **`6.83`** / `6.70` / `Dir 7.3` | `82.0%` / `70.8%` · **`39.1s`** | **`75%`** | `4.88` | `REVISE` | Dòng credit `Natural Earth / AivisSpeech` đè ngang vùng phụ đề suốt clip + Greenland chớp mất `0:00.5–0:01.5` + trùng 3 lớp chữ Frame 0. |
| **K05** | `v6.9` (`f7d2b2c`) | `67.77s` · `-14.6 LUFS` · `30.18 dB` | **`6.47`** / `6.05` / **`Dir 7.8`** | `84.2%` / `61.0%` · **`32.5s`** | **`75%`** | `6.12` | `REVISE` | **`0` cờ nặng!** Còn ~13 tiếng click nhỏ cuối câu TTS + `9月から` hơi dính âm + bổ sung ghi chú giả định vào bảng lưu `0:36`. |
| **K10** | `v6.7` (`0fe360b`) | `71.33s` · `-15.1 LUFS` · `27.74 dB` | **`6.46`** / `5.85` / **`Dir 7.6`** | `84.0%` / `72.0%` · **`32.3s`** | `25%` | `4.88` | `REVISE` | **`0` cờ nặng!** Bỏ trùng tiêu đề & phụ đề `0:00–0:02.8`, thay 2 ảnh AI lộ (`0:24`, `0:40`), chia nhỏ cảnh cuối `9.5s` & thêm SFX trầm. |
| **K14** | `v6.9` (`f7d2b2c`) | `73.03s` · `-14.6 LUFS` · `25.86 dB` | **`6.32`** / `6.20` / `Dir 6.9` | `84.2%` / `71.5%` · **`34.4s`** | `50%` | `4.88` | `REVISE` | Dòng credit đè vào giữa 2 dòng phụ đề (`0:53–0:55`), caption thiếu credit AivisSpeech, cắt gọn từ `73s → ~60s` & tách rõ độ dài `330km` vs hạng diện tích. |
| **K01** | `v6.9` (`f7d2b2c`) | `72.23s` · `-15.0 LUFS` · `27.68 dB` | **`6.25`** / `5.50` / **`Dir 7.5`** | `65.5%` / `44.0%` · `30.0s` | `50%` | `4.75` | `REVISE` | **`0` cờ nặng**, sạch lỗi TTS! Đổi ảnh `0:56` sang bản ký tắt `1969`, bỏ ảnh đô-la màu `0:38`, giảm khoảng đen chết `22%` dưới đáy. |
| **K12** | `v6.8` (`988bd78`) | `67.37s` · `-14.9 LUFS` · `30.65 dB` | **`6.00`** / `5.30` / **`Dir 8.0 (PASS)`** | `69.5%` / `59.5%` · `25.2s` | `0%` | `6.00` | `REVISE` | **`0` cờ nặng**, Đạo diễn cho **`8.0 PASS`** nhờ giọng `Rinne El`! Hạ nhẹ phụ đề khỏi ly nước/tay, đồng nhất nắp chai `0:24` & tăng nhịp cảm xúc TTS. |
| **K13** | `v6.9` (`f7d2b2c`) | `73.47s` · `-15.0 LUFS` · **`31.67 dB`** | **`5.38`** / `4.55` / `Dir 7.4` | `71.5%` / `51.0%` · `28.5s` | `0%` | `6.80` | **`KILL`** | Bắt trúng đồng hồ AI gãy kim (`0:19–0:22`), đổi chỗ ngồi (`0:15→0:25`), cảnh dừng `10s` (`0:38–0:47`), thiếu tiếng tích tắc/khoảng lặng & thoại 2 người không mấp máy miệng. |

### Phân Loại Hành Động Sau Vòng Chốt `v6.6–v6.9`
- **Nhóm A — Sẵn sàng đăng test TikTok 48h ngay (0 cờ nặng, Đạo diễn `7.5–8.0`):** **`K12`** (`Dir 8.0 PASS`), **`K05`** (`Dir 7.8`, `Save/Cmt 75%`), **`K10`** (`Dir 7.6`, `3s 84%`), **`K01`** (`Dir 7.5`, sạch TTS).
- **Nhóm B — Chỉ cần 1 bản vá siêu nhanh (5–10 phút code) là lên `8.0+ PASS`:** **`K08`** (sửa đúng 1 chữ `立体地図図` → `立体地形図` + 2 từ TTS), **`K11` & `K14`** (dời dòng credit ra khỏi vùng phụ đề + fix chớp Greenland `0:00.5`), **`K06`** (sửa 3 từ TTS + thẻ Chương 2/4 + chữ `杖`).
- **Nhóm C — Cần thay cảnh lỗi trước khi đăng:** **`K13`** (đổi đúng 1 cảnh đồng hồ AI `0:19–0:22`, chỉnh đồng nhất chỗ ngồi `0:15`, thêm SFX tích tắc/khoảng lặng).


---

## 5. Đợt 2 — Lô Sản Xuất Chuẩn `Cinema v8.3.3 + Tokyo Studio v8.3.1` (`02/01/2027` · `45/45` Tác Tử Nhật + Vá Cuối 7 Kênh)

> **Trạng thái Gate 5 Round 2 (`02/01/2027`):** Hoàn tất **45/45 tác tử Nhật (`9` Đạo diễn chuyên kênh `inherit` + `36` Khán giả bản xứ `flash`), `0` lỗi**, cộng thêm **1 đợt vá tinh gọn cuối cùng (`commits 3fec7091`, `1a78e75c`, `f0490f81`)** cho toàn bộ 7 kênh có lỗi đọc TTS/credit/map/freeze trước khi xuất file giao tay (`C:\Users\Administrator\Downloads\`).
> - **Nâng cấp lõi Engine đã đẩy lên `main`:**
>   1. `news/sharded.py` (`commit 3b63dd74`): Thay Pass-2 `loudnorm=...:linear=true` (lỗi vòng đệm 3s gây lặp giọng & cụt chữ cuối clip) bằng khuếch đại tuyến tính chuẩn Pass-1 EBU R128 (`volume={gain_db:.2f}dB:precision=float` → `alimiter=limit=0.80`). **Kết quả 9/9 kênh:** `-14.5` đến `-14.3 LUFS`, `-2.3` đến `-1.9 dBTP`, **`0` clicks, `0` lặp giọng cuối, `0` cụt chữ!**
>   2. `news/rekishi.py` (`commits 3b63dd74`, `3fec7091`): Khử toàn bộ HTML entity `&amp;` & chuỗi rác Wikimedia (`artist not identified`, `original uploader`, `No known restrictions...`) sang credit tiếng Nhật gọn trên nền kính mờ.
>   3. `news/chiri.py` (`commit 3b63dd74`): Bỏ chấm trắng giữa biển & tam giác treo trên `dock="top"` và đồng bộ credit `Natural Earth・Esri` cho bản đồ quốc tế (`K14` Cảnh 8 Áo).
> - **Bảng duyệt 3×3:** [`docs/dot2_qc_board.png`](dot2_qc_board.png) · **Verdicts JSON:** [`docs/gate5-verdicts-dot2.json`](gate5-verdicts-dot2.json) · Đã dọn sạch 58 ảnh AI tạm Đợt 2 khỏi `main`.

| Kênh | Định Dạng | Đề Tài Đợt 2 (`2027-01-02`) | Audio (`LUFS` / `SNR05`) | Panel Med / Dir / Comp (R2) | Giữ `3s`/`15s` & Watch | Save/Cmt | Bản Vá Tinh Gọn Cuối (`3fec7091`–`f0490f81`) | Trạng Thái |
| :---: | :---: | :--- | :---: | :---: | :---: | :---: | :--- | :---: |
| **K12** | Short 9:16 | 頼み事を断れない夜——「一度持ち帰りますね」 | `-14.4` / `27.44 dB` | `7.40` / **`Dir 8.2 (PASS)`** / `7.62` | **`89.0%`** · `40.5s` | `50%` | **0 cờ đỏ (PASS ngay R2)** — giữ nguyên bản render đèn bàn ấm `23:30`. | ✅ **ĐÃ GIAO** |
| **K10** | Short 9:16 | 大手町の禁足地「将門塚」GHQの重機横転伝説 | `-14.4` / **`42.41 dB`** | **`8.30`** / `Dir 7.6` / **`8.07`** | `84.5%` · **`48.3s`** | **`100%`** | `0` lỗi đọc TTS (`早速整爾`/`平将門` chuẩn 100%), bản cao điểm nhất Panel. | ✅ **ĐÃ GIAO** |
| **K11** | Short 9:16 | 南北4300kmのチリを欧州へ重ねるとサハラ砂漠まで | `-14.5` / `23.32 dB` | **`8.15`** / `Dir 7.4` / **`7.87`** | **`87.0%`** · `44.4s` | **`100%`** | Đổi `隣国アルゼンチン` → `隣のアルゼンチン` (khử lỗi đọc `にんごく`). | ✅ **ĐÃ GIAO** |
| **K14** | Short 9:16 | 北海道の面積に九州7県＋四国4県が入ってまだ余る | `-14.5` / `23.63 dB` | **`8.35`** / `Dir 7.1` / **`7.87`** | `84.5%` · `45.2s` | **`100%`** | Vá đọc `入りそうか→はいりそうか` + thêm zoom camera mượt `12s` cuối (xóa đứng hình). | ✅ **ĐÃ GIAO** |
| **K05** | Short 9:16 | 世帯年収1000万円「片働き vs 共働き」手取り年51万円差 | `-14.4` / `29.34 dB` | `7.60` / **`Dir 7.8`** / `7.63` | `84.5%` · **`48.4s`** | `75%` | Vá `年51万円→ねん51万円` (xóa khựng `ね、51`) + đồng bộ thẻ Chương 3 `医療費上限も不利`. | ✅ **ĐÃ GIAO** |
| **K06** | Long 16:9 | アヘン戦争——知将・林則徐の追放と大運河封鎖 (`7m07s`) | `-14.5` / **`35.18 dB`** | `7.70` / `Dir 6.8` / `7.57` | `78.0%` (`15s`) · **`317.2s`** | **`100%`** | Vá 3 lỗi đọc TTS (`入れない→はいれない`, `幕末→ばくまつ`, `茶や絹を→ちゃやきぬを`) + `cover_9x16.png`. | ✅ **ĐÃ GIAO** |
| **K13** | Short 9:16 | 新幹線の見送りで気づいた「父とあと何回会えるか」 | `-14.4` / **`34.31 dB`** | `7.65` / `Dir 7.6` / `7.41` | `73.0%` · `41.5s` | `75%` | Vá 3 lỗi đọc (`父から→ちちから`, `同じみかん`, `年に二回→ねんににかい`) + ngắt dòng `三か月余り`. | ✅ **ĐÃ GIAO** |
| **K01** | Short 9:16 | 1989年1月7日「平成」決定、官邸密室の8時間3分 | `-14.5` / `32.67 dB` | **`8.10`** / `Dir 6.4` / `7.37` | `80.8%` · `42.0s` | `75%` | Bỏ Công báo 1999 (`15-2→36-1`), bỏ lặp Kho lưu trữ (`14-3→32-1`), chỉnh `focus_y` chân dung + bỏ dấu phẩy thừa. | ✅ **ĐÃ GIAO** |
| **K08** | Long 16:9 | 日本海海戦「空白の7日間」東郷平八郎と敵前大回頭 (`6m32s`) | `-14.3` / `31.40 dB` | `6.30` / `Dir 6.1` / `6.40` | `78.0%` (`15s`) · `189.9s` | **`100%`** | Vá toàn bộ TTS (`東郷平八郎→とうごうへいはちろう`, `甲板上`, `水雷艇`, `波高し`), sạch credit `&amp;`/Wikimedia, mở pan bản đồ Mũi Hảo Vọng + `cover_9x16.png`. | ✅ **ĐÃ GIAO** |
