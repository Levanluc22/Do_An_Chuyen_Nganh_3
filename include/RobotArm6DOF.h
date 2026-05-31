#ifndef ROBOTARM6DOF_H
#define ROBOTARM6DOF_H

#include <Arduino.h>

// Định nghĩa 6 kênh trên PCA9685
#define KENH_DE_XOAY    0  // Servo MG996R
#define KENH_KHOP_VAI   1  // Servo MG996R
#define KENH_KHOP_KHUYU 2  // Servo MG996R
#define KENH_KHOP_CO    3  // Servo MG90
#define KENH_XOAY_CO    4  // Servo MG90
#define KENH_KEO_GAP    5  // Servo SG90

void initRobotArm6DOF();
void diChuyenTatCa(int de, int vai, int khuyu, int co, int xoay, int kep, int toc_do_ms);
void gapHangA();
void gapHangB();

#endif