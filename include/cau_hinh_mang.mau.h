// MẪU cấu hình mạng cho ESP32.
// Chép file này thành "cau_hinh_mang.h" (cùng thư mục) rồi điền thông tin thật.
// File cau_hinh_mang.h KHÔNG được đưa lên GitHub (đã có trong .gitignore).
#ifndef CAU_HINH_MANG_H
#define CAU_HINH_MANG_H

#define WIFI_SSID      "TEN_WIFI"
#define WIFI_MAT_KHAU  "MAT_KHAU_WIFI"

// Địa chỉ máy tính chạy Mosquitto trong mạng WiFi trên (xem bằng lệnh ipconfig)
#define MQTT_BROKER_IP "192.168.1.11"

// Tên máy tính (lệnh hostname). Nếu IP trên không kết nối được, ESP32 sẽ tự tìm
// máy tính theo tên này qua mDNS. Để "" nếu không dùng.
#define MQTT_BROKER_TEN_MAY ""

#endif
