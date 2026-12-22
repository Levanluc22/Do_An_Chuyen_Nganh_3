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

  // Động cơ đứng yên cần lực lớn hơn lúc đang quay (ma sát nghỉ): cấp mạnh một nhịp ngắn
  // để băng tải bắt đầu chuyển động, rồi hạ về tốc độ chạy. Đo thực tế 22/12/2026: chỉ cấp
  // TOC_DO_BANG_TAI từ đầu thì băng tải không tự khởi động được.
  ledcWrite(kenh_PWM, XUNG_KHOI_DONG);
  vTaskDelay(pdMS_TO_TICKS(THOI_GIAN_TANG_TOC_MS));
  ledcWrite(kenh_PWM, TOC_DO_BANG_TAI);
}