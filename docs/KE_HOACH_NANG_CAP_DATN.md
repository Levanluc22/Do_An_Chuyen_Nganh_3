# Kế hoạch nâng cấp ĐATN: Băng tải phân loại hộp hàng bằng QR code + AI + cánh tay robot

Sinh viên: Lê Văn Lực (22IT166) · GVHD: TS. Dương Hữu Ái · Cập nhật lần cuối: 17/12/2026

## 1. Mốc thời gian

| Ngày | Việc | Ghi chú |
|---|---|---|
| Chủ nhật 20/12 | Nộp báo cáo mềm | **Bắt buộc có kết quả thực nghiệm** |
| Thứ Sáu 25/12 | Nộp báo cáo cứng | Có thể bổ sung/sửa số liệu so với bản mềm |
| Thứ Hai 04/01 | Bảo vệ chính thức | Demo phần cứng |

## 2. Hiện trạng (bản bảo vệ ĐACN3, commit `658e706`, nhánh `Luc22it166`)

- PC Windows (Acer Nitro 5) chạy: YOLO (`best.pt`) + bộ giải mã WeChat QR + Flask (cổng 5000) + Mosquitto (1883, WebSocket 9001).
- ESP32: 3 task FreeRTOS (MQTT, Logic, Cánh tay), 1 cảm biến E18-D80NK (GPIO13, ngắt), L298N, PCA9685 + 4 servo (đế, vai, khuỷu, kẹp).
- Luồng: camera → YOLO khoanh QR → bộ giải mã WeChat QR đọc → bỏ phiếu (≥2) → MQTT `QR_A|B|C` → ESP32 xếp hàng đợi FIFO → E18 kích hoạt → ghép lệnh → robot gắp → băng tải chạy lại.

Điểm yếu cần xử lý:
1. Ghép camera với cảm biến chỉ theo thứ tự FIFO, không có ID, dễ lệch pha mà không phát hiện.
2. Hàng không rõ loại chỉ là hệ quả của timeout 500 ms, chưa là một trạng thái có tên và không được đếm.
3. YOLO đang học thuộc 3 mẫu QR (A/B/C), trong khi bộ giải mã mới đọc nội dung.
4. Chưa có dữ liệu hàng lỗi, chưa có số đo thực nghiệm toàn hệ thống.
5. Khi mất kết nối PC/broker, ESP32 không có trạng thái an toàn.

## 3. Chính sách phân loại mới (nguyên tắc công nghiệp: mặc định an toàn)

Chỉ hộp được **xác nhận tốt một cách tích cực** mới vào thùng sản phẩm. Mọi trường hợp còn lại vào nhánh ngoại lệ. Lỗi có ưu tiên cao hơn QR.

| Phát hiện lỗi | Giải mã QR | Kết quả | Đích đến |
|---|---|---|---|
| Có | bất kỳ | REJECT_DEFECT | Cánh tay gắp vào **thùng lỗi** (vị trí thùng C cũ) |
| Không | hợp lệ: A | PASS_A | Cánh tay gắp vào thùng A |
| Không | hợp lệ: B | PASS_B | Cánh tay gắp vào thùng B |
| Không | ra nội dung không thuộc A/B | UNKNOWN_CODE | Trôi xuống **cuối băng tải** |
| Không | không đọc được | NO_READ | Trôi xuống **cuối băng tải** |

Với 1 cánh tay: cơ cấu tác động chỉ xử lý các nhánh cần quyết định (A, B, lỗi); nhánh mặc định đi thẳng không cần tác động.

## 4. Dữ liệu và mô hình

- YOLO còn **2 lớp**: `0 = qr`, `1 = defect`. Nội dung QR (A/B) do bộ giải mã WeChat QR đọc, không do YOLO phân loại.
- Dữ liệu cũ (350 ảnh): gộp A/B/C thành `qr` bằng script, loại 2 box lỗi, xóa chữ "Zoom/Saved" chồng trên ảnh, chia theo khối liên tiếp. Chúng cũng đóng vai trò ví dụ "hộp tốt".
- Dữ liệu mới: hộp rách, móp, hộp tốt, hộp úp QR, băng tải trống; ảnh gốc không chồng chữ; chia tập theo **phiên chụp**.
- Chi tiết: xem `docs/QUY_TRINH_CHUAN_BI_DU_LIEU.md`.

## 5. Cơ chế công nghiệp đưa vào

1. **ID cho từng hộp + ghép theo cửa sổ thời gian**: băng tải tốc độ cố định nên hộp đến E18 trong khoảng [t_min, t_max] sau quyết định; lệnh quá hạn bị xóa; hộp đến mà không có lệnh hợp lệ thì thành NO_READ.
2. **Bỏ phiếu nhiều khung hình** theo từng hộp; ngưỡng bất đối xứng (nhạy với lỗi, chặt với mã QR).
3. **Trạng thái an toàn**: MQTT Last Will + heartbeat; mất PC thì ESP32 không gắp, cho trôi hết.
4. **Nhật ký sự kiện** mỗi hộp (ID, thời gian, kết quả giải mã, độ tin cậy, quyết định, kết quả gắp).
5. **Chỉ số chuẩn**: tỉ lệ đọc được, độ chính xác phân loại, tỉ lệ bỏ sót hàng lỗi, tỉ lệ loại nhầm hàng tốt, hộp/phút.
6. **OTA**: nạp firmware qua WiFi để rút ngắn vòng lặp phát triển.

## 6. Phạm vi

- **Bắt buộc**: dữ liệu v2 + train lại; bộ quyết định 5 kết quả ở PC; ESP32 xử lý ID/cửa sổ thời gian (+ trạng thái an toàn nếu kịp); bảng thí nghiệm.
- **Nếu còn thời gian**: SQLite + biểu đồ trên dashboard.
- **Bỏ**: động học robot, Jetson Nano, Cloud.

## 7. Lịch rút gọn đến 20/12 và điểm kiểm

| Thời điểm | Việc |
|---|---|
| Thứ Năm 17/12 tối | Nạp OTA lần đầu bằng USB và thử OTA; làm hộp lỗi; chụp phiên P1 |
| Thứ Sáu 18/12 sáng | Chụp P2, P3 (val), P4 (test); gán nhãn |
| Thứ Sáu 18/12 chiều | Chạy script chuẩn bị dataset; train trên Colab; viết bộ quyết định PC + firmware ID |
| **Điểm kiểm 18/12 22:00** | Có `best.pt` v2 chưa? Nếu chưa: thí nghiệm hệ thống chỉ làm A/B/NO_READ/UNKNOWN_CODE, phần hộp lỗi báo cáo bằng kết quả trên tập test ảnh |
| Thứ Bảy 19/12 | Tích hợp; chạy thí nghiệm (6 kịch bản × 20 lượt); chụp ảnh/biểu đồ |
| Chủ nhật 20/12 sáng | Hoàn thiện báo cáo mềm, nộp |

## 8. Kịch bản thực nghiệm cho báo cáo (mỗi kịch bản 20 lượt)

| # | Kịch bản | Kết quả mong đợi |
|---|---|---|
| 1 | Hộp A tốt, QR rõ | PASS_A, thùng A |
| 2 | Hộp B tốt, QR rõ | PASS_B, thùng B |
| 3 | Hộp rách (QR vẫn đọc được) | REJECT_DEFECT, thùng lỗi |
| 4 | Hộp móp | REJECT_DEFECT, thùng lỗi |
| 5 | Hộp tốt úp mặt QR xuống | NO_READ, cuối băng tải |
| 6 | QR nội dung lạ (dùng các hộp QR "C" cũ) | UNKNOWN_CODE, cuối băng tải |

Số liệu ghi nhận: độ chính xác từng kịch bản, tỉ lệ bỏ sót hàng lỗi, tỉ lệ loại nhầm hàng tốt, tỉ lệ đọc được ở lần quét đầu, thời gian một chu kỳ gắp, số hộp/phút. Với n = 20 nên kèm khoảng tin cậy 95% (Wilson), và nêu rõ cỡ mẫu nhỏ.

## 9. Giới hạn cần ghi thẳng vào báo cáo

- Camera nhìn từ trên xuống nên **móp nhẹ rất khó phát hiện**; rách và biến dạng rõ dễ hơn.
- Dữ liệu chụp trong một phòng thí nghiệm, ánh sáng gần như cố định, số hộp lỗi hữu hạn.
- Nút thắt thông lượng là cánh tay (khoảng 5 đến 6 giây mỗi lần gắp).
- Chỉ 1 cảm biến nên chưa đếm được hộp đi qua camera mà không tới vị trí gắp.

## 10. Tiến độ

- [x] Lưu kế hoạch (tài liệu này).
- [x] OTA: đã viết mã trong `src/main.cpp` và env `esp32dev_ota` trong `platformio.ini`. **Chưa biên dịch và chưa thử trên phần cứng.**
- [x] `tools/thu_thap_du_lieu.py` (chụp ảnh gốc theo phiên) và `tools/chuan_bi_dataset.py` (đã chạy thử trên 350 ảnh thật và trên dữ liệu giả).
- [ ] Chụp dữ liệu mới, gán nhãn, train v2.
- [ ] Bộ quyết định 5 kết quả (PC) và firmware ID/cửa sổ thời gian (ESP32).
- [ ] Thí nghiệm, viết báo cáo.
