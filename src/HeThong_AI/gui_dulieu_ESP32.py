import paho.mqtt.client as mqtt

# --- CẤU HÌNH MQTT LOCAL BROKER ---
# Mosquitto chạy ngay trên máy tính này nên luôn dùng địa chỉ cục bộ,
# không phụ thuộc máy đang ở mạng WiFi nào. (ESP32 thì cần IP LAN của máy tính.)
MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_TOPIC = "vku/levanluc/hethong_phanloai_2026"

client = mqtt.Client()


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
