import time
import sys
import logging
import webbrowser
import cv2
from flask import Flask, Response, send_file

# Chỉ giữ log ERROR từ thư viện werkzeug (Flask) để không bị spam log GET HTTP
log = logging.getLogger("werkzeug")
log.setLevel(logging.ERROR)

from AI_nhandien import BoXuLyAI
from doccam_xuli import LuongCamera
from gui_dulieu_ESP32 import ket_noi_mqtt

app = Flask(__name__)


def tao_luong_video():
    while luong_camera.dang_chay:
        if (
            hasattr(luong_camera, "khung_hinh_hien_tai")
            and luong_camera.khung_hinh_hien_tai is not None
        ):
            thanh_cong, buffer = cv2.imencode(".jpg", luong_camera.khung_hinh_hien_tai)
            if thanh_cong:
                frame = buffer.tobytes()
                yield (
                    b"--frame\r\n" b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n"
                )
        time.sleep(0.03)


@app.route("/video")
def video():
    return Response(
        tao_luong_video(), mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/")
def trang_chu():
    return send_file("dashboard.html")


if __name__ == "__main__":
    print("\n[SYS] KHỞI ĐỘNG HỆ THỐNG PYTHON (AI + CAMERA + MQTT + FLASK)")

    try:
        ket_noi_mqtt()
    except Exception as e:
        print(f"[LỖI] MQTT: {e}")
        sys.exit(1)

    try:
        bo_xu_ly_ai = BoXuLyAI()
    except Exception as e:
        print(f"[LỖI] AI: {e}")
        sys.exit(1)

    try:
        luong_camera = LuongCamera(bo_xu_ly_ai)
    except Exception as e:
        print(f"[LỖI] Camera: {e}")
        sys.exit(1)

    print("[SYS] Đang tự động mở Dashboard Web...")

    try:
        webbrowser.open("http://127.0.0.1:5000")
        app.run(host="0.0.0.0", port=5000, debug=False, use_reloader=False)
    except KeyboardInterrupt:
        print("\n[SYS] Dừng hệ thống từ phím bấm...")
    finally:
        print("[SYS] Đang giải phóng các tài nguyên...")
        if "luong_camera" in locals():
            luong_camera.dung_lai()
        print("[SYS] Đã thoát an toàn.")
