#ifndef HETHONGBANGTAI_H
#define HETHONGBANGTAI_H

#include <Arduino.h>

// Chân điều khiển mạch L298N
#define ENA_PIN 14 
#define IN1_PIN 27 
#define IN2_PIN 26 

// Tốc độ chạy (0 - 255). Đo bằng webcam ngày 22/12/2026 (kiem_tra/do_toc_do_bang_tai.cpp):
// băng tải đứng yên ở 90, 110, 130 và chạy được từ 150 trở lên -> chọn 170 để có dự trữ.
#define TOC_DO_BANG_TAI 170

// Băng tải chỉ chạy đúng một tốc độ này, không có nhịp tăng tốc lúc khởi động hay lúc chạy lại
// sau khi gắp (theo yêu cầu ngày 25/12/2026: chạy đều, không giật làm xô lệch hộp).

void initHeThongBangTai();
void chayBangTai();
void dungBangTai();
uint32_t dongHoBangTai();   // tổng số ms băng tải đã chạy (đứng yên thì không tăng)

#endif