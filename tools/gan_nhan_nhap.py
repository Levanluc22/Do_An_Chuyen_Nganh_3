"""Gán nhãn NHÁP cho ảnh chẩn đoán (RAW/chan_doan/<ngày>/*_goc.jpg) để train lại YOLO có lớp mã hỏng.

Cách làm:
  1. YOLO hiện tại (best.pt) cho vị trí hộp bao của mã trong từng khung hình.
  2. Giải mã từng mã (WeChat; không được thì khử nhòe ngang rồi pyzbar/WeChat).
  3. Gom các khung liên tiếp thành từng LƯỢT hộp. Lượt nào có ít nhất một khung giải mã được
     thì cả lượt mang lớp đó (QR_A/B/C). Lượt không khung nào giải mã được là ỨNG VIÊN mã hỏng,
     PHẢI được người duyệt bằng mắt (xem các tấm ảnh duyet_*.jpg) vì có thể là mã tốt bị nhòe.

Kết quả (trong --ra):
  luot.csv        : mỗi lượt một dòng (mã lượt, giờ, số khung, lớp YOLO, nhãn giải mã, kết luận nháp)
  khung.csv       : mỗi hộp bao một dòng
  duyet_XX.jpg    : ảnh ghép các lượt chưa giải mã được, kèm mã lượt, để người duyệt

Ví dụ:
  python tools/gan_nhan_nhap.py --anh RAW/chan_doan/20261225 --mo-hinh src/HeThong_AI/best.pt --ra RAW/nhan_nhap
"""
import argparse
import csv
import glob
import json
import os
import sys
from collections import Counter

import cv2
import numpy as np
from pyzbar.pyzbar import decode as pz

LOP_YOLO = "CAB"  # best.pt: 0 = QR_C, 1 = QR_A, 2 = QR_B


def nhan(s):
    s = s.strip().upper()
    for c in "ABC":
        if s.endswith(c):
            return c
    return ""


def khu_nhoe_ngang(g, L=17, k=0.03):
    g = g.astype(np.float32) / 255.0
    h, w = g.shape
    p = 32
    g = cv2.copyMakeBorder(g, p, p, p, p, cv2.BORDER_REPLICATE)
    H, W = g.shape
    v = np.zeros((H, W), np.float32)
    v[0, :L] = 1.0 / L
    v = np.roll(v, -(L // 2), axis=1)
    P = np.fft.rfft2(v)
    o = np.fft.irfft2(np.fft.rfft2(g) * np.conj(P) / (np.abs(P) ** 2 + k), s=(H, W))[p:p + h, p:p + w]
    return np.clip(o * 255, 0, 255).astype(np.uint8)


def tg(ten):
    return int(ten[0:2]) * 3600 + int(ten[2:4]) * 60 + int(ten[4:6]) + int(ten[7:10]) / 1000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--anh", required=True)
    ap.add_argument("--mo-hinh", required=True)
    ap.add_argument("--ra", required=True)
    a = ap.parse_args()
    os.makedirs(a.ra, exist_ok=True)

    wc = cv2.wechat_qrcode_WeChatQRCode()

    def wechat(x):
        for s in wc.detectAndDecode(x)[0]:
            if nhan(s):
                return nhan(s)
        return ""

    def pyzbar(x):
        x = cv2.resize(x, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        _, b = cv2.threshold(x, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        for m in pz(b):
            if nhan(m.data.decode("utf-8", "ignore")):
                return nhan(m.data.decode("utf-8", "ignore"))
        return ""

    # ---- 1 + 2: YOLO và giải mã (có lưu tạm để chạy lại không mất công) ----
    f_tam = os.path.join(a.ra, "tam_khung.json")
    tam = json.load(open(f_tam)) if os.path.exists(f_tam) else {}
    ds = sorted(glob.glob(os.path.join(a.anh, "*_goc.jpg")))
    can = [f for f in ds if os.path.basename(f) not in tam]
    if can:
        from ultralytics import YOLO
        mo_hinh = YOLO(a.mo_hinh)
        for i, f in enumerate(can):
            anh = cv2.imread(f)
            hh, ww = anh.shape[:2]
            hop = []
            for b in mo_hinh.predict(anh, conf=0.5, verbose=False)[0].boxes:
                x1, y1, x2, y2 = [int(v) for v in b.xyxy[0]]
                tron = x1 > 2 and x2 < ww - 3
                doc = ""
                if tron:
                    crop = anh[max(0, y1 - 20):min(hh, y2 + 20), max(0, x1 - 20):min(ww, x2 + 20)]
                    doc = wechat(crop)
                    if not doc:
                        d = khu_nhoe_ngang(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY))
                        doc = pyzbar(d) or wechat(d)
                hop.append([x1, y1, x2, y2, round(float(b.conf[0]), 3), int(b.cls[0]), int(tron), doc])
            tam[os.path.basename(f)] = hop
            if i % 100 == 0:
                print(f"  {i}/{len(can)}", flush=True)
                json.dump(tam, open(f_tam, "w"))
        json.dump(tam, open(f_tam, "w"))

    # ---- 3: gom thành lượt (theo hộp bao lớn nhất của mỗi khung; khung 2 mã thì tách theo x) ----
    khung = []
    for ten in sorted(tam):
        for h in tam[ten]:
            khung.append({"tep": ten, "x1": h[0], "y1": h[1], "x2": h[2], "y2": h[3], "conf": h[4],
                          "lop": LOP_YOLO[h[5]], "tron": h[6], "doc": h[7], "t": tg(ten),
                          "xc": (h[0] + h[2]) / 2})
    luot = []   # mỗi lượt: list khung; ghép khung vào lượt đang mở gần nhất về vị trí dự đoán
    mo = []
    for k in khung:
        mo = [L for L in mo if k["t"] - L[-1]["t"] < 0.6]
        ung = [L for L in mo if L[-1]["tep"] != k["tep"] and -60 <= L[-1]["xc"] - k["xc"] <= 1500 * (k["t"] - L[-1]["t"]) + 150]
        if ung:
            L = min(ung, key=lambda L: abs(L[-1]["xc"] - k["xc"]))
            L.append(k)
        else:
            L = [k]
            luot.append(L)
            mo.append(L)

    with open(os.path.join(a.ra, "luot.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["luot", "gio", "so_khung", "so_khung_tron", "lop_yolo", "giai_ma", "ket_luan_nhap"])
        for i, L in enumerate(luot):
            doc = Counter(k["doc"] for k in L if k["doc"])
            lop = Counter(k["lop"] for k in L)
            if len(doc) > 1:
                kl = "MAU_THUAN"
            elif doc:
                kl = "QR_" + next(iter(doc))
            elif not any(k["tron"] for k in L):
                kl = "BO (chi thay o mep anh)"
            else:
                kl = "CAN_DUYET"
            for k in L:
                k["luot"], k["kl"] = i, kl
            w.writerow([i, L[0]["tep"][:6], len(L), sum(k["tron"] for k in L),
                        "/".join(f"{c}{n}" for c, n in lop.most_common()),
                        "/".join(f"{c}{n}" for c, n in doc.most_common()), kl])
    with open(os.path.join(a.ra, "khung.csv"), "w", newline="", encoding="utf-8") as f:
        cot = ["luot", "kl", "tep", "x1", "y1", "x2", "y2", "conf", "lop", "tron", "doc"]
        w = csv.DictWriter(f, cot, extrasaction="ignore")
        w.writeheader()
        w.writerows(khung)

    dem = Counter(L[0]["kl"] for L in luot)
    print("so luot:", len(luot), dict(dem))

    # ---- ảnh ghép để duyệt: mỗi lượt CAN_DUYET lấy khung trọn rõ nhất (mã gần giữa ảnh nhất) ----
    o = []
    for L in luot:
        if L[0]["kl"] != "CAN_DUYET":
            continue
        k = min((k for k in L if k["tron"]), key=lambda k: abs(k["xc"] - 320))
        anh = cv2.imread(os.path.join(a.anh, k["tep"]))
        hh, ww = anh.shape[:2]
        c = anh[max(0, k["y1"] - 15):min(hh, k["y2"] + 15), max(0, k["x1"] - 15):min(ww, k["x2"] + 15)]
        c = cv2.resize(c, (240, 240))
        thanh = np.full((34, 240, 3), 255, np.uint8)
        cv2.putText(thanh, f"#{k['luot']}  {k['tep'][:2]}:{k['tep'][2:4]}:{k['tep'][4:6]}  {len(L)}k", (4, 24),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 200), 2)
        o.append(np.vstack([thanh, c]))
    moi_tam = 20
    for s in range(0, len(o), moi_tam):
        nhom = o[s:s + moi_tam]
        while len(nhom) % 5:
            nhom.append(np.full_like(o[0], 255))
        hang = [np.hstack(nhom[i:i + 5]) for i in range(0, len(nhom), 5)]
        cv2.imwrite(os.path.join(a.ra, f"duyet_{s // moi_tam + 1:02d}.jpg"), np.vstack(hang))
    print("so luot can duyet:", len(o))


if __name__ == "__main__":
    sys.exit(main())
