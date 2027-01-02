# KÊNH 17 (`style: "chiri"`, `scope: "bousai"`, `theme: "bousai"` — `Map Engine v9.0` · Ngách `5A`) — Bản Đồ Thiên Tai · Thời Tiết · Địa Chất Nhật Bản (`日本の地形・防災・気象マップ`)

> **Tham chiếu khoa học:** Dữ liệu mở chính thức từ `国土地理院` (DEM độ cao), `防災科研 J-SHIS` (đứt gãy hoạt động `japan_faults.json.gz`), và `気象庁` (khí tượng & thủy văn).
> **Cam kết đạo đức & an toàn cộng đồng:** **100% giải mã cơ chế tự nhiên & tri thức phòng chống (`仕組み × 防災`)**, tuyệt đối **CẤM** bịa dự đoán động đất/thiên tai gây hoang mang (`custom.py` chặn cứng!).

## Thông số khóa cứng (`Map Engine v9.0`)
- **Style / Theme:** `"style": "chiri"`, `"chiri": {"scope": "bousai", "theme": "bousai"}`
- **Giọng đọc độc quyền:** `aivis:Morioki/ノーマル` (`speed: 1.15`, `line_pause: 0.18`, `scene_pause: 0.28`)
- **BGM:** `music:file:stories/media/music/kagaku-scifi-tension.mp3` (`volume: 0.20`, kiểm chứng `SNR05 > 30 dB`)
- **Vũ khí thị giác:** Bản đồ radar địa hình 3D tối + đường đứt gãy rực sáng (`faults`) + sóng địa chấn P/S (`quakes`) + luồng gió/hải lưu động (`streamlines`) + mô phỏng mực nước theo độ cao DEM thật (`flood_from` → `flood_to`) + sơ đồ mặt cắt địa chất/khí hậu 2D (`diagram_inset`).
- **Credit bắt buộc:** `出典：国土地理院・防災科研J-SHIS・気象庁資料より作成`.
- **Thời lượng chuẩn CRP:** `64–74s`.
