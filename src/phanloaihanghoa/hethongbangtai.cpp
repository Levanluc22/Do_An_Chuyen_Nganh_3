#include "hethongbangtai.h"

// --- ĐỊNH NGHĨA 2 ĐÈN LED (Giữ lại nếu bạn cần báo nguồn) ---
const int ledPin = 16;
const int ledPin2 = 17;

// --- CẤU HÌNH PWM CHO ESP32 ---
const int tan_so_PWM = 30000;
const int kenh_PWM = 0;
const int do_phan_giai_PWM = 8;

void initHeThongBangTai() {
  // Bật 2 đèn LED báo hiệu
  pinMode(ledPin, OUTPUT); digitalWrite(ledPin, HIGH);
  pinMode(ledPin2, OUTPUT); digitalWrite(ledPin2, HIGH);

  // Cấu hình chân điều khiển động cơ
  pinMode(IN1_PIN, OUTPUT);
  pinMode(IN2_PIN, OUTPUT);
  pinMode(ENA_PIN, OUTPUT);

  // Cấu hình PWM cho chân ENA
  // Lưu ý: Nếu dùng ESP32 Core phiên bản cũ (2.x) mà lỗi dòng này,
  // hãy báo lại để tôi đổi hàm khác.
  // Thiết lập channel PWM rồi gắn pin vào channel (API ESP32 LEDC)
  ledcSetup(kenh_PWM, tan_so_PWM, do_phan_giai_PWM);
  ledcAttachPin(ENA_PIN, kenh_PWM);

  // Đảm bảo băng tải dừng khi khởi động
  ledcWrite(kenh_PWM, 0);
}

void dungBangTai() {
  digitalWrite(IN1_PIN, LOW);
  digitalWrite(IN2_PIN, LOW);
  ledcWrite(kenh_PWM, 0);
}

void chayBangTai() {
  // Cấu hình chiều quay (Đảo LOW/HIGH nếu bị ngược)
  digitalWrite(IN1_PIN, LOW);
  digitalWrite(IN2_PIN, HIGH);
  // Ghi tốc độ chạy
  ledcWrite(kenh_PWM, TOC_DO_BANG_TAI);
}