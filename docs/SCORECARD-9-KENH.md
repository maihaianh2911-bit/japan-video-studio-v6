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
