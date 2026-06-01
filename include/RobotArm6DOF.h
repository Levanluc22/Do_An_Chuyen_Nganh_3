#ifndef ROBOTARM6DOF_H
#define ROBOTARM6DOF_H

#include <Arduino.h>

// Định nghĩa 6 kênh trên PCA9685
#define KENH_DE_XOAY    0  // Servo MG996R
#define KENH_KHOP_VAI   1  // Servo MG996R
#define KENH_KHOP_KHUYU 2  // Servo MG996R
#define KENH_KHOP_CO    7  // Servo MG90
#define KENH_XOAY_CO    8  // Servo MG90
#define KENH_KEO_GAP    12 // Servo SG90

// --- ĐỊNH NGHĨA CÁC GÓC QUAY (Trích xuất từ thông số code cũ của bạn) ---

// Góc của Ngàm Kẹp (Kênh 5)
#define GOC_MO          170
#define GOC_DONG        80

// Góc của Trục Đế (Kênh 0)
#define GOC_NGU_DE      22
#define GOC_THUNG_A     90
#define GOC_THUNG_B     22  // Khay B gắp xong ngửa thẳng ra sau, không xoay đế
#define GOC_THUNG_C     130

// Góc của Khớp Vai (Kênh 1)
#define GOC_NGU_VAI     95
#define GOC_HA_VAI      35
#define GOC_NANG_VAI_A  60
#define GOC_NANG_VAI_B  110 // Ngửa ra sau

// Góc của Khớp Khuỷu (Kênh 2)
#define GOC_NGU_KHUYU   90
#define GOC_HA_KHUYU    90
#define GOC_HA_KHUYU_B  125

#define GOC_NANG_KHUYU_A 90
#define GOC_NANG_KHUYU_B 90

void initRobotArm6DOF();
void diChuyenTatCa(int de, int vai, int khuyu, int co, int xoay, int kep, int toc_do_ms);
void gapHangA();
void gapHangB();
void gapHangC();
#endif