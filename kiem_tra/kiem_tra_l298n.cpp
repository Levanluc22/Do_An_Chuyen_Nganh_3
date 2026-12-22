// CHƯƠNG TRÌNH THỬ RIÊNG cho mạch L298N + động cơ băng tải + cảm biến E18.
// Không dùng WiFi, không dùng cánh tay. Nạp bằng:  pio run -e kiem_tra_l298n -t upload
// Thử xong, bấm nút Upload bình thường để nạp lại firmware chính.
#include <Arduino.h>
#include "hethongbangtai.h"

#define CHAN_CAM_BIEN 13
static const int KENH_PWM = 0;

static void dat(int in1, int in2, int do_rong, const char* mo_ta, int giay) {
  digitalWrite(IN1_PIN, in1);
  digitalWrite(IN2_PIN, in2);
  ledcWrite(KENH_PWM, do_rong);
  Serial.printf("\n>>> %s | IN1(GPIO%d)=%d IN2(GPIO%d)=%d ENA(GPIO%d) PWM=%d/255\n",
                mo_ta, IN1_PIN, in1, IN2_PIN, in2, ENA_PIN, do_rong);
  for (int i = 0; i < giay * 2; i++) {
    Serial.printf("    cam bien GPIO%d = %s\n", CHAN_CAM_BIEN,
                  digitalRead(CHAN_CAM_BIEN) == LOW ? "LOW (co vat)" : "HIGH (trong)");
    delay(500);
  }
}

void setup() {
  Serial.begin(115200);
  delay(500);
  pinMode(IN1_PIN, OUTPUT);
  pinMode(IN2_PIN, OUTPUT);
  pinMode(CHAN_CAM_BIEN, INPUT_PULLUP);
  ledcSetup(KENH_PWM, 30000, 8);
  ledcAttachPin(ENA_PIN, KENH_PWM);
  Serial.println("\n=== THU L298N: lap lai 5 buoc, moi vong 20 giay ===");
}

void loop() {
  dat(LOW, HIGH, 255, "BUOC 1: chay THUAN 100% (dong co phai quay manh)", 4);
  dat(LOW, LOW, 0, "BUOC 2: DUNG", 3);
  dat(LOW, HIGH, TOC_DO_BANG_TAI, "BUOC 3: chay THUAN o toc do cua firmware chinh", 5);
  dat(LOW, LOW, 0, "BUOC 4: DUNG", 3);
  dat(HIGH, LOW, 255, "BUOC 5: chay NGUOC 100%", 4);
  dat(LOW, LOW, 0, "DUNG - het mot vong", 1);
}
