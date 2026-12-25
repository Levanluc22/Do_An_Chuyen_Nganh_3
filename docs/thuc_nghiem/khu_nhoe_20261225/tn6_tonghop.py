import csv, sys
from collections import Counter, defaultdict
s = sys.argv[1]
d = list(csv.DictReader(open(s + "/giaima.csv")))
w = {}
for f in ("wiener.csv", "wiener2.csv"):
    for r in csv.DictReader(open(s + "/" + f)):
        w.setdefault((r["tep"], r["x1"]), {}).update(r)
for r in d:
    r.update({k: v for k, v in w.get((r["tep"], r["x1"]), {}).items() if k.startswith("k")})
cotk = sorted({k for r in d for k in r if k.startswith("k0")})
PA_TAT = ["sach", "pz_otsu", "pz_xam", "w5", "w9", "w13", "w17", "w23"] + cotk


def tg(t):
    return int(t[0:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:6]) + int(t[7:10]) / 1000


luot, cu = [], None
for r in d:
    t, x = tg(r["tep"]), int(r["x1"])
    if cu is None or t - cu[0] > 0.45 or x - cu[1] > 60:
        luot.append([])
    luot[-1].append(r)
    cu = (t, x)
that = []
for L in luot:
    c = Counter(r.get(p, "") for r in L for p in PA_TAT if r.get(p, ""))
    if len(c) > 1:
        print("MAU THUAN", L[0]["tep"], c)
    that.append(c.most_common(1)[0][0] if c else "?")
print("luot:", Counter(that))
hong = [r for r in d if not r["sach"]]
print("khung WeChat khong doc:", len(hong), " trong luot co nhan:",
      sum(1 for L, th in zip(luot, that) if th != "?" for r in L if not r["sach"]))

CH = {
    "0 WeChat": ["sach"],
    "1 +pyzbar": ["sach", "pz_otsu"],
    "2 +W17 pyzbar": ["sach", "pz_otsu", "k0.03_L17_pzo"],
    "3 +W17 pyzbar+WeChat": ["sach", "pz_otsu", "k0.03_L17_pzo", "k0.03_L17_wc"],
    "4 +W15": ["sach", "pz_otsu", "k0.03_L17_pzo", "k0.03_L17_wc", "k0.03_L15_pzo", "k0.03_L15_wc"],
    "5 +W13,W19": ["sach", "pz_otsu", "k0.03_L17_pzo", "k0.03_L17_wc", "k0.03_L15_pzo", "k0.03_L15_wc",
                   "k0.03_L13_pzo", "k0.03_L13_wc", "k0.03_L19_pzo", "k0.03_L19_wc"],
    "9 tat ca": PA_TAT,
}
for ten, ps in CH.items():
    kh = sum(1 for r in d if any(r.get(p, "") for p in ps))
    o = {}
    for mt in (1, 2):
        kq = defaultdict(lambda: [0, 0])
        for L, th in zip(luot, that):
            if th == "?":
                continue
            n = sum(1 for r in L if any(r.get(p, "") for p in ps))
            kq[th][1] += 1
            kq["tong"][1] += 1
            if n >= mt:
                kq[th][0] += 1
                kq["tong"][0] += 1
        o[mt] = {k: f"{a}/{b}" for k, (a, b) in sorted(kq.items())}
    print(f"{ten:22s} khung {kh}/{len(d)} | >=1 phieu {o[1]} | >=2 phieu {o[2]}")
