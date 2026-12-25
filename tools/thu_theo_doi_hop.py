"""Chay thu bo theo doi hop (src/HeThong_AI/theo_doi_hop.py) bang du lieu GIA LAP, khong can bang tai.
Day la mo phong, khong phai so do tren he thong that.  Chay:  python tools/thu_theo_doi_hop.py"""
import os, sys, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "HeThong_AI"))
from theo_doi_hop import TheoDoiHop

def chay(hop, v=900, fps=15, p_doc=0.8, p_thay=1.0, seed=0, dung=None, rong=290):
    """hop: list (t_vao, nhan hoac '' = ma hong). Tra ve list (t_gui, nhan, x)."""
    VAO[:] = [h[0] for h in hop]
    rnd = random.Random(seed); kq = []; t_hien = [0.0]
    td = TheoDoiHop(x_vach=240, gui=lambda n, x, tre: kq.append((round(t_hien[0], 2), n, x, t_hien[0] - tre / 1000 - (t_vao_cua(len(kq))))))
    t = 0.0; di = 0.0   # di = quang duong bang tai da chay (px)
    while t < max(h[0] for h in hop) + 6:
        dt = 1 / fps * rnd.uniform(0.7, 1.6); t += dt
        if not (dung and dung[0] <= t <= dung[1]): di += v * dt
        ph = []
        for t_vao, nhan in hop:
            x = 640 + rong / 2 - (di - v * t_vao)       # tam ma
            if 130 <= x <= 510 and rnd.random() < p_thay:   # ma nam tron trong khung
                ph.append((x + rnd.uniform(-6, 6), nhan if nhan and rnd.random() < p_doc else ""))
        t_hien[0] = t; td.cap_nhat(ph, t)
    return kq

VAO = []
def t_vao_cua(i):
    return VAO[i] if i < len(VAO) else 0

def kiem(ten, kq, mong):
    nhan = [k[1] for k in kq]
    print(("DAT " if nhan == mong else "LOI ") + ten, nhan, "x gui:", [k[2] for k in kq])
    return nhan == mong

ok = True
ok &= kiem("1 hop doc duoc", chay([(0, "QR_A")]), ["QR_A"])
ok &= kiem("ma hong roi ma tot, sat nhau (0.7s)", chay([(0, ""), (0.4, "QR_B")]), ["QR_X", "QR_B"])
ok &= kiem("3 hop sat nhau", chay([(0, "QR_A"), (0.4, "QR_C"), (0.8, "QR_B")]), ["QR_A", "QR_C", "QR_B"])
ok &= kiem("bang tai dung 3s khi hop giua khung", chay([(0, "QR_A"), (0.9, "QR_B")], dung=(0.8, 3.8)), ["QR_A", "QR_B"])
ok &= kiem("YOLO chap chon 60%", chay([(0, "QR_A"), (1.0, ""), (2.0, "QR_C")], p_thay=0.6, seed=3), ["QR_A", "QR_X", "QR_C"])
# lap nhieu hat giong: dem so lan thu tu/so luong nhan sai
sai = 0; n = 1000; lech = []
import collections; c = collections.Counter()
for s_ in range(n):
    kq = chay([(0, "QR_A"), (0.4, ""), (0.8, "QR_B"), (1.6, "QR_C")], p_doc=0.7, p_thay=0.85, seed=s_, fps=15)
    nh = [k[1] for k in kq]
    if nh != ["QR_A", "QR_X", "QR_B", "QR_C"]: sai += 1; c[tuple(nh)] += 1
    else: lech += [k[3] for k in kq]
print(f"Lap {n} lan x 4 hop (doc 70%, thay 85%, 15 fps, 900 px/s): {sai} lan sai thu tu/nhan", dict(c))
lech.sort(); m = len(lech)
print(f"Moc quy ve vach (s sau khi hop vao): min {lech[0]:.3f}  p1 {lech[m//100]:.3f}  tv {lech[m//2]:.3f}  p99 {lech[-m//100]:.3f}  max {lech[-1]:.3f}")
