"""Thực nghiệm giải mã với bộ phát hiện 4 lớp (best_v3.pt) và bộ giải mã WeChat.

Hai tập ảnh: tập kiểm thử của DATASET_V3 (474 ảnh: QR_A/QR_B/QR_C, LOI, nền) và 350 ảnh rõ ban đầu.
Với mỗi ảnh và mỗi điều kiện trong 7 điều kiện ảnh:
  - chạy YOLO với ngưỡng của hệ thống (config.NGUONG_PHAT_HIEN);
  - mọi khung lớp mã có độ tin cậy >= config.NGUONG_GUI_DI được cắt (lề 20 px) và giải mã bằng WeChat,
    đúng như doccam_xuli.py (ảnh cắt lấy từ khung hình sạch, chưa vẽ chú thích);
  - khung LOI được chấp nhận theo đúng quy tắc của hệ thống (trọn khung ngang, không chứa tâm mã, conf >= NGUONG_LOI);
  - đối chứng: WeChat trên toàn khung hình, không dùng YOLO.
Chạy:  python thuc_nghiem_v3.py [file_csv_ra]
"""
import csv
import os
import sys
import time

import cv2

THU_MUC_NAY = os.path.dirname(os.path.abspath(__file__))
GOC = os.path.normpath(os.path.join(THU_MUC_NAY, "..", ".."))
THU_MUC_AI = os.path.join(GOC, "src", "HeThong_AI")
sys.path.insert(0, THU_MUC_AI)
sys.path.insert(0, THU_MUC_NAY)

import config as ch  # noqa: E402
import giai_ma_qr as gm  # noqa: E402
from thuc_nghiem_bien_doi import KICH_BAN  # noqa: E402
from ultralytics import YOLO  # noqa: E402

assert gm.ten_bo_giai_ma() == "wechat"
file_ra = sys.argv[1] if len(sys.argv) > 1 else os.path.join(THU_MUC_NAY, "ketqua_v3.csv")
mo_hinh = YOLO(os.path.join(THU_MUC_AI, ch.DUONG_DAN_MO_HINH))
TEN = {0: "QR_C", 1: "QR_A", 2: "QR_B", 3: "LOI"}

# Hai tập ảnh, đều lấy từ manifest của DATASET_V3:
#   "kiem_thu": 474 ảnh của tập kiểm thử (các lượt hộp không dùng để huấn luyện);
#   "anh_ro":   350 ảnh ban đầu (nguồn "cu"), chụp rõ, nằm rải ở cả ba tập.
cac_anh = []          # (bộ, tập, tệp, nguồn, lớp thật, mã chạm mép trái/phải, ảnh gốc)
with open(os.path.join(GOC, "DATASET_V3", "manifest.csv"), encoding="utf-8-sig") as f:
    for d in csv.DictReader(f):
        nhan = d["nhan"].strip()
        that = TEN[int(nhan.split()[0])] if nhan else "NEN"
        mep = ""
        if that != "NEN":
            _, x, _, w, _ = map(float, nhan.split()[:5])
            mep = int((x - w / 2) * 640 <= 4 or (x + w / 2) * 640 >= 635)
        nguon = d["nguon"].split("/")[0]
        muc = (d["tap"], d["tep"], nguon, that, mep, d["anh_goc"])
        if d["tap"] == "test":
            cac_anh.append(("kiem_thu",) + muc)
        if nguon == "cu":
            cac_anh.append(("anh_ro",) + muc)
print("Số ảnh:", {b: sum(a[0] == b for a in cac_anh) for b in ("kiem_thu", "anh_ro")}, flush=True)


def ms(ham, *ts):
    t = time.perf_counter()
    r = ham(*ts)
    return r, (time.perf_counter() - t) * 1000


def do_mot_anh(anh):
    kq, t_yolo = ms(lambda: mo_hinh(anh, conf=ch.NGUONG_PHAT_HIEN, verbose=False)[0])
    cao, rong = anh.shape[:2]
    hop = [(TEN[int(b.cls[0])], float(b.conf[0]), *map(int, b.xyxy[0])) for b in kq.boxes]
    tam_ma = [((x1 + x2) / 2, (y1 + y2) / 2) for lop, _, x1, y1, x2, y2 in hop if lop != "LOI"]
    nhan, so_ma, loi, t_w = [], 0, 0, 0.0
    for lop, conf, x1, y1, x2, y2 in hop:
        if lop == "LOI":
            co_ma = any(x1 <= mx <= x2 and y1 <= my <= y2 for mx, my in tam_ma)
            loi += int(x1 > 3 and x2 < rong - 4 and not co_ma and conf >= ch.NGUONG_LOI)
            continue
        if conf < ch.NGUONG_GUI_DI:
            continue
        crop = anh[max(0, y1 - 20):min(cao, y2 + 20), max(0, x1 - 20):min(rong, x2 + 20)]
        if crop.shape[0] < 10 or crop.shape[1] < 10:
            continue
        so_ma += 1
        n, t = ms(gm.giai_ma_wechat, crop)
        t_w += t
        if n:
            nhan.append(n)
    dau = max(hop, key=lambda h: h[1]) if hop else ("", 0.0)
    n_tk, t_tk = ms(gm.giai_ma_wechat, anh)
    return so_ma, "|".join(sorted(set(nhan))), loi, dau[0], round(dau[1], 3), n_tk, t_yolo, t_w, t_tk


def doc_anh(muc):
    return cv2.imread(os.path.join(GOC, "DATASET_V3", "images", muc[1], muc[2] + ".jpg"))


anh0 = doc_anh(cac_anh[0])
for _ in range(3):
    do_mot_anh(anh0)

dong = []
for ten, bien_doi in KICH_BAN.items():
    for muc in cac_anh:
        r = do_mot_anh(bien_doi(doc_anh(muc)))
        dong.append((ten,) + muc[:1] + muc[2:6] + r[:6] + tuple(round(x, 2) for x in r[6:]) + (muc[6],))
    print(ten, "xong", flush=True)

with open(file_ra, "w", newline="", encoding="utf-8-sig") as f:
    g = csv.writer(f)
    g.writerow(["kich_ban", "bo", "anh", "nguon", "that", "ma_cham_mep", "so_khung_ma", "nhan_vung_cat", "loi_chap_nhan",
                "lop_dau", "conf_dau", "nhan_toan_khung", "ms_yolo", "ms_wechat", "ms_toan_khung", "anh_goc"])
    g.writerows(dong)
print("Đã ghi", file_ra)
