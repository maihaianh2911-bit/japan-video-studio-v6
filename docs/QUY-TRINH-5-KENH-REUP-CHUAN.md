# 🎬 QUY TRÌNH CHUẨN ĐÓNG BĂNG CHO 5 KÊNH REUP (`REUP STUDIO v1.0 — FROZEN SPEC`)

> [!IMPORTANT]
> **TRẠNG THÁI: ĐÃ ĐÓNG BĂNG KIẾN TRÚC CHO 3 ĐỢT ĐĂNG THẬT LIÊN TIẾP (`15 VIDEO`)**
> - Tài liệu này là **Nguồn Sự Thật Duy Nhất** cho **5 Kênh Transformative Commentary Reup (`R01..R05`)** — tách biệt sạch sẽ với 9 kênh Tự Xây ([`docs/QUY-TRINH-9-KENH-CHUAN.md`](QUY-TRINH-9-KENH-CHUAN.md)).
> - **Phân công vai trò cứng:** Chủ kênh **CHỈ làm đúng 2 việc**: (1) tải clip thô từ link AI gợi ý bỏ vào `reup_inbox/{1..5}`, và (2) nhận **1 bản thành phẩm cuối đã qua đủ cổng chấm điểm** để đăng (+ gửi ảnh 48h TikTok Studio). **Mọi khâu ở giữa (chọn góc, đấu kịch bản, đấu Hook từng Part, quyết định dùng `<= 5s` âm gốc hay `0%`, chia Part, ghép `beats`, dựng Cloud, chấm mù 25 tác tử & tự sửa) là 100% việc của AI + Hội đồng Nhật!**

---

## 1. Bản Đồ 5 Kênh Reup Chuẩn (`5` Đạo Diễn + `20` Khán Giả = `25` Tác Tử Nhật)

| Mã | Kênh | Thư mục `reup_inbox` | Giọng đọc mặc định | Tường lửa đặc thù |
| :---: | :--- | :--- | :--- | :--- |
| **R01** | **Hollywood / US Drama 考察** | `1_hollywood_kousatsu` | `VOICEVOX:青山龍星` | Live-action Âu-Mỹ `100%` |
| **R02** | **K-Drama / Netflix 考察** | `2_kdrama_kousatsu` | `VOICEVOX:青山龍星` | Drama Hàn / Netflix giàu kịch tính |
| **R03** | **Western / Pixar 3D 考察** | `3_pixar3d_kousatsu` | `VOICEVOX:青山龍星` | **CẤM TUYỆT ĐỐI `0%` ANIME NHẬT** *(khóa cứng trong code `JP_ANIME_TABOO_RE`)* |
| **R04** | **Animal Rescue Story** | `4_animal_rescue` | `aivis:まお/おちつき` | Giải cứu động vật thật, `0%` ảnh tĩnh |
| **R05** | **Humanist Courtroom & True Story** | `5_courtroom_truestory` | `VOICEVOX:青山龍星` | Phiên tòa nhân văn & kỳ tích đời thật |

---

## 2. 4 Luật Cốt Lõi Khóa Cứng Của `Reup Studio v1.0`

1. **Độ dài tự do trọn ý (`>= 60s`, KHÔNG giới hạn trần) & Chia Part có Hook riêng:**
   - Cắt sao cho **trọn 1 ý / trọn 1 mạch kịch tính** (`60s`, `90s`, `150s`... đều được, miễn `>= 60s` cho video chính thức).
   - Nếu nguồn dài $\rightarrow$ tự chia thành **`Part 1`, `Part 2`, ...** tại điểm cao trào lơ lửng (**cliffhanger**), gắn `part_badge`, và **MỖI PART ĐỀU BẮT BUỘC CÓ HOOK `0.0–3.0s` RIÊNG** (cấm mở kiểu *"パート2です"* / *"前回の続き"*).
2. **Âm thanh gốc lai cho Hook (`orig_audio: true`, KHÓA CỨNG `<= 5.0 giây`):**
   - Chỉ dùng khi giọng thật diễn viên / thẩm phán / động vật thật sự tạo cú đấm cảm xúc mạnh hơn TTS (do **Hook Lab** chấm chọn, không ép bừa!), cắt bám sát word-timestamp của Whisper để không cụt chữ đầu/cuối.
   - BGM tự động trễ qua hết đoạn `orig_audio` rồi mới fade-in mượt (`bgm_delay_sec`); sau mốc `<= 5.0s` (hoặc từ `0.0s` nếu không dùng) **tắt `100%` âm gốc (`0%`)**.
3. **Broadcast Audio sạch + Phụ đề sắc nét:**
   - Chuẩn hóa **`-14.5 dBFS / -14.5 LUFS`**, BGM sạch **`-33.5 dB`** (`SNR05 >= 13.0 dB`), tự chạy `sanitize_spoken_ja` diệt lỗi đọc nhầm TTS, mỗi beat giữ gọn **`<= 28` chữ Nhật** để chữ Skia luôn to đều.
4. **Tường lửa Chống Trùng Lặp & Bản Quyền:**
   - Tổng footage dùng **`<= 1/3` (`<= 35%`)** nguồn, lát cắt **`<= 3.5s`**, nhảy phi tuyến `>= 40%`, `Live-Motion Guard` (`0%` ảnh tĩnh giả video), cắt/che sạch `100%` hardsub & logo gốc, và **`0%` Japanese Anime** trên `R03`.

---

## 3. Đường Ray 6 Cổng Khép Kín (`Gate R0 → Gate R5`)

| Cổng | Tên Cổng | Công cụ thực thi | Tải máy cục bộ | Ngưỡng qua cổng (`PASS`) |
| :---: | :--- | :--- | :---: | :--- |
| **Gate R0** | **AI Săn Nguồn & Gửi Link Tải** | AI tìm clip hot theo 5 ngách, kiểm trùng [`DA-LAM-REUP.md`](../DA-LAM-REUP.md), gửi link cho chủ kênh tải vào `reup_inbox/{1..5}` | `0%` RAM | `0%` trùng cũ, nguồn đủ dài (`>= 3×` độ dài cần cắt) |
| **Gate R1** | **Quét Nguồn Trên Cloud (`transcribe`)** | `python tools/reup_dispatch.py transcribe` $\rightarrow$ `_transcript.json`, `_frames.jpg`, `_timeline.jpg` | **100% Cloud** | Tự đo tọa độ cắt/che `100%` hardsub & chặn Anime Nhật |
| **Gate R2** | **Xưởng Kịch Bản + Multi-Part Hook Lab + Tranh Luận/Kana** | `reup_studio_kit.py prepare-script-tournament` $\rightarrow$ `run_workflow` với [`tools/reup_script_workflow.py`](../tools/reup_script_workflow.py) | `max_concurrent=3`, `resume=True` *(Text thuần)* | AI tự đấu 3 biên kịch, chọn Quán quân, chốt số Part, chọn Hook từng Part (có/không `<= 5s` âm gốc), chống `0 comment`, xuất `spec.json` |
| **Gate R3** | **Render Cloud (`1080×1920`)** | `python tools/reup_dispatch.py render` ([`reup-video.yml`](../.github/workflows/reup-video.yml) + [`reup_pipeline.py`](../tools/reup_pipeline.py)) | **100% Cloud** | Qua `Live-Motion Guard`, `<= 5s` orig_audio cap, `0%` JP Anime (`R03`), xuất `_jp.mp4`, `_sheet.jpg`, `_beats_qc.jpg` |
| **Gate R4** | **Tokyo Studio Reup (25 Tác Tử) + Proxy nhẹ + Tự Vá** | `reup_studio_kit.py prepare-audit-jobs` *(tự nén `qc_video.mp4 <= 32 MB`)* $\rightarrow$ `run_workflow` với [`tools/reup_audit_workflow.py`](../tools/reup_audit_workflow.py) $\rightarrow$ `aggregate` | **`max_concurrent=2`**, `resume=True` | `Median >= 7.8`, `Dir >= 7.5`, `3s >= 75%`, `Watch >= 20s`, `Save/Cmt >= 40%`, `Unoriginal Risk != HIGH`, `copyright_safe = true`, `0` lỗi khớp hình–thoại trên `_beats_qc.jpg`. Tự vá tối đa 2 vòng trước khi giao bản cuối |
| **Gate R5** | **Tự Học 48h TikTok Studio Reup** | Nạp số liệu 48h vào [`docs/CALIBRATION-MEMORY-REUP.json`](CALIBRATION-MEMORY-REUP.json) & [`docs/SCORECARD-5-REUP.md`](SCORECARD-5-REUP.md) | Nhẹ tức thì | Theo dõi `Views / Watch / Comment / Part 1→2` & **`0% Unoriginal Flag`** |

---

## 4. Bộ Lệnh Chuẩn Vận Hành

```powershell
# Kiểm tra khóa toàn vẹn bộ Reup (18/18 PASS bắt buộc):
python tools/reup_test.py

# Gate R1 — Quét nguồn trên Cloud:
python tools/reup_dispatch.py transcribe --input "<path_raw.mp4>" --job-id <job_id>

# Gate R2 — Đóng gói giải đấu kịch bản + Multi-Part Hook Lab + Tranh luận:
python tools/reup_studio_kit.py prepare-script-tournament --items reup_items.json --out reup_r2_spec.json
# -> Chạy run_workflow với tools/reup_script_workflow.py (max_concurrent=3, resume=True)

# Gate R3 — Render 1080x1920 trên Cloud:
python tools/reup_dispatch.py render --spec <job_id>_spec.json --job-id <job_id> --out "C:\Users\Administrator\Downloads\reup_done\<out>.mp4"

# Gate R4 — Tạo proxy <=32MB & chấm mù bằng 5 Studio Reup (25 tác tử):
python tools/reup_studio_kit.py prepare-audit-jobs --packets-dir <dir>/packets --out <dir>/reup_jobs.json
# -> Chạy run_workflow với tools/reup_audit_workflow.py (max_concurrent=2, resume=True)
python tools/reup_studio_kit.py aggregate --verdicts <dir>/reup_verdicts.json --out <dir>/reup_report.json
```
