// CHƯƠNG TRÌNH THỬ RIÊNG cho servo kẹp (kênh 12 của PCA9685).
// Giữ vai, khuỷu, đế ở tư thế ngủ để tay không sụp; băng tải không chạy.
// Nạp:  pio run -e kiem_tra_kep -t upload   (xong bấm Upload để nạp lại firmware chính)
#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include "RobotArm6DOF.h"

static Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

static int xung(float goc) { return (int)lroundf(150 + goc * 450.0f / 180.0f); }

static void bao(const char* mo_ta) {
  Serial.printf(">>> %s | PCA9685 kenh %d: ON=%u OFF=%u\n", mo_ta, KENH_KEO_GAP,
                (unsigned)pwm.getPWM(KENH_KEO_GAP, false), (unsigned)pwm.getPWM(KENH_KEO_GAP, true));
}

static void nhay(int goc, const char* mo_ta) {
  pwm.setPWM(KENH_KEO_GAP, 0, xung(goc));
  bao(mo_ta);
  delay(2500);
}

static void em(int tu, int den, const char* mo_ta) {
  const int so_buoc = 22;                       // 450 ms như firmware chính
  for (int i = 1; i <= so_buoc; i++) {
    float s = (float)i / so_buoc;
    float he_so = s * s * s * (s * (s * 6.0f - 15.0f) + 10.0f);
    pwm.setPWM(KENH_KEO_GAP, 0, xung(tu + (den - tu) * he_so));
    delay(20);
  }
  bao(mo_ta);
  delay(2500);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Wire.begin(21, 22);
  pwm.begin();
  pwm.setPWMFreq(50);
  pwm.setPWM(KENH_KEO_GAP, 0, xung(GOC_MO));          delay(500);
  pwm.setPWM(KENH_KHOP_VAI, 0, xung(GOC_NGU_VAI));    delay(500);
  pwm.setPWM(KENH_KHOP_KHUYU, 0, xung(GOC_NGU_KHUYU)); delay(500);
  pwm.setPWM(KENH_DE_XOAY, 0, xung(GOC_NGU_DE));      delay(500);
  Serial.println("\n=== THU SERVO KEP: lap lai 7 buoc ===");
}

void loop() {
  nhay(GOC_MO,   "BUOC 1: MO   (nhay thang, kieu code cu)");
  nhay(GOC_DONG, "BUOC 2: DONG (nhay thang, kieu code cu)");
  nhay(GOC_MO,   "BUOC 3: MO   (nhay thang)");
  em(GOC_MO, GOC_DONG, "BUOC 4: DONG (chuyen dong em, kieu code moi)");
  em(GOC_DONG, GOC_MO, "BUOC 5: MO   (chuyen dong em)");
  pwm.setPWM(KENH_KEO_GAP, 0, 4096);
  bao("BUOC 6: THA LONG (ngat xung, kep khong giu luc)");
  delay(2500);
  pwm.setPWM(KENH_KEO_GAP, 0, xung(GOC_MO));
  delay(800);
  em(GOC_MO, GOC_DONG, "BUOC 7: DONG sau khi tha long (giong luc gap that)");
  Serial.println("--- het vong ---");
}
