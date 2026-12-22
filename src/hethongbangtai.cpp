#include "hethongbangtai.h"
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>

const int tan_so_PWM = 30000;
const int kenh_PWM = 0;
const int do_phan_giai_PWM = 8;

// Đồng hồ băng tải: chỉ cộng thời gian khi băng tải đang chạy. Dùng để tính một nhãn đã
// "đi" được bao lâu kể từ lúc camera đọc, không tính khoảng băng tải đứng chờ cánh tay gắp.
static portMUX_TYPE khoa_dong_ho = portMUX_INITIALIZER_UNLOCKED;
static bool     bang_tai_dang_chay = false;
static uint32_t tong_ms_da_chay    = 0;
static uint32_t moc_bat_dau_chay   = 0;

uint32_t dongHoBangTai() {
  portENTER_CRITICAL(&khoa_dong_ho);
  uint32_t t = tong_ms_da_chay;
  if (bang_tai_dang_chay) t += millis() - moc_bat_dau_chay;
  portEXIT_CRITICAL(&khoa_dong_ho);
  return t;
}

void initHeThongBangTai() {
  pinMode(IN1_PIN, OUTPUT);
  pinMode(IN2_PIN, OUTPUT);
  pinMode(ENA_PIN, OUTPUT);

  ledcSetup(kenh_PWM, tan_so_PWM, do_phan_giai_PWM);
  ledcAttachPin(ENA_PIN, kenh_PWM);

  ledcWrite(kenh_PWM, 0); 
}

void dungBangTai() {
  portENTER_CRITICAL(&khoa_dong_ho);
  if (bang_tai_dang_chay) {
    tong_ms_da_chay += millis() - moc_bat_dau_chay;
    bang_tai_dang_chay = false;
  }
  portEXIT_CRITICAL(&khoa_dong_ho);
  digitalWrite(IN1_PIN, LOW);
  digitalWrite(IN2_PIN, LOW);
  ledcWrite(kenh_PWM, 0);
}

void chayBangTai() {
  portENTER_CRITICAL(&khoa_dong_ho);
  if (!bang_tai_dang_chay) {
    moc_bat_dau_chay = millis();
    bang_tai_dang_chay = true;
  }
  portEXIT_CRITICAL(&khoa_dong_ho);
  digitalWrite(IN1_PIN, LOW);
  digitalWrite(IN2_PIN, HIGH);

  // Động cơ đứng yên cần lực lớn hơn lúc đang quay (ma sát nghỉ): cấp mạnh một nhịp ngắn
  // để băng tải bắt đầu chuyển động, rồi hạ về tốc độ chạy. Đo thực tế 22/12/2026: chỉ cấp
  // TOC_DO_BANG_TAI từ đầu thì băng tải không tự khởi động được.
  ledcWrite(kenh_PWM, XUNG_KHOI_DONG);
  vTaskDelay(pdMS_TO_TICKS(THOI_GIAN_TANG_TOC_MS));
  ledcWrite(kenh_PWM, TOC_DO_BANG_TAI);
}