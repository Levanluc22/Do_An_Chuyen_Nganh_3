#ifndef HETHONGBANGTAI_H
#define HETHONGBANGTAI_H

#include <Arduino.h>

// Chân điều khiển mạch L298N
#define ENA_PIN 14 
#define IN1_PIN 27 
#define IN2_PIN 26 

#define TOC_DO_BANG_TAI 110 // Tốc độ chạy (0 - 255)

// Thời gian tăng tốc dần khi khởi động băng tải (ms), để giảm dòng khởi động của động cơ.
// chayBangTai() chặn tác vụ gọi nó trong đúng khoảng thời gian này.
#define THOI_GIAN_TANG_TOC_MS 200

void initHeThongBangTai();
void chayBangTai();
void dungBangTai();

#endif