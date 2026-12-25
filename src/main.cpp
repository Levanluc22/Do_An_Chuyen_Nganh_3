#include <Arduino.h>
#include <WiFi.h>
#define MQTT_MAX_PACKET_SIZE 256 
#include <PubSubClient.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <freertos/event_groups.h>
#include <freertos/queue.h>
#include <ArduinoOTA.h>   // Nạp code qua WiFi (OTA)
#include <ESPmDNS.h>      // tìm máy tính theo tên khi IP thay đổi
#include "hethongbangtai.h"
#include "RobotArm6DOF.h"
#include "cong_cau_hinh.h" // WiFi riêng của ESP32 + trang web 192.168.4.1 (chọn WiFi, nạp firmware)

// Tên/mật khẩu WiFi và địa chỉ máy tính chạy MQTT nằm trong biến cau_hinh (cong_cau_hinh.h):
// đổi trên trang web của ESP32; giá trị ban đầu lấy từ include/cau_hinh_mang.h.
const int   mqtt_port   = 1883;
const char* topic_phan_loai = "vku/levanluc/hethong_phanloai_2026";

// --- OTA: nạp code qua WiFi ---
const char* ota_hostname = "esp32-bangtai";   // truy cập: esp32-bangtai.local
const char* ota_password = "dacn3-ota";       // ĐỔI mật khẩu này, và đổi --auth trong platformio.ini cho khớp

WiFiClient espClient;
PubSubClient client(espClient);

// --- Cảm biến và các mốc thời gian của chuỗi điều khiển (ms) ---
#define CHAN_CAM_BIEN        13
#define CHONG_DOI_MS         200   // chống dội cảm biến E18
#define CHO_NHAN_MS          500   // chờ nhãn từ PC khi hộp tới cảm biến
#define CHO_HOP_DI_KHOI_MS   5000   // hộp không nhãn: chờ tối đa ngần này cho hộp rời cảm biến
#define CAM_BIEN_TRONG_MS    100   // cảm biến phải trống liên tục ngần này mới coi là hộp đã đi khỏi

// Cửa sổ "tuổi nhãn" tính theo đồng hồ băng tải: số ms băng tải đã chạy từ lúc mã QR đi qua
// vạch gửi trong ảnh camera tới lúc hộp chạm cảm biến. Hộp mang nhãn đó phải có tuổi trong [min, max]:
//   tuổi < min -> nhãn của hộp ĐI SAU (hộp đang ở cảm biến không có mã) -> giữ nhãn, cho hộp trôi qua
//   tuổi > max -> hộp mang nhãn đã bị lấy khỏi băng tải -> bỏ nhãn
// 0 = tắt kiểm tra (chỉ dựa vào thứ tự hàng đợi). Hai số này do máy tính gửi xuống qua topic
// .../cauhinh (đặt trong config.py), không cần nạp lại firmware khi hiệu chỉnh.
volatile uint32_t tuoi_nhan_min_ms = 0;
volatile uint32_t tuoi_nhan_max_ms = 0;
#define KIEM_TRA_LAI_MS      500   // sau khi băng tải chạy lại, chờ rồi xem hộp kế tiếp

int dem_A = 0, dem_B = 0, dem_C = 0;
// Trạng thái hiển thị: dùng con trỏ tới chuỗi hằng (ghi con trỏ là nguyên tử) thay cho String,
// vì ba tác vụ trên hai lõi cùng đọc/ghi các biến này.
const char* volatile st_bang_tai = "DỪNG";
const char* volatile st_canh_tay = "ĐANG NGỦ";
const char* volatile st_cam_bien = "ĐANG NGỦ";
volatile bool can_cap_nhat_web = false;

// KHOÁ BẢO VỆ CẢM BIẾN TRÁNH RÚT TRỘM HÀNG ĐỢI
volatile bool dang_gap_hang = false;
volatile unsigned long thoi_gian_ngat_cuoi = 0;

// Một nhãn trong hàng đợi: loại hàng + số đọc đồng hồ băng tải lúc nhãn tới ESP32
// và hoành độ tâm mã QR trong ảnh lúc PC gửi (-1 nếu PC không gửi kèm)
struct NhanHang { char loai; int16_t x; uint32_t moc; };

QueueHandle_t xQueueHangHoa;
QueueHandle_t xQueueNhatKy;      // dòng nhật ký chờ tác vụ MQTT gửi đi (PubSubClient không an toàn đa luồng)
#define DAI_NHAT_KY 96

void ghiNhatKy(const char* dinh_dang, ...) {
  char dong[DAI_NHAT_KY];
  va_list ds; va_start(ds, dinh_dang);
  vsnprintf(dong, sizeof(dong), dinh_dang, ds);
  va_end(ds);
  Serial.print("[NHAT KY] "); Serial.println(dong);
  xQueueSend(xQueueNhatKy, dong, 0);
}
static EventGroupHandle_t xSuKienHeThong = NULL;

#define BIT_HANG_A          (1 << 0)  
#define BIT_HANG_B          (1 << 1)  
#define BIT_HANG_C          (1 << 2)
#define BIT_VAT_PHAT_HIEN   (1 << 3)  
#define BIT_TAM_DUNG        (1 << 4)   // máy tính xin dừng băng tải một nhịp để đọc mã QR

volatile uint16_t tam_dung_ms = 0;      // thời gian dừng được yêu cầu
volatile bool tay_dang_gap = false;     // từ lúc dừng băng tải để gắp tới lúc cánh tay cho chạy lại
#define TAM_DUNG_TOI_DA_MS  1500

TaskHandle_t TaskCanhTayHandle = NULL;

void guiDuLieuGiaoDien() {
  if (client.connected()) {
    char payload[192];
    snprintf(payload, sizeof(payload),
             "{\"A\":%d,\"B\":%d,\"C\":%d,\"bt\":\"%s\",\"ct\":\"%s\",\"cb\":\"%s\"}",
             dem_A, dem_B, dem_C, st_bang_tai, st_canh_tay, st_cam_bien);
    client.publish("vku/levanluc/hethong_phanloai_2026/dash", payload, true);
  }
}

void IRAM_ATTR ngatCamBienE18() {
  unsigned long thoi_gian_hien_tai = millis();
  // Khóa cứng: Chỉ nhận tín hiệu khi đang rảnh rỗi và cách nhau 200ms chống chớp tắt
  if (thoi_gian_hien_tai - thoi_gian_ngat_cuoi > CHONG_DOI_MS) {
    if (!dang_gap_hang) {
      BaseType_t xHigherPriorityTaskWoken = pdFALSE;
      xEventGroupSetBitsFromISR(xSuKienHeThong, BIT_VAT_PHAT_HIEN, &xHigherPriorityTaskWoken);
      if (xHigherPriorityTaskWoken) portYIELD_FROM_ISR();
    }
  }
  thoi_gian_ngat_cuoi = thoi_gian_hien_tai;
}

void dungAnToan();

// Khởi tạo OTA: khi bắt đầu nhận firmware thì dừng băng tải và khóa cảm biến để an toàn
void khoiTaoOTA() {
  ArduinoOTA.setHostname(ota_hostname);
  ArduinoOTA.setPassword(ota_password);
  ArduinoOTA.onStart([]() {
    dungAnToan();
    Serial.println("[OTA] Bat dau nap code - da dung bang tai");
  });
  ArduinoOTA.onEnd([]() { Serial.println("\n[OTA] Nap xong, khoi dong lai..."); });
  ArduinoOTA.onProgress([](unsigned int done, unsigned int total) {
    static int moc_cu = -1;
    int moc = (done * 10) / total;                         // in mỗi 10%
    if (moc != moc_cu) { moc_cu = moc; Serial.printf("[OTA] %u%%\n", moc * 10); }
  });
  ArduinoOTA.onError([](ota_error_t loi) {
    Serial.printf("[OTA] Loi %u -> khoi dong lai\n", (unsigned)loi);
    ESP.restart();                                         // firmware cũ vẫn còn nguyên khi OTA lỗi
  });
  ArduinoOTA.begin();
  Serial.printf("[OTA] San sang: %s.local\n", ota_hostname);
}

// Dừng mọi thứ trước khi ghi firmware mới hoặc khởi động lại
volatile bool dang_nap_firmware = false;
void dungAnToan() {
  dang_nap_firmware = true;
  dang_gap_hang = true;                                  // chặn kích hoạt gắp mới
  detachInterrupt(digitalPinToInterrupt(CHAN_CAM_BIEN));
  dungBangTai(); st_bang_tai = "DỪNG";
}

// Các trường trạng thái hiển thị trên trang web của ESP32
void ghiTrangThaiHeThong(char* bo_dem, size_t kich_thuoc) {
  snprintf(bo_dem, kich_thuoc, "\"mqtt\":%s,\"bt\":\"%s\",\"ct\":\"%s\",\"A\":%d,\"B\":%d,\"C\":%d",
           client.connected() ? "true" : "false", st_bang_tai, st_canh_tay, dem_A, dem_B, dem_C);
}

void callback(char* topic, byte* payload, unsigned int length) {
  // Bỏ khoảng trắng hai đầu, không cấp phát bộ nhớ động
  while (length > 0 && isspace(payload[length - 1])) length--;
  while (length > 0 && isspace(payload[0])) { payload++; length--; }

  // Topic .../dieukhien: "DUNG,ms" - dừng băng tải một nhịp để camera chụp mã QR đứng yên
  size_t dai_tp = strlen(topic);
  if (dai_tp > 10 && strcmp(topic + dai_tp - 10, "/dieukhien") == 0) {
    if (length > 5 && length < 12 && memcmp(payload, "DUNG,", 5) == 0) {
      char so[8] = {0};
      memcpy(so, payload + 5, length - 5);
      tam_dung_ms = (uint16_t)constrain(atoi(so), 0, TAM_DUNG_TOI_DA_MS);
      if (tam_dung_ms > 0) xEventGroupSetBits(xSuKienHeThong, BIT_TAM_DUNG);
    }
    return;
  }

  // Topic .../cauhinh: "min,max" (ms) - cửa sổ tuổi nhãn do máy tính gửi xuống
  size_t dai_topic = strlen(topic);
  if (dai_topic > 8 && strcmp(topic + dai_topic - 8, "/cauhinh") == 0) {
    char so[24] = {0};
    if (length > 0 && length < sizeof(so)) {
      memcpy(so, payload, length);
      char* phay = strchr(so, ',');
      if (phay) {
        tuoi_nhan_min_ms = (uint32_t)atol(so);
        tuoi_nhan_max_ms = (uint32_t)atol(phay + 1);
        ghiNhatKy("{\"sk\":\"CAU_HINH\",\"min\":%u,\"max\":%u}",
                  (unsigned)tuoi_nhan_min_ms, (unsigned)tuoi_nhan_max_ms);
      }
    }
    return;
  }

  // Dạng tin nhãn: "QR_A" | "QR_A,x" | "QR_A,x,tre"
  //   x   : hoành độ tâm mã QR trong ảnh lúc gửi
  //   tre : số ms đã trôi qua kể từ lúc tâm mã đi qua vạch gửi (âm = chưa tới vạch)
  int x_anh = -1;
  long tre_ms = 0;
  for (unsigned int i = 0; i < length; i++) {
    if (payload[i] == ',') {
      char so[20] = {0};
      unsigned int n = length - i - 1;
      if (n > 0 && n < sizeof(so)) {
        memcpy(so, payload + i + 1, n);
        x_anh = atoi(so);
        char* phay = strchr(so, ',');
        if (phay) tre_ms = constrain(atol(phay + 1), -2000L, 5000L);
      }
      length = i;
      break;
    }
  }

  char loai_hang_moi = '\0';
  bool co_tien_to = (length == 4 && memcmp(payload, "QR_", 3) == 0);
  if (length == 1 || co_tien_to) {
    char chu = (char)payload[length - 1];
    // 'X' = camera thấy mã nhưng không đọc được (hộp lỗi): vẫn xếp hàng để giữ đúng thứ tự
    if (chu == 'A' || chu == 'B' || chu == 'C' || chu == 'X') loai_hang_moi = chu;
  }

  if (loai_hang_moi != '\0') {
    Serial.print("=> AI Da day vao Hang Doi: "); Serial.println(loai_hang_moi);
    NhanHang nhan = { loai_hang_moi, (int16_t)x_anh, dongHoBangTai() - (uint32_t)tre_ms };
    xQueueSend(xQueueHangHoa, &nhan, 0);
    st_cam_bien = "ĐÃ LƯU HÀNG ĐỢI";
    can_cap_nhat_web = true;
  }
}

void LuongXuLyMQTT(void *pvParameters) {
  for (;;) {
    if (!wifiDaVao()) { vTaskDelay(pdMS_TO_TICKS(500)); continue; }   // chưa có WiFi thì chưa thử MQTT

    if (!client.connected()) {
      static int so_lan_loi = 0;
      if (so_lan_loi == 0) Serial.printf("[MQTT] Dang ket noi %s...\n", cau_hinh.mqtt_ip);
      if (!client.connect("LeVanLuc_22032004_ESP32_Client")) {
        vTaskDelay(pdMS_TO_TICKS(1000));
        // Sau 3 lần lỗi: máy tính có thể đã đổi IP -> tìm lại theo tên máy qua mDNS
        if (++so_lan_loi % 3 == 0 && cau_hinh.mqtt_ten_may[0] != '\0' && wifiDaVao()) {
          IPAddress ip = MDNS.queryHost(cau_hinh.mqtt_ten_may, 2000);
          if (ip != IPAddress(0, 0, 0, 0)) {
            Serial.printf("[MQTT] Tim thay %s tai %s\n", cau_hinh.mqtt_ten_may, ip.toString().c_str());
            client.setServer(ip, mqtt_port);
          } else {
            Serial.printf("[MQTT] Khong ket noi duoc %s, cung khong tim thay may '%s' (trang thai %d)\n",
                          cau_hinh.mqtt_ip, cau_hinh.mqtt_ten_may, client.state());
          }
        }
        continue;
      }
      so_lan_loi = 0;
      Serial.println("[MQTT] OK!");
      client.subscribe(topic_phan_loai);
      client.subscribe("vku/levanluc/hethong_phanloai_2026/cauhinh");
      client.subscribe("vku/levanluc/hethong_phanloai_2026/dieukhien");
      can_cap_nhat_web = true; 
    }
    client.loop(); 
    if (can_cap_nhat_web) { guiDuLieuGiaoDien(); can_cap_nhat_web = false; }
    char dong[DAI_NHAT_KY];
    while (client.connected() && xQueueReceive(xQueueNhatKy, dong, 0) == pdPASS) {
      client.publish("vku/levanluc/hethong_phanloai_2026/nhatky", dong);
    }
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}

void LuongLogicHeThong(void *pvParameters) {
  for (;;) {
    EventBits_t bits = xEventGroupWaitBits(xSuKienHeThong, BIT_VAT_PHAT_HIEN | BIT_TAM_DUNG,
                                           pdFALSE, pdFALSE, portMAX_DELAY);

    if (bits & BIT_TAM_DUNG) {
      xEventGroupClearBits(xSuKienHeThong, BIT_TAM_DUNG);
      // Chỉ dừng khi băng tải đang chạy bình thường; đang gắp thì băng tải vốn đã đứng yên.
      if (!tay_dang_gap && !dang_nap_firmware) {
        dungBangTai(); st_bang_tai = "TẠM DỪNG ĐỌC MÃ"; can_cap_nhat_web = true;
        vTaskDelay(pdMS_TO_TICKS(tam_dung_ms));
        st_bang_tai = "ĐANG CHẠY"; can_cap_nhat_web = true;
        chayBangTai();
      }
      continue;   // nếu trong lúc đó có hộp chạm cảm biến thì vòng sau xử lý
    }
    xEventGroupClearBits(xSuKienHeThong, BIT_VAT_PHAT_HIEN);

    if (bits & BIT_VAT_PHAT_HIEN) {
      dang_gap_hang = true; // khóa cảm biến để tránh chớp tắt khi gắp hàng

      // Tìm nhãn thuộc về đúng hộp đang đứng ở cảm biến.
      // Chờ tối đa CHO_NHAN_MS để bù trễ mạng (nhãn MQTT có thể tới sau hộp một chút).
      NhanHang nhan;
      bool co_nhan = false;
      const char* ly_do = "khong co nhan";
      int32_t tuoi = 0;                                   // có thể hơi âm do nhãn được bù trễ
      uint32_t tuoi_min = tuoi_nhan_min_ms, tuoi_max = tuoi_nhan_max_ms;
      TickType_t han_cho = xTaskGetTickCount() + pdMS_TO_TICKS(CHO_NHAN_MS);
      for (;;) {
        TickType_t bay_gio = xTaskGetTickCount();
        TickType_t con_lai = ((int32_t)(han_cho - bay_gio) > 0) ? (han_cho - bay_gio) : 0;
        if (xQueuePeek(xQueueHangHoa, &nhan, con_lai) != pdPASS) break;   // hàng đợi rỗng

        tuoi = (int32_t)(dongHoBangTai() - nhan.moc);
        if (tuoi_max > 0 && tuoi > (int32_t)tuoi_max) {
          // Nhãn quá cũ: hộp mang nhãn này không còn trên đường tới cảm biến -> bỏ, xét nhãn kế
          xQueueReceive(xQueueHangHoa, &nhan, 0);
          ghiNhatKy("{\"sk\":\"BO_NHAN_CU\",\"loai\":\"%c\",\"tuoi\":%d,\"x\":%d}", nhan.loai, (int)tuoi, (int)nhan.x);
          continue;
        }
        if (tuoi_min > 0 && tuoi < (int32_t)tuoi_min) {
          // Nhãn quá mới: nó thuộc hộp đi SAU. Hộp đang ở cảm biến là hộp camera không đọc được.
          // Để nguyên nhãn trong hàng đợi cho hộp sau, cho hộp này trôi qua.
          ly_do = "nhan cua hop phia sau";
          break;
        }
        xQueueReceive(xQueueHangHoa, &nhan, 0);
        co_nhan = true;
        break;
      }

      if (co_nhan && nhan.loai == 'X') {
        // Camera đã thấy mã trên hộp này nhưng không đọc được: hộp lỗi, cho trôi qua
        co_nhan = false;
        ly_do = "ma khong doc duoc";
      }

      if (co_nhan) {
        char loai_hang_can_gap = nhan.loai;
        Serial.print("[LOGIC] VAT DEN! Goi canh tay gap loai: "); Serial.println(loai_hang_can_gap);
        tay_dang_gap = true;
        dungBangTai(); st_bang_tai = "DỪNG"; can_cap_nhat_web = true;
        ghiNhatKy("{\"sk\":\"GAP\",\"loai\":\"%c\",\"tuoi\":%d,\"x\":%d}", loai_hang_can_gap, (int)tuoi, (int)nhan.x);

        if (loai_hang_can_gap == 'A') xEventGroupSetBits(xSuKienHeThong, BIT_HANG_A);
        else if (loai_hang_can_gap == 'B') xEventGroupSetBits(xSuKienHeThong, BIT_HANG_B);
        else if (loai_hang_can_gap == 'C') xEventGroupSetBits(xSuKienHeThong, BIT_HANG_C);

        xTaskNotifyGive(TaskCanhTayHandle);
      } else {
        Serial.println("[LOGIC] Hang rỗng/Khong co QR -> CHO TROI VÀO THUNG RAC!");
        ghiNhatKy("{\"sk\":\"TROI\",\"ly_do\":\"%s\",\"tuoi\":%d,\"cho\":%u}", ly_do, (int)tuoi,
                  (unsigned)uxQueueMessagesWaiting(xQueueHangHoa));

        // Chờ chính hộp này rời khỏi cảm biến rồi mở khóa ngay, để bắt được hộp đi sát phía sau
        // (trước đây khóa cứng 1 giây nên hộp sau có thể lọt qua mà không được nhận).
        uint32_t bat_dau = millis(), moc_trong = 0;
        while (millis() - bat_dau < CHO_HOP_DI_KHOI_MS) {
          if (digitalRead(CHAN_CAM_BIEN) == HIGH) {
            if (moc_trong == 0) moc_trong = millis();
            if (millis() - moc_trong >= CAM_BIEN_TRONG_MS) break;
          } else {
            moc_trong = 0;
          }
          vTaskDelay(pdMS_TO_TICKS(10));
        }
        dang_gap_hang = false;
      }
    }
  }
}

void LuongCanhTay6DOF(void *pvParameters) {
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    EventBits_t bits = xEventGroupGetBits(xSuKienHeThong);

    if (bits & BIT_HANG_A) { dem_A++; st_canh_tay = "GẮP HÀNG A"; can_cap_nhat_web = true; gapHangA(); }
    else if (bits & BIT_HANG_B) { dem_B++; st_canh_tay = "GẮP HÀNG B"; can_cap_nhat_web = true; gapHangB(); }
    else if (bits & BIT_HANG_C) { dem_C++; st_canh_tay = "GẮP HÀNG C"; can_cap_nhat_web = true; gapHangC(); }
    
    st_canh_tay = "ĐANG NGỦ"; st_cam_bien = "ĐANG NGỦ"; can_cap_nhat_web = true;
    xEventGroupClearBits(xSuKienHeThong, BIT_HANG_A | BIT_HANG_B | BIT_HANG_C | BIT_VAT_PHAT_HIEN);

    st_bang_tai = "ĐANG CHẠY"; can_cap_nhat_web = true;
    chayBangTai();   // có nhịp khởi động, mất THOI_GIAN_TANG_TOC_MS
    tay_dang_gap = false;

    // Tổng cộng vẫn đợi 0.5s từ lúc băng tải chạy lại, để hộp vừa gắp ra khỏi tầm nhìn của E18
    vTaskDelay(pdMS_TO_TICKS(KIEM_TRA_LAI_MS - THOI_GIAN_TANG_TOC_MS));

    // Nếu hộp tiếp theo đã chờ sẵn ở mép cảm biến
    if (digitalRead(CHAN_CAM_BIEN) == LOW) {
      Serial.println("[SYS] Hop thu 2 da o cam bien -> Kich hoat tiep tuc gap!");
      xEventGroupSetBits(xSuKienHeThong, BIT_VAT_PHAT_HIEN);
    } else {
      dang_gap_hang = false; // Mở khóa cảm biến
    }
  }
}

void setup() {
  Serial.begin(115200); delay(1000);
  Serial.println("\n[SYS] Khoi dong he thong...");

  xQueueHangHoa = xQueueCreate(10, sizeof(NhanHang));
  xQueueNhatKy  = xQueueCreate(8, DAI_NHAT_KY);
  xSuKienHeThong = xEventGroupCreate();
  
  initHeThongBangTai(); initRobotArm6DOF();
  pinMode(CHAN_CAM_BIEN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(CHAN_CAM_BIEN), ngatCamBienE18, FALLING);

  // Phát WiFi riêng + trang web cấu hình ngay khi có nguồn; việc vào WiFi chạy nền trong loop()
  khoiTaoCongCauHinh(dungAnToan, ghiTrangThaiHeThong);
  khoiTaoOTA();

  client.setServer(cau_hinh.mqtt_ip, mqtt_port);
  client.setCallback(callback);

  xTaskCreatePinnedToCore(LuongXuLyMQTT,    "Task_MQTT",  4096, NULL, 1, NULL,               0);
  xTaskCreatePinnedToCore(LuongLogicHeThong,"Task_Logic", 4096, NULL, 3, NULL,               1);
  xTaskCreatePinnedToCore(LuongCanhTay6DOF, "Task_Arm",   4096, NULL, 2, &TaskCanhTayHandle, 1);
}

void loop() {
  ArduinoOTA.handle();               // nạp qua WiFi bằng PlatformIO (espota)
  xuLyCongCauHinh();                 // trang web 192.168.4.1 + tự kết nối WiFi

  // Mỗi lần vào (hoặc đổi) WiFi: trỏ MQTT về máy tính của mạng đó
  static bool truoc_do_da_vao = false;
  bool hien_da_vao = wifiDaVao();
  if (hien_da_vao && !truoc_do_da_vao) {
    client.setServer(cau_hinh.mqtt_ip, mqtt_port);
    Serial.printf("[MQTT] May chu cua mang nay: %s\n", cau_hinh.mqtt_ip);
  }
  truoc_do_da_vao = hien_da_vao;

  // Băng tải bắt đầu chạy ngay khi ESP32 vào được WiFi lần đầu (như trước đây)
  static bool da_khoi_dong_bang_tai = false;
  if (!da_khoi_dong_bang_tai && wifiDaVao()) {
    da_khoi_dong_bang_tai = true;
    // Không xét dang_gap_hang ở đây: nếu lúc khởi động có vật chắn cảm biến thì cờ đó đang bật,
    // và băng tải sẽ không bao giờ được ra lệnh chạy (lỗi gặp ngày 25/12/2026).
    if (!dang_nap_firmware) {
      st_bang_tai = "ĐANG CHẠY"; can_cap_nhat_web = true;
      chayBangTai();
      Serial.printf("[BANG TAI] Da ra lenh chay: khoi dong %d/255 trong %d ms, sau do %d/255\n",
                    XUNG_KHOI_DONG, THOI_GIAN_TANG_TOC_MS, TOC_DO_BANG_TAI);
    }
  }
  vTaskDelay(pdMS_TO_TICKS(5));
}
