#ifndef CONG_CAU_HINH_H
#define CONG_CAU_HINH_H

// Cổng cấu hình của ESP32:
//   - ESP32 luôn phát một mạng WiFi riêng (AP_SSID). Vào mạng đó rồi mở http://192.168.4.1
//   - Trên trang web: chọn WiFi lân cận cho ESP32 kết nối, đổi địa chỉ máy tính chạy MQTT,
//     và nạp firmware mới (.bin) ngay trên trình duyệt, không cần cáp USB.
//   - Khi ESP32 đã vào WiFi, trang này cũng mở được qua IP của ESP32 trong mạng đó
//     (khi đó phải đăng nhập: tài khoản "admin", mật khẩu = mật khẩu của mạng AP).

#include <Arduino.h>

struct CauHinhMang {
  char ssid[33];
  char mat_khau[65];
  char mqtt_ip[40];
  char mqtt_ten_may[40];
};

// Mạng đang dùng. ESP32 lưu tối đa 5 mạng trong flash (NVS) và tự chọn mạng đang có sóng;
// chưa lưu lần nào thì lấy mạng khai báo trong cau_hinh_mang.h.
extern CauHinhMang cau_hinh;

// dung_an_toan: được gọi ngay trước khi ghi firmware / khởi động lại (dừng băng tải, khóa cảm biến)
// ghi_trang_thai: ghi các trường JSON của hệ thống (không có dấu ngoặc nhọn) vào bộ đệm
void khoiTaoCongCauHinh(void (*dung_an_toan)(), void (*ghi_trang_thai)(char* bo_dem, size_t kich_thuoc));

// Gọi liên tục trong loop(): phục vụ trang web và tự kết nối / kết nối lại WiFi
void xuLyCongCauHinh();

bool wifiDaVao();   // ESP32 đang ở trong mạng WiFi (chế độ trạm)

#endif
