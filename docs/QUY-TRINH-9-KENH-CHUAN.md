# 🗼 QUY TRÌNH CHUẨN CHO 9 KÊNH TỰ XÂY (`CINEMA v7.1 + TOKYO STUDIO v7.5`)

> [!IMPORTANT]
> **CẬP NHẬT NÂNG CẤP TOÀN DIỆN (`01/01/2027` — Sau Kiểm Chứng Thực Chiến 45 Tác Tử Đợt 1):**
> - Giữ nguyên kiến trúc **9 Kênh Content Tự Xây (`7 Short 9:16` + `2 Long 16:9`)** + **100% Cloud-First** (không cài nặng local).
> - **4 Nâng Cấp Thực Chiến `v7.1 / v7.5` đã khóa cứng bằng unit test:**
>   1. **Pre-Render Stills Gate (`stills-gate.yml`, ~60 giây trên Cloud):** Kiểm tra toàn bộ `custom.validate` + xuất lưới `stills/sheet.jpg` cho 9 kênh **TRƯỚC** khi bấm render MP4 — triệt tiêu vòng lặp chờ render 15 phút vì lỗi ảnh/validator nhỏ.
>   2. **Gate 5 Tinh Gọn (`--panel-mode lean` = `27` tác tử: `1` Đạo diễn `pro` + `1` Fan ruột + `1` Thánh soi lỗi) + Bơm `stills_sheet.jpg` Độ Phân Giải Cao cho Long `16:9`:** Nhanh gần gấp đôi, nhẹ RAM, **0% báo lỗi giả** (không còn bỏ sót thẻ Chương `2.2s` hay đọc nhầm chữ `立体地形図`).
>   3. **Âm Thanh Cảm Xúc Tầng Engine (`news/voice.py` + `news/render.py`):** Tự chèn khoảng lặng `間` (`0.22s`) trước câu chốt `yellow: true`, khoảng nghỉ đổi người nói (`0.24s` ở K13), `cosine fade 12ms/24ms` diệt 100% click nối câu, và bộ micro-SFX high-pass sạch (`whoosh / pop / chime / tick / swell`) cho đủ 7 kênh Short.
>   4. **Luật Quay Giấu Miệng Ozu/Kore-eda cho `K13`:** Cấm cận mặt trực diện đứng miệng khi có lời thoại `「…」` — ưu tiên góc sau vai, cận tay/đồ vật & độc thoại nội tâm.

---

## 1. Bản Đồ 9 Kênh Tự Xây (1 Kênh = 1 Studio Riêng = 45 Tác Tử Nhật)

| Nhóm | Mã kênh | Style Engine | Thời lượng chuẩn | Đạo diễn chuyên ngành (`9`) |
| :---: | :---: | :--- | :---: | :--- |
| **Short 9:16** | **K01** | `magazine` (Hoàng thất & Chính trị gia Nhật `1860s–2020s`, 100% ảnh thật) | `60–74s` | 黒田誠 (`director_k01_kuroda`) |
| **Short 9:16** | **K05** | `fushi` (Kinh tế thực chiến, Thuế & BHXH Nhật, bảng Yên) | `60–74s` | 森下亮 (`director_k05_morishita`) |
| **Short 9:16** | **K10** | `misuteri` (Bí ẩn Lịch sử, Cấm địa & Cổ vật Nhật) | `60–74s` | 神谷怜 (`director_k10_kamiya`) |
| **Short 9:16** | **K11** | `chiri` (`scope: "world"`, Bản đồ Thế giới + 250 quốc kỳ) | `60–74s` | 早川駿 (`director_k11_hayakawa`) |
| **Short 9:16** | **K12** | `kotoba` (Anime màu nước Tâm lý chữa lành, `voicevox:No.7/アナウンス` ưu tiên hoặc `aivis:まお` pitch `-0.08`) | `60–74s (mục tiêu 60–69s)` | 白石彩乃 (`director_k12_shiraishi`) |
| **Short 9:16** | **K13** | `otona` (Điện ảnh 35mm sáng ấm Gia đình/Vợ chồng, 2 giọng) | `60–74s` | 藤本健太 (`director_k13_fujimoto`) |
| **Short 9:16** | **K14** | `chiri` (`scope: "japan"`, Bản đồ 47 tỉnh Nhật + mặt cắt) | `60–74s` | 吉村拓海 (`director_k14_yoshimura`) |
| **Long 16:9** | **K08** | `rekishi` (`nihonshi`, Tài liệu 8 phút Lịch sử Nhật + bìa `9:16`) | `6–8.5 phút` | 西村正樹 (`director_k08_nishimura`) |
| **Long 16:9** | **K06** | `rekishi` (`sekaishi`, Tài liệu 8 phút Lịch sử Thế giới + bìa `9:16`) | `6–8.5 phút` | 高柳悠人 (`director_k06_takayanagi`) |

---

## 2. Đường Ray 6 Cổng Khép Kín (Mỗi Đợt 9 Video)

| Cổng | Tên Cổng | Công cụ thực thi | Giới hạn nhẹ RAM/CPU | Tiêu chuẩn qua cổng (`PASS`) |
| :---: | :--- | :--- | :---: | :--- |
| **Gate 1** | **Radar Đề Tài & Chống Trùng** | Tra [`DA-LAM.md`](../DA-LAM.md) + kiểm tra chủ đề nóng/tranh luận tại Nhật | Text thuần (`0%` RAM video) | `0%` trùng đề tài cũ, có nút tranh luận/lưu rõ |
| **Gate 2** | **Xưởng Kịch Bản Toàn Diện** *(Giải đấu 3 biên kịch + Chấm mù 5 người Nhật + **Hook Lab 6 phương án** + **Phòng Tranh Luận 6 người** + **Kiểm toán Kana/Fact**)* | `jp_panel_kit.py prepare-tournament` $\rightarrow$ `run_workflow` với [`tools/script_tournament_workflow.py`](../tools/script_tournament_workflow.py) | `max_concurrent=3`, `resume=True` | Chọn bản Quán quân + khóa câu `0.0–3.0s` mạnh nhất + `>= 4/6` muốn comment + `0` bẫy đồng âm TTS |
| **Gate 3** | **Soi Ảnh + Pre-Render Stills Gate (60s Cloud)** | Chạy [`.github/workflows/stills-gate.yml`](../.github/workflows/stills-gate.yml) kiểm định 100% `validate/caption/homophone` + xuất `stills/sheet.jpg` trong ~60s $\rightarrow$ `jp_panel_kit.py prepare-image-qc` / duyệt trực tiếp `sheet.jpg` | **100% Cloud (~60s)** + `max_concurrent=2` | `0` lỗi validator, `0` chữ đè credit/tiêu đề, ảnh AI/tư liệu đạt `must_regenerate_before_render = false` **trước khi render MP4** |
| **Gate 4** | **Render Đám Mây + Cổng Toán Học** | Push `stories/<slug>.json` (`stage: "render"`) + `captions/<slug>.txt` $\rightarrow$ GitHub Actions [`news-video.yml`](../.github/workflows/news-video.yml) chạy cứng [`post_render_gate.py`](../tools/post_render_gate.py) + [`tiktok_preflight.py`](../tools/tiktok_preflight.py) | **100% Cloud GitHub Actions** (`0%` CPU máy) | `-17.5..-12.0 LUFS`, `TP <= -0.5 dBTP`, `SNR05 >= 13.0 dB`, `Frame-0 Δ >= 0.85`, Short `<= 74.5s` (kể cả K01), `0` lỗi `kinsoku`/caption |
| **Gate 5** | **Hội Đồng Đa Phương Thức Phủ 100% Video + Tự Vá + Bảng Duyệt 60s** | `jp_panel_kit.py prepare-blind-jobs --use-calibration-notes` $\rightarrow$ `run_workflow` với [`tools/tokyo_studio_workflow.py`](../tools/tokyo_studio_workflow.py) (chia 3 đợt nhỏ: `K01/K05/K10`, `K11/K12/K13/K14`, `K08/K06`; chấm lại 1 kênh dùng `rerun_candidates=["Kxx"]` bảo toàn 8 kênh còn lại) $\rightarrow$ `jp_panel_kit.py aggregate` $\rightarrow$ [`side_by_side_qc.py`](../tools/side_by_side_qc.py) | **`max_concurrent=2` (Short)**, **`long_max_concurrent=1` (Long 16:9)**, `resume=True` | Short: `Median >= 7.8`, `Dir >= 7.5`, `3s >= 75%`, `Watch >= 18s`, `Save/Cmt >= 40%`, `0` cờ đỏ.<br>Long 16:9: `Median >= 8.0`, `Dir >= 7.8`, `15s >= 75%`, `Watch >= 120s`, `Save/Cmt >= 45%`, phủ kín `0:00 → hết video` (0s khoảng trống) + bìa dọc `cover_9x16.png`, `0` cờ đỏ.<br>Nếu `REVISE`/`KILL`: tự sửa kịch bản/caption theo `top_3_fixes` $\rightarrow$ render lại $\rightarrow$ chấm lại tối đa **2 vòng** rồi giao **Bảng PNG 60s** cho chủ kênh gật đầu |
| **Gate 6** | **Tự Học 48 Giờ Từ TikTok Studio Thật** | Chủ kênh gửi ảnh chụp số liệu 48h $\rightarrow$ `jp_panel_kit.py score-backtest --update-memory` | Nhẹ tức thì | Tự động cập nhật [`docs/CALIBRATION-MEMORY.json`](CALIBRATION-MEMORY.json) (sau đó ghi tổng kết đợt vào [`docs/SCORECARD-9-KENH.md`](SCORECARD-9-KENH.md)) |

---

## 3. Bộ Lệnh Chuẩn Vận Hành (Copy & Chạy — Không Cần Nhớ)

```powershell
# Kiểm tra khóa toàn vẹn hệ thống trước mọi lần push (100% PASS bắt buộc: tokyo_studio_test + cinema_v6_test 12/12):
python tools/tokyo_studio_test.py
python tools/cinema_v6_test.py

# Gate 2 — Đóng gói Giải đấu Kịch bản + Hook Lab + Phòng Tranh Luận + Kiểm toán Kana:
python tools/jp_panel_kit.py prepare-tournament --topics topics.json --out tournament_spec.json
# -> Chạy run_workflow với tools/script_tournament_workflow.py (mặc định max_concurrent=3, resume=True)

# Gate 3 — Soi ảnh trước khi bấm render Cloud:
python tools/jp_panel_kit.py prepare-image-qc --items image_qc_items.json --out image_qc_spec.json
# -> Chạy run_workflow với tools/image_qc_workflow.py (mặc định max_concurrent=2, resume=True)

# Gate 5 — Chuẩn bị gói proxy <=15MB + stills_sheet.jpg trên Cloud (`gate5-prep.yml` mode=prepare, panel_mode=lean 27 tác tử hoặc full 45 tác tử):
python tools/jp_panel_kit.py prepare-blind-jobs --packets-dir <dir>/packets --out <dir>/blind_jobs.json --panel-mode lean --use-calibration-notes
# -> Chạy run_workflow với tools/tokyo_studio_workflow.py theo 3 đợt nhỏ:
#    Wave A: candidate_ids=["K01","K05","K10"], max_concurrent=2
#    Wave B: candidate_ids=["K11","K12","K13","K14"], max_concurrent=2
#    Wave C: candidate_ids=["K08","K06"], long_max_concurrent=1

# Tổng hợp điểm đúng chuẩn Short vs Long & xuất Bảng Duyệt 60 Giây (PNG):
python tools/jp_panel_kit.py aggregate --verdicts <dir>/verdicts.json --out <dir>/report.json
python tools/side_by_side_qc.py --packets-dir <dir>/packets --report <dir>/report.json --out <dir>/qc_board.png

# Gate 6 — Nạp số liệu thật TikTok Studio sau 48h vào bộ nhớ tự học:
python tools/jp_panel_kit.py score-backtest --verdicts <dir>/verdicts.json --truth <dir>/truth_48h.json --out <dir>/backtest.json --update-memory
```

---

## 4. Luật Bảo Vệ Phần Cứng Máy Cục Bộ (16 GB RAM / 4 Nhân)

1. **Tuyệt đối không chạy `parallel` không giới hạn** cho tác vụ mở `video.mp4` — luôn giữ mặc định `max_concurrent=2` (Short) và `long_max_concurrent=1` (Long 16:9).
2. **Chia 3 đợt nhỏ (`Wave A / B / C`)** khi chạy Gate 5 để trình duyệt UI của Antigravity không giữ cùng lúc 45 thẻ media trong RAM.
3. Mọi workflow (`Gate 2`, `Gate 3`, `Gate 5`) đều bật sẵn **`resume=True`** và lưu checkpoint sau từng tác tử — có dừng giữa chừng cũng không bao giờ mất tiến độ.
