# Chay dung ham giai_ma() cua he thong tren moi ma nam tron khung, do ty le va thoi gian.
import csv, json, os, sys, time
import cv2
sys.path.insert(0, sys.argv[1])
os.chdir(sys.argv[1])
import config as ch
from giai_ma_qr import giai_ma

thu_muc, f_csv, f_hop = sys.argv[2:5]
hop = json.load(open(f_hop))
d = list(csv.DictReader(open(f_csv)))
kq = {}
for bat in (False, True):
    ch.KHU_NHOE_CHUYEN_DONG = bat
    doc, sai, tg = 0, 0, []
    for r in d:
        anh = cv2.imread(os.path.join(thu_muc, r["tep"]))
        hh, ww = anh.shape[:2]
        x1, y1, x2, y2 = [h for h in hop[r["tep"]] if h[0] == int(r["x1"])][0][:4]
        crop = anh[max(0, y1 - 20):min(hh, y2 + 20), max(0, x1 - 20):min(ww, x2 + 20)]
        t0 = time.perf_counter()
        n = giai_ma(crop, True)
        tg.append((time.perf_counter() - t0) * 1000)
        if n:
            doc += 1
            if n[-1] != r["lop"]:
                sai += 1
    tg.sort()
    print("khu nhoe" if bat else "goc     ", f"doc {doc}/{len(d)}  khac lop YOLO {sai}  ms tb {sum(tg)/len(tg):.1f} "
          f"trung vi {tg[len(tg)//2]:.1f} p95 {tg[int(len(tg)*0.95)]:.1f}")
