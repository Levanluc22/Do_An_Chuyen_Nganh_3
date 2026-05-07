import requests
import threading
import config as ch

def _gui_ngam(chuoi_du_lieu):
    """Hàm chạy ngầm để gửi HTTP GET"""
    try:
        tham_so = {ch.TEN_THAM_SO: chuoi_du_lieu}
        # print(f"[-> Gửi ESP32]: {chuoi_du_lieu}") # Bỏ comment nếu muốn debug chi tiết
        # Timeout ngắn (1s) để không bị treo nếu ESP32 mất kết nối
        requests.get(ch.URL_ESP32, params=tham_so, timeout=1.0)
    except Exception as e:
        print(f"[X Lỗi gửi ESP32]: {e}")

def gui_du_lieu_bat_dong_bo(chuoi_du_lieu):
    """
    Tạo một luồng (thread) mới để gửi dữ liệu đi ngay lập tức
    mà không làm đứng hình camera.
    """
    luong_gui = threading.Thread(target=_gui_ngam, args=(chuoi_du_lieu,))
    luong_gui.daemon = True 
    luong_gui.start()