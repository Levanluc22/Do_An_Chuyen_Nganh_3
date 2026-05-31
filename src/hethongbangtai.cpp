#include "hethongbangtai.h"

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
  ledcWrite(kenh_PWM, TOC_DO_BANG_TAI);
}