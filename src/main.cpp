#include <Arduino.h>
#include <WiFi.h>
#define MQTT_MAX_PACKET_SIZE 256 
#include <PubSubClient.h>
#include <freertos/FreeRTOS.h>
#include <freertos/task.h>
#include <freertos/event_groups.h>
#include "hethongbangtai.h"
#include "RobotArm6DOF.h"

const char* ssid        = "DACN3";
const char* password    = "12345678";
const char* mqtt_broker = "10.220.54.61";
const int   mqtt_port   = 1883;
const char* topic_phan_loai = "vku/levanluc/hethong_phanloai_2026";

WiFiClient espClient;
PubSubClient client(espClient);

int dem_A = 0;
int dem_B = 0;
int dem_C = 0;

String st_bang_tai = "DỪNG";
String st_canh_tay = "ĐANG NGỦ";
String st_cam_bien = "ĐANG NGỦ";

void guiDuLieuGiaoDien() {
  if (client.connected()) {
    String payload = "{";
    payload += "\"A\":" + String(dem_A) + ",";
    payload += "\"B\":" + String(dem_B) + ",";
    payload += "\"C\":" + String(dem_C) + ",";
    payload += "\"bt\":\"" + st_bang_tai + "\",";
    payload += "\"ct\":\"" + st_canh_tay + "\",";
    payload += "\"cb\":\"" + st_cam_bien + "\"";
    payload += "}";
    
    client.publish("vku/levanluc/hethong_phanloai_2026/dash", payload.c_str(), true);
  }
}

static EventGroupHandle_t xSuKienHeThong = NULL;

#define BIT_HANG_A          (1 << 0)  
#define BIT_HANG_B          (1 << 1)  
#define BIT_VAT_PHAT_HIEN   (1 << 2)  
#define BITS_CAM_BIEN_THUC  (BIT_HANG_A | BIT_HANG_B)

TaskHandle_t TaskCanhTayHandle = NULL;

void IRAM_ATTR ngatCamBienE18() {
  BaseType_t xHigherPriorityTaskWoken = pdFALSE;
  EventBits_t bits = xEventGroupGetBitsFromISR(xSuKienHeThong);
  if (bits & BITS_CAM_BIEN_THUC) {
    xEventGroupSetBitsFromISR(xSuKienHeThong, BIT_VAT_PHAT_HIEN, &xHigherPriorityTaskWoken);
    portYIELD_FROM_ISR(xHigherPriorityTaskWoken);
  }
}

void callback(char* topic, byte* payload, unsigned int length) {
  String message = "";
  for (unsigned int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  message.trim(); 
  
  Serial.println("[MQTT] Nhan lenh AI: " + message);

  if (message == "QR_C" || message == "C") {
    dem_C++; 
    st_cam_bien = "ĐANG NGỦ";
    guiDuLieuGiaoDien();
    xEventGroupClearBits(xSuKienHeThong, BITS_CAM_BIEN_THUC | BIT_VAT_PHAT_HIEN);
  }
  else if (message == "QR_A" || message == "A") {
    st_cam_bien = "ĐANG THỨC";
    guiDuLieuGiaoDien();
    xEventGroupClearBits(xSuKienHeThong, BIT_HANG_B | BIT_VAT_PHAT_HIEN);
    xEventGroupSetBits(xSuKienHeThong, BIT_HANG_A);
  }
  else if (message == "QR_B" || message == "B") {
    st_cam_bien = "ĐANG THỨC";
    guiDuLieuGiaoDien();
    xEventGroupClearBits(xSuKienHeThong, BIT_HANG_A | BIT_VAT_PHAT_HIEN);
    xEventGroupSetBits(xSuKienHeThong, BIT_HANG_B);
  }
}

void LuongXuLyMQTT(void *pvParameters) {
  for (;;) {
    if (!client.connected()) {
      Serial.print("[MQTT] Dang ket noi...");
      while (!client.connect("LeVanLuc_22032004_ESP32_Client")) {
        Serial.print(".");
        vTaskDelay(pdMS_TO_TICKS(1000));
      }
      Serial.println(" OK!");
      client.subscribe(topic_phan_loai);
    }
    client.loop();
    vTaskDelay(pdMS_TO_TICKS(10));
  }
}

void LuongLogicHeThong(void *pvParameters) {
  for (;;) {
    EventBits_t bits = xEventGroupWaitBits(
      xSuKienHeThong,
      BIT_VAT_PHAT_HIEN,   
      pdFALSE,             
      pdTRUE,              
      portMAX_DELAY        
    );

    if ((bits & BIT_VAT_PHAT_HIEN) && (bits & BITS_CAM_BIEN_THUC)) {
      dungBangTai();
      st_bang_tai = "DỪNG";
      guiDuLieuGiaoDien();
      xTaskNotifyGive(TaskCanhTayHandle);
    }
    else if (bits & BIT_VAT_PHAT_HIEN) {
      xEventGroupClearBits(xSuKienHeThong, BIT_VAT_PHAT_HIEN);
    }
  }
}

void LuongCanhTay6DOF(void *pvParameters) {
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    EventBits_t bits = xEventGroupGetBits(xSuKienHeThong);

    if (bits & BIT_HANG_A) {
      dem_A++; 
      st_canh_tay = "GẮP HÀNG A";
      st_cam_bien = "PHÁT HIỆN VẬT";
      guiDuLieuGiaoDien();
      gapHangA();
      st_canh_tay = "ĐANG NGỦ";
      guiDuLieuGiaoDien();
    }
    else if (bits & BIT_HANG_B) {
      dem_B++; 
      st_canh_tay = "GẮP HÀNG B";
      st_cam_bien = "PHÁT HIỆN VẬT";
      guiDuLieuGiaoDien();
      gapHangB();
      st_canh_tay = "ĐANG NGỦ";
      guiDuLieuGiaoDien();
    }

    int demCho = 0;
    while (digitalRead(13) == LOW && demCho < 100) { 
      vTaskDelay(pdMS_TO_TICKS(50));
      demCho++;
    }

    xEventGroupClearBits(xSuKienHeThong, BIT_HANG_A | BIT_HANG_B | BIT_VAT_PHAT_HIEN);

    vTaskDelay(pdMS_TO_TICKS(300)); 
    chayBangTai();
    st_bang_tai = "Đang chạy";
    guiDuLieuGiaoDien();
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n[SYS] Khoi dong he thong...");

  xSuKienHeThong = xEventGroupCreate();
  if (xSuKienHeThong == NULL) {
    Serial.println("[SYS] Loi EventGroup. Restarting...");
    ESP.restart();
  }

  initHeThongBangTai();
  initRobotArm6DOF();

  pinMode(13, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(13), ngatCamBienE18, FALLING);

  WiFi.mode(WIFI_STA);
  Serial.print("[WIFI] Dang ket noi "); Serial.print(ssid);
  WiFi.begin(ssid, password);

  int retry = 0;
  while (WiFi.status() != WL_CONNECTED && retry < 20) {
    delay(500); Serial.print("."); retry++;
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println(" OK! IP: " + WiFi.localIP().toString());
  } else {
    Serial.println(" LOI! Restarting...");
    ESP.restart();
  }

  client.setServer(mqtt_broker, mqtt_port);
  client.setCallback(callback);

  xTaskCreatePinnedToCore(LuongXuLyMQTT,    "Task_MQTT",  3072, NULL, 1, NULL,               0);
  xTaskCreatePinnedToCore(LuongLogicHeThong,"Task_Logic", 3072, NULL, 3, NULL,               1);
  xTaskCreatePinnedToCore(LuongCanhTay6DOF, "Task_Arm",   4096, NULL, 2, &TaskCanhTayHandle, 1);

  Serial.println("[SYS] Tasks OK. Bang tai chay!");
  chayBangTai();
  st_bang_tai = "Đang chạy";
  guiDuLieuGiaoDien();
}

void loop() {
  vTaskDelay(pdMS_TO_TICKS(1000)); 
}