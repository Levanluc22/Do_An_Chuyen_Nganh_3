"""Đo bộ giải mã WeChat QR trên 7 điều kiện ảnh, so với pyzbar (cách cũ).

Dùng đúng các hàm trong src/HeThong_AI/giai_ma_qr.py (code đang triển khai)
và cùng các phép biến đổi ảnh như thuc_nghiem_offline.py.

Chạy:  python thuc_nghiem_wechat.py <thu_muc_anh> [file_csv_ra]
       (thư mục ảnh chứa các file "QR_A (1).jpg", ...)
"""

import csv
import glob
import os
import re
import sys
import time

import cv2

THU_MUC_NAY = os.path.dirname(os.path.abspath(__file__))
THU_MUC_AI = os.path.normpath(os.path.join(THU_MUC_NAY, "..", "..", "src", "HeThong_AI"))
sys.path.insert(0, THU_MUC_AI)
sys.path.insert(0, THU_MUC_NAY)

import config as ch  # noqa: E402
import giai_ma_qr as gm  # noqa: E402
from thuc_nghiem_bien_doi import KICH_BAN  # noqa: E402
from ultralytics import YOLO  # noqa: E402

if gm.ten_bo_giai_ma() != "wechat":
    sys.exit("OpenCV không có wechat_qrcode: không đo được.")

thu_muc_anh = sys.argv[1]
file_ra = sys.argv[2] if len(sys.argv) > 2 else os.path.join(THU_MUC_NAY, "ketqua_wechat.csv")

mo_hinh = YOLO(os.path.join(THU_MUC_AI, ch.DUONG_DAN_MO_HINH))


def ms(ham, *tham_so):
    bat_dau = time.perf_counter()
    ket_qua = ham(*tham_so)
    return ket_qua, (time.perf_counter() - bat_dau) * 1000


def do_mot_anh(anh):
    """Trả (co_box, nhan_wechat, nhan_pyzbar, ms_yolo, ms_wechat, ms_pyzbar).

    Lấy cắt vùng giống doccam_xuli.py; mỗi bộ giải mã chạy trên mọi box đạt ngưỡng,
    nhãn cuối cùng là nhãn của box đọc được sau cùng (như vòng lặp khi chạy thật).
    """
    ket_qua, t_yolo = ms(lambda: mo_hinh(anh, conf=ch.NGUONG_PHAT_HIEN, verbose=False)[0])
    cao, rong = anh.shape[:2]
    co_box = False
    nhan_w = nhan_p = ""
    t_w = t_p = 0.0
    for box in ket_qua.boxes:
        if float(box.conf[0]) < ch.NGUONG_GUI_DI:
            continue
        co_box = True
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        pad = 20
        crop = anh[max(0, y1 - pad):min(cao, y2 + pad), max(0, x1 - pad):min(rong, x2 + pad)]
        if crop.shape[0] < 10 or crop.shape[1] < 10:
            continue
        n, t = ms(gm.giai_ma_wechat, crop)
        t_w += t
        nhan_w = n or nhan_w
        n, t = ms(gm.giai_ma_pyzbar, crop)
        t_p += t
        nhan_p = n or nhan_p
    return co_box, nhan_w, nhan_p, t_yolo, t_w, t_p


cac_file = sorted(glob.glob(os.path.join(thu_muc_anh, "*.jpg")))
print("Số ảnh:", len(cac_file))

# Làm nóng mô hình và bộ giải mã để lần đo đầu không bị chậm bất thường
anh_dau = cv2.imread(cac_file[0])
for _ in range(3):
    do_mot_anh(anh_dau)

cac_dong = []
for ten, bien_doi in KICH_BAN.items():
    for duong_dan in cac_file:
        ten_file = os.path.basename(duong_dan)
        nhan_that = re.search(r"QR_([ABC])", ten_file).group(0)
        co, nw, np_, ty, tw, tp = do_mot_anh(bien_doi(cv2.imread(duong_dan)))
        cac_dong.append(
            (ten, ten_file, nhan_that, int(co), nw, np_, round(ty, 1), round(tw, 2), round(tp, 2))
        )
    print(ten, "xong", flush=True)

with open(file_ra, "w", newline="", encoding="utf-8-sig") as f:
    ghi = csv.writer(f)
    ghi.writerow(
        ["kich_ban", "anh", "nhan_that", "co_box", "nhan_wechat", "nhan_pyzbar",
         "ms_yolo", "ms_wechat", "ms_pyzbar"]
    )
    ghi.writerows(cac_dong)
print("Đã ghi", file_ra)
