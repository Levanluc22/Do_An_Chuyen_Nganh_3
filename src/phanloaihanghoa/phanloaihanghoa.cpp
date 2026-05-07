#include <WiFi.h>
#include <WebServer.h>
#include <Arduino.h>

// Include các file header hệ thống con
#include "hethongbangtai.h"
#include "RobotArm.h" // Điều khiển servo gạt

WebServer server(80);

// --- Biến thống kê ---
String data_moi_nhat = "Chưa có";
int countA = 0;
int countB = 0;
int countC = 0; // Đếm hàng trôi qua

// --- GIAO DIỆN WEB (HTML) ---
const char index_html[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html>
<head>
  <title>Hệ Thống Phân Loại (Gạt có trễ)</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta charset="utf-8">
  <style>
    body { font-family: Arial, sans-serif; text-align: center; margin: 0; padding: 20px; background-color: #f0f2f5; }
    .container { max-width: 800px; margin: auto; background: white; padding: 30px; border-radius: 15px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
    h1 { color: #333; margin-bottom: 30px; }
    .main-status-box { background-color: #e7f3fe; border-left: 6px solid #2196F3; padding: 20px; margin-bottom: 30px; text-align: left; border-radius: 5px; }
    .data-value { font-size: 1.5em; font-weight: bold; color: #d9534f; }
    .stats-container { display: flex; justify-content: space-around; flex-wrap: wrap; gap: 15px; }
    .stat-box { flex: 1; min-width: 150px; padding: 20px; border-radius: 10px; color: white; text-align: center; }
    .stat-box.a { background-color: #28a745; }
    .stat-box.b { background-color: #ffc107; color: black; }
    .stat-box.c { background-color: #6c757d; } /* Màu xám cho C */
    .stat-count { font-size: 2.5em; font-weight: bold; display: block; }
    .stat-label { font-size: 1.1em; }
    .footer { margin-top: 40px; font-size: 0.8em; color: #777; }
  </style>
  <script>
    setInterval(function() {
      fetch('/status').then(response => response.json()).then(data => {
          document.getElementById("latestData").innerText = data.last;
          document.getElementById("countA").innerText = data.cA;
          document.getElementById("countB").innerText = data.cB;
          document.getElementById("countC").innerText = data.cC;
        });
    }, 1000);
  </script>
</head>
<body>
  <div class="container">
    <h1>Hệ Thống Phân Loại (Gạt có trễ)</h1>
    <div class="main-status-box">
      <strong>Vừa nhận diện: </strong><span id="latestData" class="data-value">...</span>
    </div>
    <div class="stats-container">
      <div class="stat-box a"><span id="countA" class="stat-count">0</span><span class="stat-label">Hộp A (Gạt sau 2s)</span></div>
      <div class="stat-box b"><span id="countB" class="stat-count">0</span><span class="stat-label">Hộp B (Gạt sau 3s)</span></div>
      <div class="stat-box c"><span id="countC" class="stat-count">0</span><span class="stat-label">Trôi qua (C/Lỗi)</span></div>
    </div>
    <div class="footer">Hệ thống chạy tự động. Băng tải luôn chạy.</div>
  </div>
</body>
</html>
)rawliteral";

void xuLyTrangChu() { server.send(200, "text/html", index_html); }
void xuLyTrangThai() {
  String json = "{\"last\":\"" + data_moi_nhat + "\",\"cA\":" + String(countA) + ",\"cB\":" + String(countB) + ",\"cC\":" + String(countC) + "}";
  server.send(200, "application/json", json);
}

// ============================================================================
// --- XỬ LÝ DỮ LIỆU TỪ PYTHON (LOGIC CHÍNH) ---
// ============================================================================
void xuLyDuLieuTuPython() {
  if (server.hasArg("value")) {
    String data_nhan_duoc = server.arg("value");
    data_moi_nhat = data_nhan_duoc;
    Serial.print(">>> Python gửi: "); Serial.println(data_nhan_duoc);

    if (data_nhan_duoc == "QR_A") {
      countA++;
      // Gọi hàm gạt A (Hàm này sẽ tự động đợi 2s bên trong nó)
      thucHienGacA_CoTre();

    } else if (data_nhan_duoc == "QR_B") {
      countB++;
      // Gọi hàm gạt B (Hàm này sẽ tự động đợi 3s bên trong nó)
      thucHienGacB_CoTre();

    } else {
      Serial.println("-> Hàng C hoặc Lỗi. Không làm gì, để trôi qua.");
      countC++;
      // Không gọi hàm servo nào cả. Băng tải vẫn chạy.
    }
    server.send(200, "text/plain", "OK");
  } else {
    server.send(400, "text/plain", "Lỗi");
  }
}

void initWebServer() {
  const char* ssid = "YOUR_SSID";
  const char* password = "YOUR_PASSWORD";
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.println("WiFi Connected!"); Serial.println(WiFi.localIP());

  server.on("/", xuLyTrangChu);
  server.on("/status", xuLyTrangThai);
  server.on("/data", xuLyDuLieuTuPython);
  server.begin();
}

// --- SETUP ---
void setup() {
  Serial.begin(115200); delay(1000);
  Serial.println("\n--- BẮT ĐẦU HỆ THỐNG ---");
  
  initHeThongBangTai(); // Khởi tạo băng tải
  initHeThongGac();     // Khởi tạo 2 servo gạt
  initWebServer();      // Khởi tạo Web

  Serial.println("--- HỆ THỐNG SẴN SÀNG ---");
  Serial.println("Băng tải bắt đầu chạy LIÊN TỤC...");
  chayBangTai(); // Cho băng tải chạy ngay từ đầu và không bao giờ dừng
}

// --- LOOP ---
void loop() {
  // Chỉ lắng nghe tín hiệu từ Python.
  // Khi có tín hiệu A hoặc B, nó sẽ nhảy vào hàm xử lý và đợi 2s/3s ở đó.
  server.handleClient();
}