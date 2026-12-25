"""Quay ảnh GỐC cho bộ dữ liệu train lại YOLO (có lớp hàng lỗi), khi băng tải đang chạy.

Mỗi lần quay chỉ thả MỘT nhóm hộp, nên mọi ảnh quay được trong lúc đó chắc chắn thuộc nhóm ấy.

Chạy (phải tắt chương trình chính main.py trước vì webcam chỉ cho một chương trình dùng):
    python tools/quay_dataset.py

Phím (bấm khi cửa sổ xem trước đang được chọn):
    1 = loi   : MỌI loại hàng lỗi gộp chung (mã rách, mã lỗi, hộp trắng không mã, hộp lủng)
    2 = QR_A      3 = QR_B      4 = QR_C     (hộp tốt, mỗi lần chỉ thả một loại)
    5 = nen   : băng tải trống, không có hộp
    SPACE = bắt đầu / dừng quay        q hoặc ESC = thoát
Chỉ đổi nhóm được khi đang DỪNG quay (để không lẫn ảnh giữa hai nhóm).

Ảnh lưu tại RAW/dataset_v3/<phiên>/<nhóm>/<giờphútgiây_mili>.jpg (640x480, không có chữ chồng lên).
Ảnh băng tải trống lẫn trong lúc quay sẽ được lọc bỏ ở bước gán nhãn, không cần canh bấm phím.
"""
import argparse
import os
import sys
import time
from datetime import datetime

import cv2

NHOM = {ord("1"): "loi", ord("2"): "QR_A", ord("3"): "QR_B", ord("4"): "QR_C", ord("5"): "nen"}
MO_TA = {"loi": "1 LOI (rach / ma loi / hop trang / lung)", "QR_A": "2 QR_A", "QR_B": "3 QR_B",
         "QR_C": "4 QR_C", "nen": "5 NEN (bang tai trong)"}
RONG, CAO = 640, 480


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phien", default=datetime.now().strftime("%Y%m%d_%H%M"),
                    help="Tên phiên quay (mặc định: ngày_giờ lúc mở chương trình)")
    ap.add_argument("--ra", default=os.path.join("RAW", "dataset_v3"))
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--fps", type=float, default=15.0, help="Số ảnh lưu tối đa mỗi giây")
    a = ap.parse_args()

    cap = cv2.VideoCapture(a.camera, cv2.CAP_DSHOW)
    if not cap.isOpened():
        sys.exit("Khong mo duoc webcam. Tat main.py (hoac chuong trinh khac dang dung webcam) roi chay lai.")
    # Cùng thiết lập với chương trình chính để ảnh train giống ảnh lúc chạy thật
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, RONG)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAO)
    cap.set(cv2.CAP_PROP_FPS, 60)

    goc = os.path.join(a.ra, a.phien)
    dem = {n: 0 for n in MO_TA}
    for n in dem:
        d = os.path.join(goc, n)
        if os.path.isdir(d):
            dem[n] = len([f for f in os.listdir(d) if f.endswith(".jpg")])

    nhom, dang_quay, lan_cuoi = "loi", False, 0.0
    print(f"[OK] Phien {a.phien}. Anh luu vao {os.path.abspath(goc)}")
    cv2.namedWindow("Quay dataset")
    try:
        while True:
            ok, khung = cap.read()
            if not ok:
                time.sleep(0.01)
                continue
            bay_gio = time.time()
            if dang_quay and bay_gio - lan_cuoi >= 1.0 / a.fps:
                d = os.path.join(goc, nhom)
                os.makedirs(d, exist_ok=True)
                t = datetime.now()
                ten = t.strftime("%H%M%S_") + f"{t.microsecond // 1000:03d}.jpg"
                ok2, buf = cv2.imencode(".jpg", khung, [cv2.IMWRITE_JPEG_QUALITY, 95])
                if ok2:
                    with open(os.path.join(d, ten), "wb") as f:
                        f.write(buf.tobytes())
                    dem[nhom] += 1
                    lan_cuoi = bay_gio

            ve = khung.copy()
            cv2.rectangle(ve, (0, 0), (RONG, 74), (0, 0, 0), -1)
            cv2.putText(ve, "Nhom: " + MO_TA[nhom], (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            if dang_quay:
                cv2.putText(ve, "DANG QUAY  (SPACE de dung)", (8, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                cv2.circle(ve, (RONG - 20, 20), 9, (0, 0, 255), -1)
            else:
                cv2.putText(ve, "DUNG  (SPACE de quay, 1-5 doi nhom, q thoat)", (8, 46),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
            cv2.putText(ve, "  ".join(f"{k}:{v}" for k, v in dem.items()), (8, 68),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            cv2.imshow("Quay dataset", ve)

            phim = cv2.waitKey(1) & 0xFF
            if phim in (ord("q"), 27):
                break
            if phim == ord(" "):
                dang_quay = not dang_quay
            elif phim in NHOM and not dang_quay:
                nhom = NHOM[phim]
    finally:
        cap.release()
        cv2.destroyAllWindows()
        print("[XONG] So anh theo nhom:", dem)


if __name__ == "__main__":
    main()
