#include "RobotArm6DOF.h"
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

// Hàm chuyển đổi từ góc sang xung cho mạch PCA9685
int angleToPulse(int ang) {
  ang = constrain(ang, 0, 180); 
  return map(ang, 0, 180, 150, 600);
}

// Hàm bắn lệnh trực tiếp cho Servo
void dieuKhienServo(int kenh, int goc_muc_tieu, int delay_sau_cung) {
  pwm.setPWM(kenh, 0, angleToPulse(goc_muc_tieu));
  if (delay_sau_cung > 0) {
    vTaskDelay(pdMS_TO_TICKS(delay_sau_cung));
  }
}

void initRobotArm6DOF() {
  Wire.begin(21, 22); 
  pwm.begin();
  pwm.setPWMFreq(50); 
  
    // Khởi động TỪNG SERVO một, cách nhau 500ms
  dieuKhienServo(KENH_KEO_GAP, GOC_MO, 500);           
  dieuKhienServo(KENH_KHOP_VAI, GOC_NGU_VAI, 500);     
  dieuKhienServo(KENH_KHOP_KHUYU, GOC_NGU_KHUYU, 500); 
  dieuKhienServo(KENH_DE_XOAY, GOC_NGU_DE, 500);       
}

// LOGIC GẮP HÀNG 
void gapHangA() {
  dieuKhienServo(KENH_KEO_GAP, GOC_MO, 300);              // Đảm bảo mở kẹp trước khi gắp
  dieuKhienServo(KENH_KHOP_VAI, GOC_HA_VAI, 600);         // Hạ vai
  dieuKhienServo(KENH_KHOP_KHUYU, GOC_HA_KHUYU, 500);     // Hạ khuỷu
  
  dieuKhienServo(KENH_KEO_GAP, GOC_DONG, 500);            // Bóp kẹp (Chờ 0.5s cho chặt)
  
  dieuKhienServo(KENH_KHOP_KHUYU, GOC_NANG_KHUYU_A, 500); // Nâng khuỷu lên
  dieuKhienServo(KENH_KHOP_VAI, GOC_NANG_VAI_A, 500);     // Nâng vai lên
  
  dieuKhienServo(KENH_DE_XOAY, GOC_THUNG_A, 800);         // Xoay mâm qua A
  
  dieuKhienServo(KENH_KEO_GAP, GOC_MO, 500);              // Nhả kẹp thả hàng
  
  dieuKhienServo(KENH_DE_XOAY, GOC_NGU_DE, 800);          // Xoay mâm về giữa
  dieuKhienServo(KENH_KHOP_VAI, GOC_NGU_VAI, 500);        // Thu vai về ngủ
}

void gapHangB() {
  dieuKhienServo(KENH_KEO_GAP, GOC_MO, 300);              // Đảm bảo mở kẹp
  dieuKhienServo(KENH_KHOP_VAI, GOC_HA_VAI, 600);         // Hạ vai
  dieuKhienServo(KENH_KHOP_KHUYU, GOC_HA_KHUYU, 500);     // Hạ khuỷu
  
  dieuKhienServo(KENH_KEO_GAP, GOC_DONG, 400);            // Gắp
  
  dieuKhienServo(KENH_KHOP_VAI, GOC_NGU_VAI, 600);        // Nâng vai về vị trí đầu
  dieuKhienServo(KENH_KHOP_KHUYU, GOC_HA_KHUYU_B, 500);   // Hạ khuỷu xuống thấp để nhả hàng
  
  dieuKhienServo(KENH_KEO_GAP, GOC_MO, 500);              // Nhả hàng 
  
  dieuKhienServo(KENH_KHOP_KHUYU, GOC_NGU_KHUYU, 500);    // Thu khuỷu về ngủ
}

void gapHangC() {
  dieuKhienServo(KENH_KEO_GAP, GOC_MO, 300);              // Đảm bảo mở kẹp
  dieuKhienServo(KENH_KHOP_VAI, GOC_HA_VAI, 600);         // Hạ vai
  dieuKhienServo(KENH_KHOP_KHUYU, GOC_HA_KHUYU, 500);     // Hạ khuỷu
  
  dieuKhienServo(KENH_KEO_GAP, GOC_DONG, 500);            // Bóp kẹp 
  
  dieuKhienServo(KENH_KHOP_KHUYU, GOC_NANG_KHUYU_A, 500); // Nâng khuỷu lên
  dieuKhienServo(KENH_KHOP_VAI, GOC_NANG_VAI_A, 500);     // Nâng vai lên
  
  dieuKhienServo(KENH_DE_XOAY, GOC_THUNG_C, 800);         // Xoay mâm qua C
  
  dieuKhienServo(KENH_KEO_GAP, GOC_MO, 500);              // Nhả kẹp thả hàng
  
  dieuKhienServo(KENH_DE_XOAY, GOC_NGU_DE, 800);          // Xoay mâm về giữa
  dieuKhienServo(KENH_KHOP_VAI, GOC_NGU_VAI, 500);        // Thu vai về ngủ
}