#ifndef HETHONGBANGTAI_H
#define HETHONGBANGTAI_H

#include <Arduino.h>

// --- CẤU HÌNH CHÂN ĐỘNG CƠ BĂNG TẢI ---
#define ENA_PIN 14 // Chân băm xung PWM (Speed)
#define IN1_PIN 27 // Chân chiều 1
#define IN2_PIN 26 // Chân chiều 2

// --- CẤU HÌNH TỐC ĐỘ ---
#define TOC_DO_BANG_TAI 160 // Tốc độ băng tải (0-255)

// --- (ĐÃ BỎ CÁC ĐỊNH NGHĨA CẢM BIẾN IR) ---

// --- KHAI BÁO CÁC HÀM ---
void initHeThongBangTai();
void chayBangTai();
void dungBangTai();

#endif