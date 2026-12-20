#include "RobotArm6DOF.h"
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

static Adafruit_PWMServoDriver pwm = Adafruit_PWMServoDriver();

// ==============================================================================
// THAM SỐ CHUYỂN ĐỘNG - chỉnh ở đây nếu cần nhanh/chậm hơn
// ==============================================================================
#define XUNG_MIN 150                 // xung PCA9685 ứng với 0 độ
#define XUNG_MAX 600                 // xung PCA9685 ứng với 180 độ
#define CHU_KY_CAP_NHAT_MS 20        // 1 lần cập nhật cho mỗi khung PWM 50 Hz

// Tốc độ TRUNG BÌNH (độ/giây). Tốc độ đỉnh giữa hành trình gấp ~1,9 lần.
// Giảm số này -> êm hơn và dòng đỉnh thấp hơn, nhưng chu kỳ gắp dài hơn.
#define TOC_DO_KHOP_LON 90.0f        // đế, vai, khuỷu (MG996R)
#define TOC_DO_KEP      200.0f       // kẹp (SG90, tải nhẹ)
#define THOI_GIAN_TOI_THIEU_MS 200   // hành trình rất ngắn vẫn đi trong ít nhất chừng này

// Thời gian chờ tại các điểm quan trọng (ms)
#define CHO_ON_DINH_MS 150           // tay hết rung trước khi kẹp / nhả
#define CHO_KEP_CHAT_MS 250          // kẹp bóp chặt hộp trước khi nhấc
#define CHO_HANG_ROI_MS 250          // hộp rơi khỏi kẹp trước khi tay rời đi
#define CHO_KHOI_DONG_MS 500         // giãn cách bật từng servo lúc khởi động

// 1 = lúc nghỉ ngắt xung servo đế và kẹp (hai khớp không chịu trọng lực) để giảm
// dòng giữ và tiếng rè. Vai và khuỷu luôn được giữ để tay không sụp.
#define THA_LONG_KHI_NGHI 1

static float goc_hien_tai[16];
static bool da_biet_vi_tri[16];

// Xung cuối hành trình: giữ đúng phép đổi cũ để vị trí đã căn chỉnh không lệch
static uint16_t gocSangXung(int goc) {
  return (uint16_t)map(constrain(goc, 0, 180), 0, 180, XUNG_MIN, XUNG_MAX);
}

// Xung trung gian: tính số thực để bước nhỏ hơn 1 độ, chuyển động không bị bậc
static uint16_t gocThucSangXung(float goc) {
  goc = constrain(goc, 0.0f, 180.0f);
  return (uint16_t)lroundf(XUNG_MIN + goc * (XUNG_MAX - XUNG_MIN) / 180.0f);
}

// Ngắt hẳn xung điều khiển: servo thôi giữ lực, gần như không tiêu thụ dòng
static void thaLong(int kenh) {
  pwm.setPWM(kenh, 0, 4096);
}

// Đưa một servo tới góc đích theo đường cong tăng tốc - giảm tốc (vận tốc và gia tốc
// bằng 0 ở hai đầu), sau đó chờ thêm cho_sau_ms. Hàm chặn tác vụ gọi nó.
static void diChuyenMem(int kenh, int goc_dich, float toc_do, int cho_sau_ms) {
  goc_dich = constrain(goc_dich, 0, 180);

  if (!da_biet_vi_tri[kenh]) {
    // Chưa biết servo đang ở đâu (mới cấp nguồn): buộc phải nhảy thẳng tới đích
    pwm.setPWM(kenh, 0, gocSangXung(goc_dich));
    da_biet_vi_tri[kenh] = true;
    goc_hien_tai[kenh] = goc_dich;
    vTaskDelay(pdMS_TO_TICKS(max(cho_sau_ms, CHO_KHOI_DONG_MS)));
    return;
  }

  float goc_dau = goc_hien_tai[kenh];
  float quang = goc_dich - goc_dau;

  if (fabsf(quang) >= 0.5f) {
    int thoi_gian = max(THOI_GIAN_TOI_THIEU_MS, (int)(fabsf(quang) / toc_do * 1000.0f));
    int so_buoc = thoi_gian / CHU_KY_CAP_NHAT_MS;
    TickType_t moc = xTaskGetTickCount();
    for (int i = 1; i < so_buoc; i++) {
      float s = (float)i / so_buoc;
      float he_so = s * s * s * (s * (s * 6.0f - 15.0f) + 10.0f);
      pwm.setPWM(kenh, 0, gocThucSangXung(goc_dau + quang * he_so));
      vTaskDelayUntil(&moc, pdMS_TO_TICKS(CHU_KY_CAP_NHAT_MS));
    }
  }

  // Ghi vị trí cuối kể cả khi không phải di chuyển: cấp lại xung cho servo đang thả lỏng
  pwm.setPWM(kenh, 0, gocSangXung(goc_dich));
  goc_hien_tai[kenh] = goc_dich;
  if (cho_sau_ms > 0) vTaskDelay(pdMS_TO_TICKS(cho_sau_ms));
}

static void khopLon(int kenh, int goc, int cho_sau_ms = 0) {
  diChuyenMem(kenh, goc, TOC_DO_KHOP_LON, cho_sau_ms);
}

static void kep(int goc, int cho_sau_ms = 0) {
  diChuyenMem(KENH_KEO_GAP, goc, TOC_DO_KEP, cho_sau_ms);
}

// Về trạng thái nghỉ tiết kiệm điện (tay đã ở tư thế ngủ, kẹp đã mở)
static void nghi() {
#if THA_LONG_KHI_NGHI
  vTaskDelay(pdMS_TO_TICKS(CHO_ON_DINH_MS));   // cho servo tới nơi rồi mới ngắt xung
  thaLong(KENH_DE_XOAY);
  thaLong(KENH_KEO_GAP);
#endif
}

void initRobotArm6DOF() {
  Wire.begin(21, 22);
  pwm.begin();
  pwm.setPWMFreq(50);

  // Bật TỪNG servo một, cách nhau 500 ms, để dòng khởi động không cộng dồn
  kep(GOC_MO);
  khopLon(KENH_KHOP_VAI, GOC_NGU_VAI);
  khopLon(KENH_KHOP_KHUYU, GOC_NGU_KHUYU);
  khopLon(KENH_DE_XOAY, GOC_NGU_DE);
  nghi();
}

// Hạ tay xuống hộp và kẹp lại (đoạn đầu giống nhau cho cả ba loại hàng).
// Mỗi lúc chỉ một servo chuyển động để dòng đỉnh không cộng dồn.
static void haTayVaKep() {
  kep(GOC_MO);                                        // đảm bảo kẹp đang mở
  khopLon(KENH_KHOP_VAI, GOC_HA_VAI);                 // hạ vai
  khopLon(KENH_KHOP_KHUYU, GOC_HA_KHUYU, CHO_ON_DINH_MS);  // hạ khuỷu, chờ hết rung
  kep(GOC_DONG, CHO_KEP_CHAT_MS);                     // bóp kẹp
}

// Thùng A và C: nhấc lên, xoay đế tới thùng, nhả, quay về
static void gapVaXoayDe(int goc_thung) {
  haTayVaKep();
  khopLon(KENH_KHOP_KHUYU, GOC_NANG_KHUYU_A);         // nâng khuỷu
  khopLon(KENH_KHOP_VAI, GOC_NANG_VAI_A);             // nâng vai
  khopLon(KENH_DE_XOAY, goc_thung, CHO_ON_DINH_MS);   // xoay đế tới thùng
  kep(GOC_MO, CHO_HANG_ROI_MS);                       // nhả hàng
  khopLon(KENH_DE_XOAY, GOC_NGU_DE);                  // xoay đế về giữa
  khopLon(KENH_KHOP_VAI, GOC_NGU_VAI);                // thu vai về ngủ
  nghi();
}

void gapHangA() {
  gapVaXoayDe(GOC_THUNG_A);
}

void gapHangC() {
  gapVaXoayDe(GOC_THUNG_C);
}

// Thùng B: không xoay đế, đưa hộp ra sau rồi nhả
void gapHangB() {
  haTayVaKep();
  khopLon(KENH_KHOP_VAI, GOC_NGU_VAI);                       // nâng vai về vị trí đầu
  khopLon(KENH_KHOP_KHUYU, GOC_HA_KHUYU_B, CHO_ON_DINH_MS);  // hạ khuỷu để nhả hàng
  kep(GOC_MO, CHO_HANG_ROI_MS);                              // nhả hàng
  khopLon(KENH_KHOP_KHUYU, GOC_NGU_KHUYU);                   // thu khuỷu về ngủ
  nghi();
}
