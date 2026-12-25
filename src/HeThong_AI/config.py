import os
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

# --- Theo dõi hộp trong khung hình (theo_doi_hop.py) ---
# Hộp đi từ phải sang trái trong ảnh (-1); nếu lắp camera ngược lại thì đổi thành +1.
HUONG_BANG_TAI = -1
# Vạch gửi: nhãn được gửi cho ESP32 đúng lúc tâm mã QR đi qua hoành độ này (pixel, ảnh rộng 640).
# Đặt gần mép ra nhưng mã vẫn còn nằm trọn trong ảnh để kịp đọc thêm vài khung hình.
VACH_GUI_X = 240

# Cửa sổ "tuổi nhãn" (ms băng tải chạy từ lúc mã qua vạch gửi tới lúc hộp chạm cảm biến).
# main.py gửi hai số này cho ESP32 mỗi lần khởi động. (0, 0) = tắt kiểm tra: ESP32 chỉ dựa vào
# thứ tự hàng đợi. PHẢI ĐO trên băng tải thật rồi mới đặt (xem topic .../nhatky, trường "tuoi").
# Đo 25/12/2026 (tốc độ 170, có đèn):
#   - hộp mã tốt được gắp: tuổi 989-1591 ms (17 lần; 16 lần trong khoảng 1149-1591)
#   - hộp không mã đi ngay trước hộp mã tốt: nhãn của hộp sau lúc đó mới 40-697 ms (8 lần)
# Đổi tốc độ băng tải hoặc dời camera/cảm biến thì phải đo lại.
CUA_SO_TUOI_NHAN_MS = (850, 1900)

# Lưu lại mọi khung hình có vật thể YOLO nhìn thấy (ảnh gốc và ảnh đã vẽ khung) để chẩn đoán
# và gom ảnh hộp lỗi. Tốn ổ đĩa khi chạy lâu: xong việc thì đặt False.
LUU_ANH_CHAN_DOAN = True
THU_MUC_ANH_CHAN_DOAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "RAW", "chan_doan")

# Dừng-để-đọc: ngay khi một mã QR ló vào khung hình, camera nhờ ESP32 dừng băng tải ngần này ms
# để chụp được ảnh đứng yên (ảnh lúc băng tải chạy bị nhòe). 0 = tắt.
# Đo 25/12/2026: không có bước này, 3/9 lượt hộp mã B trôi qua mà không đọc được khung nào.
TAM_DUNG_DOC_MA_MS = 500
# Chỉ xin dừng khi tâm mã còn cách vạch gửi ít nhất ngần này pixel (tức mã mới vào khung hình).
VUNG_XIN_DUNG_PX = 180
