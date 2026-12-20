#include "hethongbangtai.h"
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

const int tan_so_PWM = 30000;
const int kenh_PWM = 0;
const int do_phan_giai_PWM = 8;

void initHeThongBangTai() {
  pinMode(IN1_PIN, OUTPUT);
  pinMode(IN2_PIN, OUTPUT);
  pinMode(ENA_PIN, OUTPUT);

  ledcSetup(kenh_PWM, tan_so_PWM, do_phan_giai_PWM);
  ledcAttachPin(ENA_PIN, kenh_PWM);

  ledcWrite(kenh_PWM, 0); 
}

void dungBangTai() {
  digitalWrite(IN1_PIN, LOW);
  digitalWrite(IN2_PIN, LOW);
  ledcWrite(kenh_PWM, 0);
}

void chayBangTai() {
  digitalWrite(IN1_PIN, LOW);
  digitalWrite(IN2_PIN, HIGH);

  // Tăng tốc dần thay vì cấp ngay toàn bộ: giảm xung dòng khởi động trên L298N và nguồn
  const int so_buoc = 10;
  for (int i = 1; i <= so_buoc; i++) {
    ledcWrite(kenh_PWM, TOC_DO_BANG_TAI * i / so_buoc);
    vTaskDelay(pdMS_TO_TICKS(THOI_GIAN_TANG_TOC_MS / so_buoc));
  }
}