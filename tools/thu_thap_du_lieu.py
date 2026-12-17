"""Công cụ thu thập ảnh GỐC (không chồng chữ) cho bộ dữ liệu v2.

Chạy trên Windows, trong thư mục dự án:
    python tools/thu_thap_du_lieu.py --phien P1

Phím tắt (cửa sổ xem trước phải đang được chọn):
    1 = ok       (hộp tốt, QR rõ)
    2 = rach     (hộp rách)
    3 = mop      (hộp móp)
    4 = khongqr  (hộp tốt nhưng úp mặt QR xuống / không thấy QR)
    5 = nen      (băng tải trống, không có hộp)
    SPACE = chụp 1 ảnh      a = bật/tắt chụp tự động      q hoặc ESC = thoát

Ảnh lưu tại RAW/<phien>/<nhom>/<phien>_<nhom>_000001.jpg (640x480, KHÔNG có chữ chồng lên).
Chữ trên cửa sổ xem trước chỉ vẽ lên bản sao để hiển thị, không ghi vào file.
"""
import argparse
import csv
import os
import re
import time
from datetime import datetime

import cv2

NHOM = {
    ord("1"): ("ok", "1 ok: hop tot, QR ro"),
    ord("2"): ("rach", "2 rach: hop rach"),
    ord("3"): ("mop", "3 mop: hop mop"),
    ord("4"): ("khongqr", "4 khongqr: hop tot, khong thay QR"),
    ord("5"): ("nen", "5 nen: bang tai trong"),
}
RONG, CAO = 640, 480


def mo_camera(chi_so):
    """Thử mở camera: giống chương trình chính (ưu tiên chỉ số 1 rồi tới 0 trên Windows)."""
    ung_vien = [chi_so] if chi_so is not None else [1, 0]
    for i in ung_vien:
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW) if os.name == "nt" else cv2.VideoCapture(i)
        if cap.isOpened():
            return cap, i
        cap.release()
    return None, None


def so_thu_tu_lon_nhat(thu_muc, phien, nhom):
    """Đếm tiếp từ số lớn nhất đã có để không ghi đè ảnh cũ khi chạy lại."""
    mau = re.compile(rf"^{re.escape(phien)}_{re.escape(nhom)}_(\d+)\.jpg$")
    lon_nhat = 0
    if os.path.isdir(thu_muc):
        for ten in os.listdir(thu_muc):
            m = mau.match(ten)
            if m:
                lon_nhat = max(lon_nhat, int(m.group(1)))
    return lon_nhat


def luu_anh(khung, duong_dan):
    ok, buf = cv2.imencode(".jpg", khung, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if not ok:
        return False
    with open(duong_dan, "wb") as f:  # ghi bằng open() để không lỗi với đường dẫn Unicode
        f.write(buf.tobytes())
    return True


def ve_thong_tin(khung, nhom_ten, dem, tu_dong, khoang):
    hien_thi = khung.copy()
    dong = [f"Nhom: {nhom_ten}"]
    dong.append("Auto: ON (%.1fs)" % khoang if tu_dong else "Auto: OFF (SPACE de chup)")
    dong.append(" | ".join(f"{k}:{v}" for k, v in dem.items()))
    for i, chu in enumerate(dong):
        cv2.putText(hien_thi, chu, (10, 22 + 22 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    (0, 255, 255) if i == 0 else (0, 255, 0), 2)
    return hien_thi


def main():
    ap = argparse.ArgumentParser(description="Thu thập ảnh gốc cho bộ dữ liệu v2")
    ap.add_argument("--phien", required=True, help="Tên phiên chụp, ví dụ P1 (mỗi phiên = 1 điều kiện ánh sáng/bố trí)")
    ap.add_argument("--ra", default="RAW", help="Thư mục gốc lưu ảnh (mặc định RAW)")
    ap.add_argument("--camera", type=int, default=None, help="Chỉ số camera (mặc định tự thử 1 rồi 0)")
    ap.add_argument("--khoang", type=float, default=0.7, help="Chu kỳ chụp tự động, giây (mặc định 0.7)")
    ap.add_argument("--khoa-lay-net", action="store_true", help="Thử tắt autofocus để ảnh ổn định giữa các phiên")
    a = ap.parse_args()

    if not re.fullmatch(r"[A-Za-z0-9\-]+", a.phien):
        raise SystemExit("Tên phiên chỉ gồm chữ, số và dấu gạch ngang (ví dụ P1, P2, sang-1).")

    cap, chi_so = mo_camera(a.camera)
    if cap is None:
        raise SystemExit("Không mở được camera. Đóng chương trình khác đang dùng webcam rồi thử lại, hoặc dùng --camera 0/1.")
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, RONG)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAO)
    if a.khoa_lay_net:
        cap.set(cv2.CAP_PROP_AUTOFOCUS, 0)
    print(f"[OK] Camera {chi_so}. Phiên {a.phien}. Ảnh lưu vào {os.path.join(a.ra, a.phien)}")

    gia_tri = {v[0]: v for v in NHOM.values()}
    nhom = "ok"
    dem = {}
    for ten in gia_tri:
        dem[ten] = so_thu_tu_lon_nhat(os.path.join(a.ra, a.phien, ten), a.phien, ten)

    os.makedirs(os.path.join(a.ra, a.phien), exist_ok=True)
    manifest = os.path.join(a.ra, a.phien, "manifest.csv")
    moi = not os.path.exists(manifest)
    f_man = open(manifest, "a", newline="", encoding="utf-8")
    w_man = csv.writer(f_man)
    if moi:
        w_man.writerow(["file", "nhom", "thoi_gian"])

    tu_dong, lan_cuoi, canh_bao = False, 0.0, False
    cv2.namedWindow("Thu thap du lieu")
    try:
        while True:
            ok, khung = cap.read()
            if not ok:
                time.sleep(0.01)
                continue
            if not canh_bao and khung.shape[:2] != (CAO, RONG):
                print(f"[CẢNH BÁO] Camera trả về {khung.shape[1]}x{khung.shape[0]}, khác {RONG}x{CAO} của hệ thống chính.")
                canh_bao = True

            cv2.imshow("Thu thap du lieu", ve_thong_tin(khung, gia_tri[nhom][1], dem, tu_dong, a.khoang))
            phim = cv2.waitKey(1) & 0xFF

            chup = False
            if phim in (ord("q"), 27):
                break
            if phim in NHOM:
                nhom = NHOM[phim][0]
            elif phim == ord("a"):
                tu_dong = not tu_dong
            elif phim == ord(" "):
                chup = True
            if tu_dong and time.time() - lan_cuoi >= a.khoang:
                chup = True

            if chup:
                thu_muc = os.path.join(a.ra, a.phien, nhom)
                os.makedirs(thu_muc, exist_ok=True)
                dem[nhom] += 1
                ten_file = f"{a.phien}_{nhom}_{dem[nhom]:06d}.jpg"
                if luu_anh(khung, os.path.join(thu_muc, ten_file)):
                    w_man.writerow([ten_file, nhom, datetime.now().isoformat(timespec="seconds")])
                    f_man.flush()
                    lan_cuoi = time.time()
                else:
                    dem[nhom] -= 1
                    print("[LỖI] Không ghi được ảnh")
    finally:
        f_man.close()
        cap.release()
        cv2.destroyAllWindows()
        print("[XONG] Tổng số ảnh theo nhóm:", dem)


if __name__ == "__main__":
    main()
