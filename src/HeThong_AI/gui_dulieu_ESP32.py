import paho.mqtt.client as mqtt
import config as ch

# --- CẤU HÌNH MQTT LOCAL BROKER ---
# Mosquitto chạy ngay trên máy tính này nên luôn dùng địa chỉ cục bộ,
# không phụ thuộc máy đang ở mạng WiFi nào. (ESP32 thì cần IP LAN của máy tính.)
MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_TOPIC = "vku/levanluc/hethong_phanloai_2026"

client = mqtt.Client()


def _khi_ket_noi(*_):
    # Gửi cửa sổ tuổi nhãn cho ESP32 mỗi lần (tái) kết nối broker.
    # Tin "retained": ESP32 bật sau main.py vẫn nhận được.
    tuoi_min, tuoi_max = ch.CUA_SO_TUOI_NHAN_MS
    client.publish(MQTT_TOPIC + "/cauhinh", f"{tuoi_min},{tuoi_max}", retain=True)
    print(f"[NETWORK] Cửa sổ tuổi nhãn gửi cho ESP32: {tuoi_min}-{tuoi_max} ms")


client.on_connect = _khi_ket_noi


def ket_noi_mqtt():
    """Hàm này được gọi 1 lần khi chạy main.py để bắt đầu kết nối"""
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start()  # Duy trì luồng kết nối ngầm
        print("[NETWORK] Đã kết nối MQTT Local Broker thành công!")
    except Exception as e:
        print(
            f"[LỖI CONNECT] Không thể kết nối tới Mosquitto Broker. Hãy chắc chắn bạn đã start Service Mosquitto! Chi tiết: {e}"
        )


def gui_lenh_dieu_khien(loai_hang):
    try:
        client.publish(MQTT_TOPIC, loai_hang)
        # THÊM LẠI LOG NÀY ĐỂ YÊN TÂM LỆNH ĐÃ BAY ĐI
        print(f">>> ĐÃ GỬI LỆNH XUỐNG ESP32: {loai_hang}")
    except Exception as e:
        print(f"[LỖI SEND] Mạng chập chờn, không thể gửi dữ liệu MQTT: {e}")


def gui_yeu_cau_tam_dung(so_ms):
    """Nhờ ESP32 dừng băng tải một nhịp ngắn để camera chụp được mã QR đứng yên."""
    try:
        client.publish(MQTT_TOPIC + "/dieukhien", f"DUNG,{int(so_ms)}")
    except Exception as e:
        print(f"[LỖI SEND] Không gửi được yêu cầu tạm dừng: {e}")
