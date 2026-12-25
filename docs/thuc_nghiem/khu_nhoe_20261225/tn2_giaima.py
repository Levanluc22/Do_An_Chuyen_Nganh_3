# Buoc 2: so cac phuong an giai ma tren ma nam tron trong khung (conf >= 0.85).
import json, os, sys, time, csv
import cv2, numpy as np
from pyzbar.pyzbar import decode as pz

thu_muc, f_hop, f_ra = sys.argv[1:4]
hop = json.load(open(f_hop))
wc = cv2.wechat_qrcode_WeChatQRCode()


def nhan(s):
    s = s.strip().upper()
    for c in "ABC":
        if s.endswith(c):
            return c
    return ""


def wechat(a):
    for s in wc.detectAndDecode(a)[0]:
        n = nhan(s)
        if n:
            return n
    return ""


def pyzbar_otsu(a):
    a = cv2.resize(a, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY) if a.ndim == 3 else a
    _, b = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    for m in pz(b):
        n = nhan(m.data.decode("utf-8", "ignore"))
        if n:
            return n
    return ""


def pyzbar_xam(a):
    g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY) if a.ndim == 3 else a
    for m in pz(g):
        n = nhan(m.data.decode("utf-8", "ignore"))
        if n:
            return n
    return ""


def wiener_ngang(g, L, k=0.01):
    """Khu nhoe chuyen dong theo phuong ngang, do dai vet nhoe L diem anh."""
    g = g.astype(np.float32) / 255.0
    h, w = g.shape
    # dem bien de giam rung
    p = 32
    gp = cv2.copyMakeBorder(g, p, p, p, p, cv2.BORDER_REPLICATE)
    H, W = gp.shape
    psf = np.zeros((H, W), np.float32)
    psf[0, :L] = 1.0 / L
    psf = np.roll(psf, -(L // 2), axis=1)
    F = np.fft.rfft2(gp)
    P = np.fft.rfft2(psf)
    R = np.conj(P) / (np.abs(P) ** 2 + k)
    out = np.fft.irfft2(F * R, s=(H, W))[p:p + h, p:p + w]
    return np.clip(out * 255, 0, 255).astype(np.uint8)


DS_L = [5, 9, 13, 17, 23]
cot = ["tep", "x1", "x2", "conf", "lop", "trien_khai", "sach", "pz_otsu", "pz_xam"] + \
      [f"w{L}" for L in DS_L] + ["ms_sach", "ms_wiener"]
dong = []
ten = sorted(hop)
for i, t in enumerate(ten):
    anh = cv2.imread(os.path.join(thu_muc, t))
    hh, ww = anh.shape[:2]
    for (x1, y1, x2, y2, conf, lop) in hop[t]:
        if conf < 0.85 or x1 <= 2 or x2 >= ww - 3:
            continue
        pad = 20
        ya, yb, xa, xb = max(0, y1 - pad), min(hh, y2 + pad), max(0, x1 - pad), min(ww, x2 + pad)
        # nhu dang trien khai: chu conf va khung da ve len anh truoc khi cat
        ve = anh.copy()
        cv2.putText(ve, f"{conf:.2f}", (x1, y2 + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 0, 0), 2)
        cv2.rectangle(ve, (x1, y1), (x2, y2), (255, 0, 0), 2)
        r = {"tep": t, "x1": x1, "x2": x2, "conf": round(conf, 3), "lop": "CAB"[lop]}
        r["trien_khai"] = wechat(ve[ya:yb, xa:xb])
        crop = anh[ya:yb, xa:xb]
        t0 = time.perf_counter()
        r["sach"] = wechat(crop)
        r["ms_sach"] = round((time.perf_counter() - t0) * 1000, 1)
        r["pz_otsu"] = pyzbar_otsu(crop)
        r["pz_xam"] = pyzbar_xam(crop)
        g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        t0 = time.perf_counter()
        for L in DS_L:
            d = wiener_ngang(g, L)
            r[f"w{L}"] = wechat(d) or pyzbar_xam(d)
        r["ms_wiener"] = round((time.perf_counter() - t0) * 1000 / len(DS_L), 1)
        dong.append(r)
    if i % 200 == 0:
        print(i, len(dong), flush=True)

with open(f_ra, "w", newline="") as f:
    w = csv.DictWriter(f, cot)
    w.writeheader()
    w.writerows(dong)
print("xong", len(dong))
