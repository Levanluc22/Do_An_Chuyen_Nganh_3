#include "cong_cau_hinh.h"
#include <WiFi.h>
#include <WebServer.h>
#include <Update.h>
#include <Preferences.h>
#include <esp_wifi.h>

#if __has_include("cau_hinh_mang.h")
#include "cau_hinh_mang.h"
#else
#warning "Chua co include/cau_hinh_mang.h - dang dung gia tri mau"
#include "cau_hinh_mang.mau.h"
#endif

// Mạng WiFi do ESP32 tự phát. Đổi trong include/cau_hinh_mang.h (mật khẩu tối thiểu 8 ký tự).
#ifndef AP_SSID
#define AP_SSID "ESP32-BangTai"
#endif
#ifndef AP_MAT_KHAU
#define AP_MAT_KHAU "bangtai2026"
#endif

#define THOI_GIAN_THU_NOI_MS   10000   // mỗi lần thử vào WiFi kéo dài tối đa ngần này
#define NGHI_GIUA_HAI_LAN_MS   15000   // nghỉ giữa hai lần thử (lúc thử, mạng AP bị chập chờn)
#define NGHI_KHI_CO_KHACH_MS   60000   // đang có máy vào mạng AP thì thử thưa hơn để trang web ổn định

CauHinhMang cau_hinh;

static WebServer may_chu(80);
static Preferences bo_nho;
static void (*ham_dung_an_toan)() = nullptr;
static void (*ham_ghi_trang_thai)(char*, size_t) = nullptr;

enum TrangThaiWiFi { CHO_THU, DANG_NOI, DA_NOI };
static TrangThaiWiFi tt_wifi = CHO_THU;
static uint32_t moc_wifi = 0;          // DANG_NOI: lúc bắt đầu thử; CHO_THU: lúc được thử tiếp
static int ly_do_ngat_cuoi = 0;

static bool nap_bi_tu_choi = false;    // phiên nạp firmware hiện tại không hợp lệ
static const char* loi_nap = "";
static uint32_t moc_khoi_dong_lai = 0; // khác 0: khởi động lại khi millis() vượt mốc này

// ------------------------------------------------------------------ cấu hình trong flash
static void docCauHinh() {
  bo_nho.begin("mang", false);   // mở ghi được để lần đầu tự tạo vùng nhớ
  strlcpy(cau_hinh.ssid,         bo_nho.getString("ssid", WIFI_SSID).c_str(),            sizeof(cau_hinh.ssid));
  strlcpy(cau_hinh.mat_khau,     bo_nho.getString("mk",   WIFI_MAT_KHAU).c_str(),        sizeof(cau_hinh.mat_khau));
  strlcpy(cau_hinh.mqtt_ip,      bo_nho.getString("mqtt", MQTT_BROKER_IP).c_str(),       sizeof(cau_hinh.mqtt_ip));
  strlcpy(cau_hinh.mqtt_ten_may, bo_nho.getString("may",  MQTT_BROKER_TEN_MAY).c_str(),  sizeof(cau_hinh.mqtt_ten_may));
  bo_nho.end();
}

static void luuCauHinh() {
  bo_nho.begin("mang", false);
  bo_nho.putString("ssid", cau_hinh.ssid);
  bo_nho.putString("mk",   cau_hinh.mat_khau);
  bo_nho.putString("mqtt", cau_hinh.mqtt_ip);
  bo_nho.putString("may",  cau_hinh.mqtt_ten_may);
  bo_nho.end();
}

// ------------------------------------------------------------------ tiện ích
// Vào từ mạng AP (192.168.4.x) thì không hỏi mật khẩu vì mạng AP đã có mật khẩu WPA2.
// Vào từ mạng WiFi chung thì phải đăng nhập.
static bool duocPhep() {
  if (may_chu.client().localIP() == WiFi.softAPIP()) return true;
  if (may_chu.authenticate("admin", AP_MAT_KHAU)) return true;
  return false;
}

static bool kiemTraQuyen() {
  if (duocPhep()) return true;
  may_chu.requestAuthentication(BASIC_AUTH, "ESP32 bang tai");
  return false;
}

static String thoatJson(const String& s) {
  String kq;
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    if (c == '"' || c == '\\') { kq += '\\'; kq += c; }
    else if ((uint8_t)c < 0x20) kq += ' ';
    else kq += c;
  }
  return kq;
}

static void henKhoiDongLai(uint32_t sau_ms) {
  if (ham_dung_an_toan) ham_dung_an_toan();
  moc_khoi_dong_lai = millis() + sau_ms;
  if (moc_khoi_dong_lai == 0) moc_khoi_dong_lai = 1;
}

// ------------------------------------------------------------------ trang web
static const char TRANG_CHINH[] PROGMEM = R"HTML(<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>ESP32 băng tải</title>
<style>
body{font-family:system-ui,Arial,sans-serif;margin:0;background:#f3f4f6;color:#111}
main{max-width:520px;margin:0 auto;padding:12px}
h1{font-size:20px;margin:8px 0 12px}h2{font-size:16px;margin:0 0 10px}
section{background:#fff;border-radius:10px;padding:14px;margin-bottom:12px;box-shadow:0 1px 3px #0002}
label{display:block;font-size:13px;margin:10px 0 4px;color:#444}
input,select,button{width:100%;box-sizing:border-box;font-size:16px;padding:10px;border:1px solid #bbb;border-radius:8px}
button{background:#0b63ce;color:#fff;border:0;margin-top:12px;font-weight:600}
button.phu{background:#e5e7eb;color:#111}button:disabled{opacity:.5}
table{width:100%;border-collapse:collapse;font-size:14px}td{padding:4px 0;vertical-align:top}td:first-child{color:#555;width:42%}
.ok{color:#0a7d32;font-weight:600}.loi{color:#c62828;font-weight:600}
progress{width:100%;height:18px;margin-top:10px}small{color:#555;display:block;margin-top:6px;line-height:1.4}
</style></head><body><main>
<h1>ESP32 băng tải phân loại</h1>

<section><h2>Trạng thái</h2><table id="tt"><tr><td>Đang tải…</td></tr></table></section>

<section><h2>Kết nối WiFi</h2>
<form id="fw" method="post" action="/luu">
<label>Mạng tìm thấy quanh đây</label>
<select id="ds"><option value="">(bấm "Quét mạng")</option></select>
<button type="button" class="phu" id="quet">Quét mạng</button>
<label>Tên WiFi</label><input name="ssid" id="ssid" maxlength="32" required>
<label>Mật khẩu WiFi (để trống = giữ mật khẩu cũ nếu không đổi tên mạng)</label>
<input name="mk" type="password" maxlength="64" autocomplete="off">
<label>IP máy tính chạy MQTT (Mosquitto)</label><input name="mqtt" id="mqtt" maxlength="39" required>
<label>Tên máy tính (tìm lại qua mDNS khi IP đổi, có thể để trống)</label><input name="may" id="may" maxlength="39">
<button type="submit">Lưu và khởi động lại</button>
<small>ESP32 chỉ bắt được WiFi 2,4 GHz. Sau khi lưu, ESP32 khởi động lại (mất khoảng 10 giây).</small>
</form></section>

<section><h2>Nạp firmware</h2>
<input type="file" id="tep" accept=".bin">
<button id="nap">Nạp firmware</button>
<progress id="td" value="0" max="100" hidden></progress>
<div id="kq"></div>
<small>Chọn tệp <b>.pio/build/esp32dev/firmware.bin</b> (sau khi bấm Build trong PlatformIO).
Băng tải dừng khi bắt đầu nạp; nạp xong ESP32 tự khởi động lại. Nạp lỗi thì firmware cũ vẫn còn.</small>
</section>
</main><script>
const $=i=>document.getElementById(i);let daDien=false;
function h(s){return String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
async function tt(){try{const d=await(await fetch('/trangthai')).json();
if(!daDien){$('ssid').value=d.ssid;$('mqtt').value=d.mqtt_ip;$('may').value=d.may;daDien=true}
const w=d.wifi?'<span class=ok>Đã vào "'+h(d.ssid)+'"</span> – '+d.ip+' ('+d.rssi+' dBm, kênh '+d.kenh+')'
:'<span class=loi>Chưa vào được "'+h(d.ssid)+'"</span>'+(d.ly_do?' (mã lỗi '+d.ly_do+')':'');
$('tt').innerHTML='<tr><td>WiFi</td><td>'+w+'</td></tr>'
+'<tr><td>MQTT</td><td>'+(d.mqtt?'<span class=ok>Đã kết nối</span>':'<span class=loi>Chưa kết nối</span>')+' – '+h(d.mqtt_ip)+'</td></tr>'
+'<tr><td>Băng tải</td><td>'+h(d.bt)+'</td></tr><tr><td>Cánh tay</td><td>'+h(d.ct)+'</td></tr>'
+'<tr><td>Đã gắp</td><td>A: '+d.A+' · B: '+d.B+' · C: '+d.C+'</td></tr>'
+'<tr><td>Mạng của ESP32</td><td>'+h(d.ap)+' – 192.168.4.1 ('+d.khach+' máy đang vào)</td></tr>'
+'<tr><td>Firmware</td><td>biên dịch '+h(d.ban)+'</td></tr>'
+'<tr><td>Đã chạy</td><td>'+Math.floor(d.chay/60)+' phút '+(d.chay%60)+' giây</td></tr>'}catch(e){}}
tt();setInterval(tt,3000);
$('quet').onclick=async()=>{const b=$('quet');b.disabled=true;b.textContent='Đang quét (khoảng 5 giây)…';
try{const a=await(await fetch('/quet')).json();
$('ds').innerHTML='<option value="">— chọn mạng ('+a.length+') —</option>'+a.map(m=>'<option value="'+h(m.ssid)+'">'+h(m.ssid)+' ('+m.rssi+' dBm'+(m.khoa?', có mật khẩu':'')+')</option>').join('')}
catch(e){$('ds').innerHTML='<option value="">Quét lỗi, thử lại</option>'}
b.disabled=false;b.textContent='Quét mạng'};
$('ds').onchange=()=>{if($('ds').value)$('ssid').value=$('ds').value};
$('nap').onclick=()=>{const f=$('tep').files[0];if(!f){$('kq').innerHTML='<span class=loi>Chưa chọn tệp .bin</span>';return}
const x=new XMLHttpRequest(),fd=new FormData();fd.append('firmware',f,f.name);
$('td').hidden=false;$('nap').disabled=true;$('kq').textContent='Đang gửi…';
x.upload.onprogress=e=>{if(e.lengthComputable){$('td').value=e.loaded/e.total*100;$('kq').textContent='Đang gửi '+Math.round(e.loaded/e.total*100)+'%'}};
x.onload=()=>{$('nap').disabled=false;$('kq').innerHTML=x.status==200?'<span class=ok>'+h(x.responseText)+'</span>':'<span class=loi>'+h(x.responseText||('Lỗi '+x.status))+'</span>';
if(x.status==200)setTimeout(()=>location.reload(),15000)};
x.onerror=()=>{$('nap').disabled=false;$('kq').innerHTML='<span class=loi>Mất kết nối khi đang gửi. Kiểm tra lại rồi thử lại.</span>'};
x.open('POST','/nap');x.send(fd)};
</script></body></html>)HTML";

static void trangChinh() {
  if (!kiemTraQuyen()) return;
  may_chu.send_P(200, "text/html; charset=utf-8", TRANG_CHINH);
}

static void trangTrangThai() {
  if (!kiemTraQuyen()) return;
  char he_thong[200] = "";
  if (ham_ghi_trang_thai) ham_ghi_trang_thai(he_thong, sizeof(he_thong));
  bool vao = (WiFi.status() == WL_CONNECTED);
  String j = "{";
  j += "\"wifi\":";      j += vao ? "true" : "false";
  j += ",\"ssid\":\"";   j += thoatJson(cau_hinh.ssid);          j += "\"";
  j += ",\"ip\":\"";     j += vao ? WiFi.localIP().toString() : String(""); j += "\"";
  j += ",\"rssi\":";     j += vao ? (int)WiFi.RSSI() : 0;
  j += ",\"kenh\":";     j += (int)WiFi.channel();
  j += ",\"ly_do\":";    j += vao ? 0 : ly_do_ngat_cuoi;
  j += ",\"mqtt_ip\":\""; j += thoatJson(cau_hinh.mqtt_ip);      j += "\"";
  j += ",\"may\":\"";    j += thoatJson(cau_hinh.mqtt_ten_may);  j += "\"";
  j += ",\"ap\":\"";     j += AP_SSID;                           j += "\"";
  j += ",\"khach\":";    j += (int)WiFi.softAPgetStationNum();
  j += ",\"ban\":\"" __DATE__ " " __TIME__ "\"";
  j += ",\"chay\":";     j += (uint32_t)(millis() / 1000);
  if (he_thong[0]) { j += ","; j += he_thong; }
  j += "}";
  may_chu.send(200, "application/json; charset=utf-8", j);
}

static void trangQuet() {
  if (!kiemTraQuyen()) return;
  // Đang dở một lần thử kết nối thì phải hủy, nếu không lệnh quét sẽ bị từ chối
  if (tt_wifi == DANG_NOI) { WiFi.disconnect(); tt_wifi = CHO_THU; }
  int n = WiFi.scanNetworks();
  String j = "[";
  int da_ghi = 0;
  for (int i = 0; i < n && da_ghi < 25; i++) {
    String ten = WiFi.SSID(i);
    if (ten.length() == 0) continue;
    bool trung = false;                       // một mạng nhiều bộ phát: chỉ lấy cái mạnh nhất (đã xếp sẵn)
    for (int k = 0; k < i; k++) if (WiFi.SSID(k) == ten) { trung = true; break; }
    if (trung) continue;
    if (da_ghi++) j += ",";
    j += "{\"ssid\":\""; j += thoatJson(ten);
    j += "\",\"rssi\":"; j += (int)WiFi.RSSI(i);
    j += ",\"khoa\":";   j += (WiFi.encryptionType(i) == WIFI_AUTH_OPEN) ? "false" : "true";
    j += "}";
  }
  j += "]";
  WiFi.scanDelete();
  if (tt_wifi == CHO_THU) moc_wifi = millis() + 3000;   // quét xong thì thử kết nối lại sớm
  may_chu.send(200, "application/json; charset=utf-8", j);
}

static void trangLuu() {
  if (!kiemTraQuyen()) return;
  String ten = may_chu.arg("ssid"), mk = may_chu.arg("mk"), mqtt = may_chu.arg("mqtt"), may = may_chu.arg("may");
  ten.trim(); mqtt.trim(); may.trim();
  if (ten.length() == 0 || ten.length() > 32 || mk.length() > 64 || mqtt.length() == 0 || mqtt.length() > 39 || may.length() > 39) {
    may_chu.send(400, "text/plain; charset=utf-8", "Thông tin không hợp lệ (tên WiFi tối đa 32 ký tự, mật khẩu tối đa 64).");
    return;
  }
  bool doi_mang = (ten != cau_hinh.ssid);
  if (mk.length() > 0 || doi_mang) strlcpy(cau_hinh.mat_khau, mk.c_str(), sizeof(cau_hinh.mat_khau));
  strlcpy(cau_hinh.ssid,         ten.c_str(),  sizeof(cau_hinh.ssid));
  strlcpy(cau_hinh.mqtt_ip,      mqtt.c_str(), sizeof(cau_hinh.mqtt_ip));
  strlcpy(cau_hinh.mqtt_ten_may, may.c_str(),  sizeof(cau_hinh.mqtt_ten_may));
  luuCauHinh();
  Serial.printf("[CONG] Da luu cau hinh moi: WiFi \"%s\", MQTT %s -> khoi dong lai\n", cau_hinh.ssid, cau_hinh.mqtt_ip);
  may_chu.send(200, "text/html; charset=utf-8",
    "<!DOCTYPE html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
    "<body style='font-family:system-ui;padding:20px'><h3>Đã lưu.</h3><p>ESP32 đang khởi động lại và sẽ thử vào WiFi mới. "
    "Trang này tự mở lại sau 15 giây (nếu điện thoại/máy tính còn ở trong mạng của ESP32).</p>"
    "<script>setTimeout(()=>location.href='/',15000)</script>");
  henKhoiDongLai(1500);
}

// Nhận từng khối của tệp firmware
static void nhanFirmware() {
  HTTPUpload& tep = may_chu.upload();
  if (tep.status == UPLOAD_FILE_START) {
    nap_bi_tu_choi = false; loi_nap = "";
    if (!duocPhep()) { nap_bi_tu_choi = true; loi_nap = "Chưa đăng nhập."; return; }
    Serial.printf("[CONG] Bat dau nhan firmware: %s\n", tep.filename.c_str());
    if (ham_dung_an_toan) ham_dung_an_toan();
    if (!Update.begin(UPDATE_SIZE_UNKNOWN)) { nap_bi_tu_choi = true; loi_nap = "Không mở được vùng nhớ để ghi firmware."; }
  } else if (tep.status == UPLOAD_FILE_WRITE) {
    if (nap_bi_tu_choi) return;
    // Tệp firmware ESP32 luôn bắt đầu bằng byte 0xE9: chặn việc chọn nhầm tệp
    if (tep.totalSize == 0 && (tep.currentSize == 0 || tep.buf[0] != 0xE9)) {
      nap_bi_tu_choi = true; loi_nap = "Đây không phải tệp firmware ESP32 (.bin)."; Update.abort(); return;
    }
    if (Update.write(tep.buf, tep.currentSize) != tep.currentSize) {
      nap_bi_tu_choi = true; loi_nap = "Lỗi khi ghi firmware vào flash."; Update.abort();
    }
  } else if (tep.status == UPLOAD_FILE_END) {
    if (nap_bi_tu_choi) return;
    if (Update.end(true)) Serial.printf("[CONG] Nhan xong %u byte\n", (unsigned)tep.totalSize);
    else { nap_bi_tu_choi = true; loi_nap = "Tệp firmware hỏng hoặc không đầy đủ."; }
  } else if (tep.status == UPLOAD_FILE_ABORTED) {
    Update.abort(); nap_bi_tu_choi = true; loi_nap = "Việc gửi tệp bị ngắt giữa chừng.";
  }
}

// Sau khi nhận xong toàn bộ tệp
static void ketThucNap() {
  if (!kiemTraQuyen()) return;
  if (nap_bi_tu_choi || !Update.isFinished()) {
    Serial.printf("[CONG] Nap firmware THAT BAI: %s\n", loi_nap);
    may_chu.send(500, "text/plain; charset=utf-8",
                 String("Nạp thất bại: ") + (loi_nap[0] ? loi_nap : "không nhận được tệp.") + " Firmware cũ vẫn còn, ESP32 sẽ khởi động lại.");
    henKhoiDongLai(1500);   // băng tải đã bị dừng lúc bắt đầu nạp -> khởi động lại để chạy bình thường
    return;
  }
  may_chu.send(200, "text/plain; charset=utf-8", "Nạp xong. ESP32 đang khởi động lại, trang sẽ tự tải lại sau 15 giây.");
  henKhoiDongLai(1500);
}

// ------------------------------------------------------------------ khởi tạo và vòng lặp
void khoiTaoCongCauHinh(void (*dung_an_toan)(), void (*ghi_trang_thai)(char*, size_t)) {
  ham_dung_an_toan = dung_an_toan;
  ham_ghi_trang_thai = ghi_trang_thai;
  docCauHinh();

  WiFi.onEvent([](WiFiEvent_t su_kien, WiFiEventInfo_t thong_tin) {
    ly_do_ngat_cuoi = (int)thong_tin.wifi_sta_disconnected.reason;
  }, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);

  WiFi.persistent(false);          // cấu hình do mã này tự lưu, không để lõi WiFi lưu riêng
  WiFi.mode(WIFI_AP_STA);
  // Mặc định ESP32 chỉ dò kênh 1-11; hotspot điện thoại hay phát ở kênh 12-13
  wifi_country_t quoc_gia = {"VN", 1, 13, 20, WIFI_COUNTRY_POLICY_MANUAL};
  esp_wifi_set_country(&quoc_gia);
  WiFi.softAP(AP_SSID, AP_MAT_KHAU, 1, 0, 4);
  Serial.printf("[CONG] Dang phat WiFi \"%s\" - mo http://%s de cau hinh / nap firmware\n",
                AP_SSID, WiFi.softAPIP().toString().c_str());

  may_chu.on("/", HTTP_GET, trangChinh);
  may_chu.on("/trangthai", HTTP_GET, trangTrangThai);
  may_chu.on("/quet", HTTP_GET, trangQuet);
  may_chu.on("/luu", HTTP_POST, trangLuu);
  may_chu.on("/nap", HTTP_POST, ketThucNap, nhanFirmware);
  may_chu.onNotFound([]() { may_chu.sendHeader("Location", "/"); may_chu.send(302, "text/plain", ""); });
  may_chu.begin();

  moc_wifi = millis();             // thử vào WiFi ngay
}

bool wifiDaVao() { return tt_wifi == DA_NOI; }

static void xuLyWiFi() {
  uint32_t bay_gio = millis();
  bool vao = (WiFi.status() == WL_CONNECTED);

  if (vao) {
    if (tt_wifi != DA_NOI) {
      tt_wifi = DA_NOI;
      Serial.printf("\n[WIFI] Da vao \"%s\" - IP %s, song %d dBm, kenh %d\n",
                    cau_hinh.ssid, WiFi.localIP().toString().c_str(), (int)WiFi.RSSI(), (int)WiFi.channel());
    }
    return;
  }

  if (tt_wifi == DA_NOI) {         // vừa rớt mạng: lõi WiFi tự nối lại, cho nó một lượt
    Serial.printf("\n[WIFI] Mat ket noi (ly do %d), dang noi lai\n", ly_do_ngat_cuoi);
    tt_wifi = DANG_NOI; moc_wifi = bay_gio;
    return;
  }

  if (tt_wifi == DANG_NOI) {
    if (bay_gio - moc_wifi > THOI_GIAN_THU_NOI_MS) {
      // Ngừng hẳn rồi nghỉ: trong lúc dò tìm, mạng AP của ESP32 bị chập chờn
      WiFi.disconnect();
      bool co_khach = WiFi.softAPgetStationNum() > 0;
      Serial.printf("[WIFI] Chua vao duoc \"%s\" (ly do %d), thu lai sau %d giay\n", cau_hinh.ssid, ly_do_ngat_cuoi,
                    (co_khach ? NGHI_KHI_CO_KHACH_MS : NGHI_GIUA_HAI_LAN_MS) / 1000);
      tt_wifi = CHO_THU;
      moc_wifi = bay_gio + (co_khach ? NGHI_KHI_CO_KHACH_MS : NGHI_GIUA_HAI_LAN_MS);
    }
    return;
  }

  // CHO_THU
  if ((int32_t)(bay_gio - moc_wifi) >= 0 && cau_hinh.ssid[0] != '\0') {
    Serial.printf("[WIFI] Dang ket noi \"%s\"...\n", cau_hinh.ssid);
    WiFi.begin(cau_hinh.ssid, cau_hinh.mat_khau);
    tt_wifi = DANG_NOI; moc_wifi = bay_gio;
  }
}

void xuLyCongCauHinh() {
  may_chu.handleClient();
  xuLyWiFi();
  if (moc_khoi_dong_lai != 0 && (int32_t)(millis() - moc_khoi_dong_lai) >= 0) {
    Serial.println("[CONG] Khoi dong lai...");
    delay(100);
    ESP.restart();
  }
}
