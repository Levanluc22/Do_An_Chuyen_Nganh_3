#include "RobotArm6DOF.h"
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

int goc_hien_tai[6] = {25, 80, 90, 0, 0, 170}; 
int kenh_servo[6]   = {0, 1, 2, 7, 8, 12};

int angleToPulse(int ang) {
  ang = constrain(ang, 0, 180); 
  return map(ang, 0, 180, 150, 600);
}

void initRobotArm6DOF() {
  pwm.begin();
  pwm.setPWMFreq(50); 
  // Khởi tạo ép góc cứng ban đầu về Home an toàn
  int goc_home[6] = {25, 80, 90, 0, 0, 170}; 
  for(int i = 0; i < 6; i++) {
    goc_hien_tai[i] = goc_home[i];
    // Sử dụng kenh_servo để xuất đúng cổng vật lý
    pwm.setPWM(kenh_servo[i], 0, angleToPulse(goc_hien_tai[i]));
  }
  vTaskDelay(pdMS_TO_TICKS(500)); 
}

//FREERTOS
void diChuyenTatCa(int de, int vai, int khuyu, int co, int xoay, int kep, int toc_do_ms) {
  int goc_dich[6] = {de, vai, khuyu, co, xoay, kep};
  bool da_den_dich = false;

  while (!da_den_dich) {
    da_den_dich = true; 
    for (int i = 0; i < 6; i++) {
      if (goc_hien_tai[i] != goc_dich[i]) {
        da_den_dich = false; 
        if (goc_hien_tai[i] < goc_dich[i]) goc_hien_tai[i]++;
        else goc_hien_tai[i]--;
        // Gọi kênh thực tế thay vì gọi thứ tự i
        pwm.setPWM(kenh_servo[i], 0, angleToPulse(goc_hien_tai[i]));
      }
    }
    
    // BẮT BUỘC dùng vTaskDelay thay vì delay thường để tránh crash hệ thống
    vTaskDelay(pdMS_TO_TICKS(toc_do_ms)); 
  }
}
void gapHangA() {
  // 1. Hạ xuống (Mỏ kẹp mở sẵn ở góc 0)
  diChuyenTatCa(25, 40, 100, 0, 0, 170, 15); 
  vTaskDelay(pdMS_TO_TICKS(200)); 

  // 2. Kẹp (Đóng mỏ kẹp về góc 90)
  diChuyenTatCa(25, 40, 100, 0, 0, 80, 10);  
  vTaskDelay(pdMS_TO_TICKS(200)); // Đợi kẹp chặt 
  
  // 3. Nhấc lên (Giữ nguyên mỏ kẹp = 80 để không làm rớt)
  diChuyenTatCa(25, 60, 90, 0, 0, 80, 15); 
  
  // 4. XOAY SANG KHAY A (Trục đế xoay từ 25 sang 80)
  diChuyenTatCa(80, 60, 90, 0, 0, 80, 15);
  
  // 5. Nhả hàng (Há mỏ kẹp về lại góc 170)
  diChuyenTatCa(80, 60, 90, 0, 0, 170, 10);
  vTaskDelay(pdMS_TO_TICKS(200)); 
  
  // 6. Về Home chờ nhịp tiếp theo
  diChuyenTatCa(25, 80, 90, 0, 0, 170, 15);
}

void gapHangB() {
  // 1. Hạ xuống
  diChuyenTatCa(25, 40, 100, 0, 0, 170, 15); 
  vTaskDelay(pdMS_TO_TICKS(200)); 

  // 2. Kẹp 
  diChuyenTatCa(25, 40, 100, 0, 0, 80, 10);  
  vTaskDelay(pdMS_TO_TICKS(200)); 
  
  // 3. Nhấc lên 
  diChuyenTatCa(25, 60, 100, 0, 0, 80, 15); 
  
  // 4. Ngửa ra sau khay B
  diChuyenTatCa(25, 110, 130, 0, 0, 80, 15); 
  
  // 5. Nhả hàng
  diChuyenTatCa(25, 110, 130, 0, 0, 170, 10);
  vTaskDelay(pdMS_TO_TICKS(200)); 

  // 6. Về Home 
  diChuyenTatCa(25, 80, 90, 0, 0, 170, 15);
}