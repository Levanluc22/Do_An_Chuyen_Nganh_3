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

// Nhịp "đá" lúc khởi động: cấp XUNG_KHOI_DONG trong THOI_GIAN_TANG_TOC_MS rồi hạ về
// TOC_DO_BANG_TAI. chayBangTai() chặn tác vụ gọi nó trong đúng khoảng thời gian này.
#define XUNG_KHOI_DONG 255
#define THOI_GIAN_TANG_TOC_MS 200

void initHeThongBangTai();
void chayBangTai();
void dungBangTai();
uint32_t dongHoBangTai();   // tổng số ms băng tải đã chạy (đứng yên thì không tăng)

#endif