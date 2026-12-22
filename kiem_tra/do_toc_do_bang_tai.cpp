// CHƯƠNG TRÌNH THỬ RIÊNG: quét nhiều mức PWM để tìm mức thấp nhất mà băng tải còn chạy.
// Mỗi mức: "đá" 255 trong 200 ms, giữ mức đó 4 giây, rồi dừng 2,5 giây. In mốc ra serial
// để script trên máy tính (dùng webcam) đo chuyển động theo từng mức.
// Nạp:  pio run -e do_toc_do_bang_tai -t upload   (xong bấm Upload để nạp lại firmware chính)
#include <Arduino.h>
#include "hethongbangtai.h"

static const int KENH_PWM = 0;
static const int CAC_MUC[] = {255, 220, 190, 170, 150, 130, 110, 90};

void setup() {
  Serial.begin(115200);
  delay(500);
  pinMode(IN1_PIN, OUTPUT);
  pinMode(IN2_PIN, OUTPUT);
  ledcSetup(KENH_PWM, 30000, 8);
  ledcAttachPin(ENA_PIN, KENH_PWM);
  digitalWrite(IN1_PIN, LOW);
  digitalWrite(IN2_PIN, LOW);
  ledcWrite(KENH_PWM, 0);
  delay(3000);
}

void loop() {
  Serial.println("VONG_MOI");
  for (int muc : CAC_MUC) {
    digitalWrite(IN1_PIN, LOW);
    digitalWrite(IN2_PIN, HIGH);
    ledcWrite(KENH_PWM, 255);
    delay(200);
    ledcWrite(KENH_PWM, muc);
    Serial.printf("CHAY %d\n", muc);
    delay(4000);
    digitalWrite(IN2_PIN, LOW);
    ledcWrite(KENH_PWM, 0);
    Serial.printf("DUNG %d\n", muc);
    delay(2500);
  }
  Serial.println("HET_VONG");
  delay(5000);
}
