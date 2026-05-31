import paho.mqtt.client as mqtt

# --- CẤU HÌNH MQTT LOCAL BROKER ---
MQTT_BROKER = "10.220.54.61"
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
    """
    Hàm này được gọi khi phát hiện ra mã QR.
    loai_hang truyền vào phải là: 'QR_A', 'QR_B', 'QR_C'
    """
    try:
        client.publish(MQTT_TOPIC, loai_hang)
        # ĐÃ XÓA LOG BÁO GỬI LỆNH TẠI ĐÂY
    except Exception as e:
        print(f"[LỖI SEND] Mạng chập chờn, không thể gửi dữ liệu MQTT: {e}")
