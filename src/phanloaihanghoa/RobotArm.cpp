#include "RobotArm.h"
// --- QUAN TRỌNG: Thêm thư viện này để điều khiển được băng tải ---
#include "hethongbangtai.h" 

Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

// --- Hàm hỗ trợ: Đổi góc sang xung ---
int angleToPulse(int ang){
  if(ang < 0) ang = 0; if(ang > 180) ang = 180;
  // Map góc sang độ rộng xung cho SG90 (150-600)
  return map(ang, 0, 180, SG90_MIN, SG90_MAX);
}

// --- Hàm hỗ trợ: Di chuyển servo chậm rãi ---
void diChuyenCham(uint8_t kenh, int gocTu, int gocDen) {
  int buoc = (gocDen > gocTu) ? 1 : -1;
  int gocHienTai = gocTu;
  // Nếu góc hiện tại chưa đến góc đích thì tiếp tục nhích
  while (gocHienTai != gocDen) {
    gocHienTai += buoc; // Tăng hoặc giảm 1 độ
    pwm.setPWM(kenh, 0, angleToPulse(gocHienTai));
    // Nghỉ một chút giữa các bước để tạo chuyển động chậm
    delay(TOC_DO_GAC_CHAM); 
  }
}

void initHeThongGac() {
  Serial.println("Khởi tạo hệ thống servo gạt (SG90)...");
  pwm.begin();
  pwm.setPWMFreq(50);
  delay(100);


  pwm.setPWM(SERVO_GAC_A_KENH, 0, angleToPulse(GOC_CHO_A));
  pwm.setPWM(SERVO_GAC_B_KENH, 0, angleToPulse(GOC_CHO_B));
  Serial.println("Servo gạt đã sẵn sàng ở vị trí chờ.");
}

void thucHienGacA_CoTre() {
  Serial.println("-> Nhận lệnh A. Đang đợi 2 giây để vật trôi đến...");
  
  delay(1300); 
  
  Serial.println("-> Hết 2s. DỪNG BĂNG TẢI để gạt A.");

  dungBangTai();
  delay(100); 

  diChuyenCham(SERVO_GAC_A_KENH, GOC_CHO_A, GOC_GAC_A);
  delay(300);
  
  diChuyenCham(SERVO_GAC_A_KENH, GOC_GAC_A, GOC_CHO_A);
  
  Serial.println("-> Hoàn tất gạt A. CHẠY LẠI BĂNG TẢI.");

  chayBangTai();
}

void thucHienGacB_CoTre() {
  Serial.println("-> Nhận lệnh B. Đang đợi 3 giây để vật trôi đến...");
  
 
  delay(3500);
  
  Serial.println("-> Hết 3s. DỪNG BĂNG TẢI để gạt B.");
 
  dungBangTai();
  delay(100);


  diChuyenCham(SERVO_GAC_B_KENH, GOC_CHO_B, GOC_GAC_B);
  delay(300);
  diChuyenCham(SERVO_GAC_B_KENH, GOC_GAC_B, GOC_CHO_B);
  
  Serial.println("-> Hoàn tất gạt B. CHẠY LẠI BĂNG TẢI.");
 
  chayBangTai();
}