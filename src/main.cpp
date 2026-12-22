#include <Arduino.h>
#include <WiFi.h>
#define MQTT_MAX_PACKET_SIZE 256 
#include <PubSubClient.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <freertos/event_groups.h>
#include <freertos/queue.h>
#include <ArduinoOTA.h>   // Nạp code qua WiFi (OTA)
#include <esp_wifi.h>     // đặt dải kênh WiFi 1-13
#include <ESPmDNS.h>      // tìm máy tính theo tên khi IP thay đổi
#include "hethongbangtai.h"
#include "RobotArm6DOF.h"

// Tên/mật khẩu WiFi và địa chỉ broker nằm trong include/cau_hinh_mang.h (không đưa lên GitHub).
// Nếu chưa có file đó thì dùng file mẫu: chép cau_hinh_mang.mau.h thành cau_hinh_mang.h rồi sửa.
#if __has_include("cau_hinh_mang.h")
#include "cau_hinh_mang.h"
#else
#warning "Chua co include/cau_hinh_mang.h - dang dung gia tri mau, ESP32 se khong vao duoc WiFi"
#include "cau_hinh_mang.mau.h"
#endif

const char* ssid        = WIFI_SSID;
const char* password    = WIFI_MAT_KHAU;
const char* mqtt_broker = MQTT_BROKER_IP;
const char* mqtt_ten_may = MQTT_BROKER_TEN_MAY;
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
#define MO_KHOA_KHONG_NHAN_MS 1000 // mở khóa sau khi hộp không nhãn đi qua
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

QueueHandle_t xQueueHangHoa;
static EventGroupHandle_t xSuKienHeThong = NULL;

#define BIT_HANG_A          (1 << 0)  
#define BIT_HANG_B          (1 << 1)  
#define BIT_HANG_C          (1 << 2)
#define BIT_VAT_PHAT_HIEN   (1 << 3)  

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

// Khởi tạo OTA: khi bắt đầu nhận firmware thì dừng băng tải và khóa cảm biến để an toàn
void khoiTaoOTA() {
  ArduinoOTA.setHostname(ota_hostname);
  ArduinoOTA.setPassword(ota_password);
  ArduinoOTA.onStart([]() {
    dang_gap_hang = true;                                  // chặn kích hoạt gắp mới
    detachInterrupt(digitalPinToInterrupt(CHAN_CAM_BIEN));
    dungBangTai();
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

void callback(char* topic, byte* payload, unsigned int length) {
  // Bỏ khoảng trắng hai đầu, không cấp phát bộ nhớ động
  while (length > 0 && isspace(payload[length - 1])) length--;
  while (length > 0 && isspace(payload[0])) { payload++; length--; }

  char loai_hang_moi = '\0';
  bool co_tien_to = (length == 4 && memcmp(payload, "QR_", 3) == 0);
  if (length == 1 || co_tien_to) {
    char chu = (char)payload[length - 1];
    if (chu == 'A' || chu == 'B' || chu == 'C') loai_hang_moi = chu;
  }

  if (loai_hang_moi != '\0') {
    Serial.print("=> AI Da day vao Hang Doi: "); Serial.println(loai_hang_moi);
    xQueueSend(xQueueHangHoa, &loai_hang_moi, 0); 
    st_cam_bien = "ĐÃ LƯU HÀNG ĐỢI";
    can_cap_nhat_web = true;
  }
}

void LuongXuLyMQTT(void *pvParameters) {
  for (;;) {
    if (!client.connected()) {
      Serial.print("[MQTT] Dang ket noi...");
      int so_lan_loi = 0;
      while (!client.connect("LeVanLuc_22032004_ESP32_Client")) {
        vTaskDelay(pdMS_TO_TICKS(1000)); Serial.print(".");
        // Sau 3 lần lỗi: máy tính có thể đã đổi IP -> tìm lại theo tên máy qua mDNS
        if (++so_lan_loi % 3 == 0 && mqtt_ten_may[0] != '\0' && WiFi.status() == WL_CONNECTED) {
          IPAddress ip = MDNS.queryHost(mqtt_ten_may, 2000);
          if (ip != IPAddress(0, 0, 0, 0)) {
            Serial.printf("\n[MQTT] Tim thay %s tai %s\n", mqtt_ten_may, ip.toString().c_str());
            client.setServer(ip, mqtt_port);
          } else {
            Serial.printf("\n[MQTT] Khong ket noi duoc %s, cung khong tim thay may '%s' (trang thai %d)\n",
                          mqtt_broker, mqtt_ten_may, client.state());
          }
        }
      }
      Serial.println(" OK!");
      client.subscribe(topic_phan_loai);
      can_cap_nhat_web = true; 
    }
    client.loop(); 
    if (can_cap_nhat_web) { guiDuLieuGiaoDien(); can_cap_nhat_web = false; }
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}

void LuongLogicHeThong(void *pvParameters) {
  for (;;) {
    EventBits_t bits = xEventGroupWaitBits(xSuKienHeThong, BIT_VAT_PHAT_HIEN, pdTRUE, pdTRUE, portMAX_DELAY);

    if (bits & BIT_VAT_PHAT_HIEN) {
      dang_gap_hang = true; // khóa cảm biến để tránh chớp tắt khi gắp hàng

      char loai_hang_can_gap;
      
      // -------------------------------------------------------------
      // BÍ QUYẾT BÙ TRỄ MẠNG (Tạm dừng tối đa 500ms để chờ lệnh MQTT tới)
      // -------------------------------------------------------------
      if (xQueueReceive(xQueueHangHoa, &loai_hang_can_gap, pdMS_TO_TICKS(CHO_NHAN_MS)) == pdPASS) {
        Serial.print("[LOGIC] VAT DEN! Goi canh tay gap loai: "); Serial.println(loai_hang_can_gap);
        dungBangTai(); st_bang_tai = "DỪNG"; can_cap_nhat_web = true;
        
        if (loai_hang_can_gap == 'A') xEventGroupSetBits(xSuKienHeThong, BIT_HANG_A);
        else if (loai_hang_can_gap == 'B') xEventGroupSetBits(xSuKienHeThong, BIT_HANG_B);
        else if (loai_hang_can_gap == 'C') xEventGroupSetBits(xSuKienHeThong, BIT_HANG_C);

        xTaskNotifyGive(TaskCanhTayHandle);
      } else {
        Serial.println("[LOGIC] Hang rỗng/Khong co QR -> CHO TROI VÀO THUNG RAC!");
        vTaskDelay(pdMS_TO_TICKS(MO_KHOA_KHONG_NHAN_MS));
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

  xQueueHangHoa = xQueueCreate(10, sizeof(char)); 
  xSuKienHeThong = xEventGroupCreate();
  
  initHeThongBangTai(); initRobotArm6DOF();
  pinMode(CHAN_CAM_BIEN, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(CHAN_CAM_BIEN), ngatCamBienE18, FALLING);

  // In lý do mỗi lần WiFi bị ngắt/từ chối để chẩn đoán (mã lý do của ESP-IDF)
  WiFi.onEvent([](WiFiEvent_t su_kien, WiFiEventInfo_t thong_tin) {
    Serial.printf("\n[WIFI] Bi ngat, ly do %d", (int)thong_tin.wifi_sta_disconnected.reason);
  }, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);

  WiFi.mode(WIFI_STA);
  // Mặc định ESP32 chỉ chủ động dò kênh 1-11; hotspot điện thoại hay phát ở kênh 12-13
  // nên phải khai báo dải kênh 1-13 (hợp lệ tại Việt Nam), nếu không sẽ rất khó thấy mạng.
  wifi_country_t quoc_gia = {"VN", 1, 13, 20, WIFI_COUNTRY_POLICY_MANUAL};
  esp_wifi_set_country(&quoc_gia);
  // Quét một lần để biết ESP32 có thấy mạng không và sóng mạnh yếu thế nào
  int so_mang = WiFi.scanNetworks();
  bool thay_mang = false;
  for (int i = 0; i < so_mang; i++) {
    if (WiFi.SSID(i) == ssid) {
      thay_mang = true;
      Serial.printf("[WIFI] Thay \"%s\": song %d dBm, kenh %d, bao mat %d\n",
                    ssid, (int)WiFi.RSSI(i), (int)WiFi.channel(i), (int)WiFi.encryptionType(i));
    }
  }
  if (!thay_mang) Serial.printf("[WIFI] KHONG thay mang \"%s\" (quet duoc %d mang)\n", ssid, so_mang);
  WiFi.scanDelete();

  Serial.printf("[WIFI] Dang ket noi \"%s\"", ssid);
  WiFi.begin(ssid, password);
  int so_lan_cho = 0;
  while (WiFi.status() != WL_CONNECTED) {
    delay(500); Serial.print(".");
    // Lần nối đầu đôi khi bị treo: cứ 10 giây chưa vào được thì ngắt và nối lại từ đầu
    if (++so_lan_cho % 20 == 0) {
      Serial.printf("\n[WIFI] Chua vao duoc (trang thai %d), thu lai", (int)WiFi.status());
      WiFi.disconnect(); delay(200); WiFi.begin(ssid, password);
    }
  }
  Serial.println(" OK! IP: " + WiFi.localIP().toString());
  khoiTaoOTA();

  client.setServer(mqtt_broker, mqtt_port);
  client.setCallback(callback);

  xTaskCreatePinnedToCore(LuongXuLyMQTT,    "Task_MQTT",  3072, NULL, 1, NULL,               0);
  xTaskCreatePinnedToCore(LuongLogicHeThong,"Task_Logic", 3072, NULL, 3, NULL,               1);
  xTaskCreatePinnedToCore(LuongCanhTay6DOF, "Task_Arm",   4096, NULL, 2, &TaskCanhTayHandle, 1);

  st_bang_tai = "ĐANG CHẠY"; can_cap_nhat_web = true;
  chayBangTai();
  Serial.printf("[BANG TAI] Da ra lenh chay: khoi dong %d/255 trong %d ms, sau do %d/255\n",
                XUNG_KHOI_DONG, THOI_GIAN_TANG_TOC_MS, TOC_DO_BANG_TAI);
}

void loop() {
  ArduinoOTA.handle();               // phải gọi thường xuyên để nhận firmware qua WiFi
  vTaskDelay(pdMS_TO_TICKS(20));
}