"""Đo WeChat QR trên TOÀN KHUNG ảnh gốc (không dùng YOLO) để so với khi cắt vùng.

Chạy:  python thuc_nghiem_wechat_toan_khung.py <thu_muc_anh> [file_csv_ra]
"""

import csv
import glob
import os
import re
import sys
import time

import cv2

THU_MUC_NAY = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(THU_MUC_NAY, "..", "..", "src", "HeThong_AI")))

import giai_ma_qr as gm  # noqa: E402

if gm.ten_bo_giai_ma() != "wechat":
    sys.exit("OpenCV không có wechat_qrcode: không đo được.")

thu_muc_anh = sys.argv[1]
file_ra = sys.argv[2] if len(sys.argv) > 2 else os.path.join(THU_MUC_NAY, "ketqua_wechat_toan_khung.csv")

cac_dong = []
dung = sai = 0
for duong_dan in sorted(glob.glob(os.path.join(thu_muc_anh, "*.jpg"))):
    ten_file = os.path.basename(duong_dan)
    nhan_that = re.search(r"QR_([ABC])", ten_file).group(0)
    anh = cv2.imread(duong_dan)
    bat_dau = time.perf_counter()
    nhan = gm.giai_ma_wechat(anh)
    ms = (time.perf_counter() - bat_dau) * 1000
    dung += nhan == nhan_that
    sai += nhan != "" and nhan != nhan_that
    cac_dong.append((ten_file, nhan_that, nhan, round(ms, 2)))

with open(file_ra, "w", newline="", encoding="utf-8-sig") as f:
    ghi = csv.writer(f)
    ghi.writerow(["anh", "nhan_that", "nhan_wechat", "ms"])
    ghi.writerows(cac_dong)
print(f"Số ảnh: {len(cac_dong)} | đúng: {dung} | sai: {sai} | đã ghi {file_ra}")
