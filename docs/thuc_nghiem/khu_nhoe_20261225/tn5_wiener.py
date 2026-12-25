# Buoc 4: chi tren cac khung WeChat khong doc duoc: khu nhoe ngang voi nhieu do dai L,
# tach rieng tung bo giai ma va thoi gian.
import csv, os, sys, time
import cv2, numpy as np
sys.argv_goc = sys.argv
import importlib.util
spec = importlib.util.spec_from_file_location("tn2", os.path.join(os.path.dirname(__file__), "tn2_ham.py"))
tn2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(tn2)

thu_muc, f_csv, f_ra = sys.argv[1:4]
d = [r for r in csv.DictReader(open(f_csv)) if not r["sach"]]
import json
hop = json.load(open(sys.argv[4]))
DS_L = [15, 17, 19, 21, 25]
DS_K = [0.03, 0.06, 0.1]
ra = []
tg = {"wiener": [], "wechat": [], "pz_xam": [], "pz_otsu": []}
for i, r in enumerate(d):
    anh = cv2.imread(os.path.join(thu_muc, r["tep"]))
    hh, ww = anh.shape[:2]
    b = [h for h in hop[r["tep"]] if h[0] == int(r["x1"])][0]
    x1, y1, x2, y2 = b[:4]
    crop = anh[max(0, y1 - 20):min(hh, y2 + 20), max(0, x1 - 20):min(ww, x2 + 20)]
    g = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    o = {"tep": r["tep"], "x1": r["x1"], "lop": r["lop"]}
    for k in DS_K:
        for L in DS_L:
            t0 = time.perf_counter(); w = tn2.wiener_ngang(g, L, k); t1 = time.perf_counter()
            a = tn2.pyzbar_xam(w); t2 = time.perf_counter()
            bb = tn2.pyzbar_otsu(w); t3 = time.perf_counter()
            c = tn2.wechat(w); t4 = time.perf_counter()
            tg["wiener"].append(t1 - t0); tg["pz_xam"].append(t2 - t1)
            tg["pz_otsu"].append(t3 - t2); tg["wechat"].append(t4 - t3)
            o[f"k{k}_L{L}_pzx"], o[f"k{k}_L{L}_pzo"], o[f"k{k}_L{L}_wc"] = a, bb, c
    ra.append(o)
    if i % 30 == 0:
        print(i, len(d), flush=True)
with open(f_ra, "w", newline="") as f:
    w = csv.DictWriter(f, list(ra[0])); w.writeheader(); w.writerows(ra)
for k, v in tg.items():
    print(k, "tb ms", round(1000 * sum(v) / len(v), 1))
cot = [c for c in ra[0] if c.startswith("k")]
print("so khung hong:", len(ra))
for c in cot:
    print(c, sum(1 for o in ra if o[c]))
