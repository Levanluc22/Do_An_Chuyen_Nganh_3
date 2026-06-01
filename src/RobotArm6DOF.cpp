// #include "RobotArm6DOF.h"
// #include <Wire.h>
// #include <Adafruit_PWMServoDriver.h>
// #include <freertos/FreeRTOS.h>
// #include <freertos/task.h>

// Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

// // Hàm chuyển đổi từ góc (độ) sang xung cho mạch PCA9685
// int angleToPulse(int ang) {
//   ang = constrain(ang, 0, 180); 
//   return map(ang, 0, 180, 150, 600);
// }

// // ------------------------------------------------------------------
// // HÀM ĐIỀU KHIỂN TỐI ƯU NHẤT: Bắn lệnh trực tiếp, không dùng vòng lặp
// // ------------------------------------------------------------------
// void dieuKhienServo(int kenh, int goc_muc_tieu, int delay_sau_cung) {
//   // Gửi thẳng lệnh đích đến để Servo tự chạy mượt mà nhất
//   pwm.setPWM(kenh, 0, angleToPulse(goc_muc_tieu));
  
//   // Chờ cho servo chạy đến nơi rồi mới làm bước tiếp theo
//   if (delay_sau_cung > 0) {
//     vTaskDelay(pdMS_TO_TICKS(delay_sau_cung));
//   }
// }

// void initRobotArm6DOF() {
//   Wire.begin(21, 22); 
//   pwm.begin();
//   pwm.setPWMFreq(50); 
  
//   // Lần đầu khởi động, ép tay về vị trí an toàn lập tức
//   dieuKhienServo(KENH_DE_XOAY, GOC_NGU_DE, 0);
//   dieuKhienServo(KENH_KHOP_VAI, GOC_NGU_VAI, 0);
//   dieuKhienServo(KENH_KHOP_KHUYU, GOC_NGU_KHUYU, 0);
//   dieuKhienServo(KENH_KEO_GAP, GOC_MO, 500); 
// }

// // ----------------------------------------------------
// // LOGIC GẮP HÀNG (Mỗi servo chạy tự do, chờ xong mới tới servo khác)
// // ----------------------------------------------------

// void gapHangA() {
//   dieuKhienServo(KENH_KHOP_VAI, GOC_HA_VAI, 600);         // 2. Hạ vai
//   dieuKhienServo(KENH_KHOP_KHUYU, GOC_HA_KHUYU, 500);     // 3. Hạ khuỷu
  
//   dieuKhienServo(KENH_KEO_GAP, GOC_DONG, 500);            // 4. Bóp kẹp (Chờ 0.5s cho chặt)
  
//   dieuKhienServo(KENH_KHOP_KHUYU, GOC_NANG_KHUYU_A, 500); // 5. Nâng khuỷu lên
//   dieuKhienServo(KENH_KHOP_VAI, GOC_NANG_VAI_A, 500);     // 6. Nâng vai lên
  
//   dieuKhienServo(KENH_DE_XOAY, GOC_THUNG_A, 800);         // 7. Xoay mâm qua A
  
//   dieuKhienServo(KENH_KEO_GAP, GOC_MO, 500);              // 8. Nhả kẹp thả hàng
  
//   dieuKhienServo(KENH_DE_XOAY, GOC_NGU_DE, 800);          // 9. Xoay mâm về giữa
//   dieuKhienServo(KENH_KHOP_VAI, GOC_NGU_VAI, 500);        // 10. Thu vai về ngủ
// }

// void gapHangB() {
//   dieuKhienServo(KENH_KHOP_VAI, GOC_HA_VAI, 600);         //  Hạ vai
//   dieuKhienServo(KENH_KHOP_KHUYU, GOC_HA_KHUYU, 500);     //  Hạ khuỷu
  
//   dieuKhienServo(KENH_KEO_GAP, GOC_DONG, 400);            //  Gắp
  
//   dieuKhienServo(KENH_KHOP_VAI, GOC_NGU_VAI, 600);        // Nâng vai về vị trí đầu
//   dieuKhienServo(KENH_KHOP_KHUYU, GOC_HA_KHUYU_B, 500);   // Hạ khuỷu xuống thấp để nhả hàng
  
//   dieuKhienServo(KENH_KEO_GAP, GOC_MO, 500);              // Nhả hàng 
  
//   dieuKhienServo(KENH_KHOP_KHUYU, GOC_NGU_KHUYU, 500);    // Thu khuỷu về ngủ
// }

// void gapHangC() {
//   dieuKhienServo(KENH_KHOP_VAI, GOC_HA_VAI, 600);         // 2. Hạ vai
//   dieuKhienServo(KENH_KHOP_KHUYU, GOC_HA_KHUYU, 500);     // 3. Hạ khuỷu
  
//   dieuKhienServo(KENH_KEO_GAP, GOC_DONG, 500);            // 4. Bóp kẹp (Chờ 0.5s cho chặt)
  
//   dieuKhienServo(KENH_KHOP_KHUYU, GOC_NANG_KHUYU_A, 500); // 5. Nâng khuỷu lên
//   dieuKhienServo(KENH_KHOP_VAI, GOC_NANG_VAI_A, 500);     // 6. Nâng vai lên
  
//   dieuKhienServo(KENH_DE_XOAY, GOC_THUNG_C, 800);         // 7. Xoay mâm qua c
  
//   dieuKhienServo(KENH_KEO_GAP, GOC_MO, 500);              // 8. Nhả kẹp thả hàng
  
//   dieuKhienServo(KENH_DE_XOAY, GOC_NGU_DE, 800);          // 9. Xoay mâm về giữa
//   dieuKhienServo(KENH_KHOP_VAI, GOC_NGU_VAI, 500);        // 10. Thu vai về ngủ
// }

#include "RobotArm6DOF.h"
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

// Hàm chuyển đổi từ góc (độ) sang xung cho mạch PCA9685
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
  
  // -------------------------------------------------------------
  // SỬA LỖI TẠI ĐÂY: Khởi động TỪNG SERVO một, cách nhau 500ms
  // Tuyệt đối không cho chạy cùng lúc để chống sập nguồn mạch!
  // -------------------------------------------------------------
  dieuKhienServo(KENH_KEO_GAP, GOC_MO, 500);           // 1. Mở kẹp trước
  dieuKhienServo(KENH_KHOP_VAI, GOC_NGU_VAI, 500);     // 2. Thu vai về
  dieuKhienServo(KENH_KHOP_KHUYU, GOC_NGU_KHUYU, 500); // 3. Thu khuỷu về
  dieuKhienServo(KENH_DE_XOAY, GOC_NGU_DE, 500);       // 4. Xoay đế về
}

// ----------------------------------------------------
// LOGIC GẮP HÀNG 
// ----------------------------------------------------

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