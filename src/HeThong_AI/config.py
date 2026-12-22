# ==============================================================================
# FILE CẤU HÌNH HỆ THỐNG PYTHON
# ==============================================================================

# --- CẤU HÌNH KẾT NỐI ĐẾN ESP32 ---
# >>> HÃY SỬA IP NÀY SAU KHI NẠP CODE CHO ESP32 VÀ XEM TRÊN SERIAL MONITOR <<<
IP_ESP32 = "192.168.0.114"  # Ví dụ: "192.168.0.105"
CONG_ESP32 = 80
DUONG_DAN_DU_LIEU = "/data"
TEN_THAM_SO = "value"
# URL đầy đủ để gửi dữ liệu
URL_ESP32 = f"http://{IP_ESP32}:{CONG_ESP32}{DUONG_DAN_DU_LIEU}"

# --- CẤU HÌNH AI VÀ CAMERA ---
DUONG_DAN_MO_HINH = "best.pt"  # Đảm bảo file này nằm cùng thư mục

# Ngưỡng tin cậy để vẽ khung (ví dụ 0.5 là 50% chắc chắn)
NGUONG_PHAT_HIEN = 0.5

# Ngưỡng tin cậy ĐỂ GỬI sang ESP32 (cần cao hơn để tránh gửi sai)
NGUONG_GUI_DI = 0.85

# Bộ giải mã QR trên vùng crop: "wechat" (OpenCV contrib) hoặc "pyzbar" (cách cũ)
BO_GIAI_MA = "wechat"

# Khi WeChat không đọc được thì thử thêm pyzbar (Otsu) trên cùng crop.
# Đo offline: chỉ cứu thêm 9/2.450 lần thử nên mặc định tắt.
DU_PHONG_PYZBAR = False

# Thời gian chờ giữa các lần gửi lại CÙNG MỘT loại (giây) để tránh spam
THOI_GIAN_CHO_GUI = 1.5

# Chỉ số của webcam nhìn xuống băng tải (0 hoặc 1). Windows có thể đổi thứ tự khi
# cắm/rút webcam; nếu dashboard hiện nhầm camera laptop thì đổi số này.
# Đo ngày 22/12/2026: 0 = webcam USB, 1 = camera laptop.
CHI_SO_CAMERA = 0

# Độ phân giải Camera
CHIEU_RONG_KHUNG = 640
CHIEU_CAO_KHUNG = 480
