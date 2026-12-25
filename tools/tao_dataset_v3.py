"""Lọc ảnh, gán nhãn và chia tập cho bộ dữ liệu v3 (4 lớp: QR_C, QR_A, QR_B, LOI).

Nguồn ảnh:
  1. RAW/dataset_v3/<phiên>/<nhóm>/  : ảnh quay bằng tools/quay_dataset.py, mỗi nhóm một thư mục
     (loi, QR_A, QR_B, QR_C, nen). LỚP lấy theo thư mục nên chắc chắn đúng.
  2. RAW/nhan_nhap/khung.csv         : ảnh chẩn đoán lúc chạy thật (có nhòe chuyển động), chỉ lấy
     các lượt mà nội dung mã ĐÃ GIẢI ĐƯỢC (lớp lấy từ nội dung mã).
  3. Bộ cũ Dataset_qr (350 ảnh đã gán nhãn tay từ DACN).

Quy ước khung nhãn:
  - QR_A/B/C : khung bao VÙNG MÃ QR. Với nguồn 1 và 2 vị trí khung do model hiện tại (best.pt) đề xuất
               (nhãn giả về vị trí), lớp thì lấy từ thư mục / nội dung mã.
  - LOI      : khung bao CẢ HỘP, tìm bằng cách so với ảnh băng tải trống. Chỉ gán khi hộp nằm TRỌN
               trong khung hình theo chiều ngang. Hộp lỗi còn bị mép ảnh cắt thì để ảnh làm nền
               (không nhãn), vì lúc đó chưa thể biết hộp có mã hay không.

Chia tập theo LƯỢT hộp (các khung liên tiếp của cùng một hộp luôn ở cùng một tập) để không rò rỉ.

Ví dụ:
  python tools/tao_dataset_v3.py --ra DATASET_V3 --ghi-de
"""
import argparse
import csv
import glob
import os
import random
import shutil
import sys
from collections import Counter, defaultdict

import cv2
import numpy as np

TEN_LOP = {0: "QR_C", 1: "QR_A", 2: "QR_B", 3: "LOI"}
LOP_CUA = {"QR_C": 0, "QR_A": 1, "QR_B": 2, "loi": 3}
RONG, CAO = 640, 480


def tg(ten):
    return int(ten[0:2]) * 3600 + int(ten[2:4]) * 60 + int(ten[4:6]) + int(ten[7:10]) / 1000


def lam_mo(anh):
    return cv2.GaussianBlur(cv2.cvtColor(anh, cv2.COLOR_BGR2GRAY), (9, 9), 0).astype(np.int16)


def tim_hop(anh, nen, nguong=22, dt_min=9000, do_dac_min=0.55):
    """Các vùng sáng hơn băng tải trống rõ rệt = mặt hộp. Trả về list (x1, y1, x2, y2, diện tích).

    Webcam tự chỉnh sáng khi hộp trắng vào khung, nên trước khi so phải đưa độ sáng chung của
    ảnh về bằng ảnh nền (theo trung vị: băng tải luôn chiếm phần lớn khung hình).
    Bỏ dải trên cùng (mép băng tải, nền đen rung nhẹ) và các vùng dẹt/rỗng không giống hộp.
    """
    g = lam_mo(anh).astype(np.float32)
    g *= float(np.median(nen[14:])) / max(1.0, float(np.median(g[14:])))
    mat_na = ((g - nen) > nguong).astype(np.uint8) * 255
    mat_na[:14] = 0
    mat_na = cv2.morphologyEx(mat_na, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    mat_na = cv2.morphologyEx(mat_na, cv2.MORPH_CLOSE, np.ones((31, 31), np.uint8))
    # Lấp kín bên trong từng vùng (mã QR in trên mặt hộp là các ô đen nằm giữa nền trắng)
    vien, _ = cv2.findContours(mat_na, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    mat_na[:] = 0
    cv2.drawContours(mat_na, [cv2.convexHull(v) for v in vien if cv2.contourArea(v) >= 2000], -1, 255, -1)
    n, _, st, _ = cv2.connectedComponentsWithStats(mat_na)
    kq = []
    for i in range(1, n):
        x, y, w, h, dt = st[i]
        if dt >= dt_min and dt / float(w * h) >= do_dac_min and min(w, h) >= 60:
            kq.append((int(x), int(y), int(x + w), int(y + h), int(dt)))
    return kq


def la_bang_tai_trong(anh, nen):
    """Ảnh gần như trùng ảnh băng tải trống (dưới 1,5% điểm ảnh khác rõ). Chỉ ảnh như vậy mới được
    dùng làm ảnh nền; ảnh có hộp mà không tách được thì bỏ, không dạy model rằng 'ở đây không có gì'."""
    g = lam_mo(anh).astype(np.float32)
    g *= float(np.median(nen[14:])) / max(1.0, float(np.median(g[14:])))
    return float((np.abs(g - nen)[14:] > 18).mean()) < 0.015


def yolo_dong(lop, x1, y1, x2, y2):
    return f"{lop} {(x1 + x2) / 2 / RONG:.6f} {(y1 + y2) / 2 / CAO:.6f} {(x2 - x1) / RONG:.6f} {(y2 - y1) / CAO:.6f}"


def chia_luot(ds_luot, rng):
    """ds_luot: list các lượt (mỗi lượt là list mục). Trả về dict tập -> list mục, tỉ lệ ~70/15/15 theo lượt."""
    ds = ds_luot[:]
    rng.shuffle(ds)
    n = len(ds)
    n_test = max(1, round(n * 0.15)) if n >= 6 else 0
    n_val = max(1, round(n * 0.15)) if n >= 6 else 0
    ra = {"test": ds[:n_test], "val": ds[n_test:n_test + n_val], "train": ds[n_test + n_val:]}
    return {k: [m for L in v for m in L] for k, v in ra.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quay", default=os.path.join("RAW", "dataset_v3"))
    ap.add_argument("--chan-doan", default=os.path.join("RAW", "chan_doan", "20261225"))
    ap.add_argument("--nhan-nhap", default=os.path.join("RAW", "nhan_nhap", "khung.csv"))
    ap.add_argument("--cu", default=r"E:\Do_An_Chuyen_Nganh_2\Dataset_qr")
    ap.add_argument("--mo-hinh", default=os.path.join("src", "HeThong_AI", "best.pt"))
    ap.add_argument("--ra", required=True)
    ap.add_argument("--ghi-de", action="store_true")
    a = ap.parse_args()
    rng = random.Random(2026)

    if os.path.exists(a.ra):
        if not a.ghi_de:
            sys.exit(f"{a.ra} da ton tai (them --ghi-de de tao lai)")
        shutil.rmtree(a.ra)

    from ultralytics import YOLO
    mo_hinh = YOLO(a.mo_hinh)
    wc = cv2.wechat_qrcode_WeChatQRCode()
    thong_ke = Counter()
    muc_theo_nguon = defaultdict(list)   # khóa nguồn -> list lượt; mục = (đường dẫn ảnh, [dòng nhãn], nguồn)

    # ---------- 1. Ảnh quay theo nhóm ----------
    for phien in sorted(os.listdir(a.quay)):
        goc = os.path.join(a.quay, phien)
        f_nen = sorted(glob.glob(os.path.join(goc, "nen", "*.jpg")))
        if not f_nen:
            sys.exit(f"Phien {phien} khong co anh nen (bang tai trong)")
        nen = np.median(np.stack([lam_mo(cv2.imread(f)) for f in f_nen[::max(1, len(f_nen) // 60)]]), axis=0).astype(np.int16)

        for nhom in ("loi", "QR_A", "QR_B", "QR_C", "nen"):
            luot, cu_t = [], None
            for f in sorted(glob.glob(os.path.join(goc, nhom, "*.jpg"))):
                ten = os.path.basename(f)
                anh = cv2.imread(f)
                hop = tim_hop(anh, nen)
                nhan, giu = [], True
                # model cũ nhìn thấy gì (dùng để đề xuất khung mã, và để không lấy nhầm ảnh có mã làm ảnh nền)
                ph = [] if nhom == "nen" else list(mo_hinh.predict(anh, conf=0.5, verbose=False)[0].boxes)
                if nhom == "nen":
                    if hop:
                        thong_ke["nen: bo vi co vat"] += 1
                        continue
                elif not hop and ph and nhom == "loi":
                    thong_ke["loi: khong tach duoc hop nhung co ma -> bo"] += 1
                    continue
                elif not hop and not ph:
                    if not la_bang_tai_trong(anh, nen):
                        thong_ke[f"{nhom}: co vat nhung khong tach duoc -> bo"] += 1
                        continue
                    thong_ke[f"{nhom}: bang tai trong"] += 1
                    # giữ thưa làm ảnh nền
                    if rng.random() < 0.15:
                        muc_theo_nguon[f"quay_{nhom}_trong"].append([(f, [], f"quay/{nhom}/trong")])
                    continue
                elif nhom == "loi":
                    tron = [h for h in hop if h[0] > 3 and h[2] < RONG - 4]
                    if len(hop) == 1 and tron:
                        x1, y1, x2, y2, _ = tron[0]
                        nhan = [yolo_dong(3, x1, y1, x2, y2)]
                        thong_ke["loi: co nhan"] += 1
                    elif len(hop) == 1:
                        thong_ke["loi: hop bi mep cat -> nen"] += 1
                    else:
                        thong_ke["loi: nhieu vung -> bo"] += 1
                        giu = False
                else:
                    if len(ph) == 1 and len(hop) <= 1:
                        x1, y1, x2, y2 = [float(v) for v in ph[0].xyxy[0]]
                        nhan = [yolo_dong(LOP_CUA[nhom], x1, y1, x2, y2)]
                        thong_ke[f"{nhom}: co nhan"] += 1
                        if "CAB"[int(ph[0].cls[0])] != nhom[-1]:
                            thong_ke[f"{nhom}: model cu doan sai lop (da sua theo thu muc)"] += 1
                    else:
                        thong_ke[f"{nhom}: co hop nhung model cu thay {len(ph)} ma -> bo"] += 1
                        giu = False
                if not giu:
                    continue
                t = tg(ten)
                if nhom == "nen":
                    if rng.random() < 0.3:
                        muc_theo_nguon["quay_nen"].append([(f, [], "quay/nen")])
                    continue
                if cu_t is None or t - cu_t > 0.6:
                    luot.append([])
                luot[-1].append((f, nhan, f"quay/{nhom}"))
                cu_t = t
            # Kiểm tra chéo bằng nội dung mã: nếu giải mã được mà khác thư mục (thả nhầm hộp) thì
            # sửa lớp cả lượt theo nội dung mã; lượt "lỗi" mà giải mã ra nội dung hợp lệ thì bỏ.
            luot_ok = []
            for L in luot:
                doc = Counter()
                for f, nhan, _ in L:
                    if nhan:
                        for s in wc.detectAndDecode(cv2.imread(f))[0]:
                            s = s.strip().upper()
                            if s and s[-1] in "ABC":
                                doc["QR_" + s[-1]] += 1
                dung = doc.most_common(1)[0][0] if doc else None
                if nhom == "loi":
                    if dung:
                        thong_ke["loi: luot giai ma duoc noi dung hop le -> bo"] += 1
                        continue
                elif dung and dung != nhom:
                    thong_ke[f"{nhom}: luot tha nham hop {dung} -> sua lop"] += 1
                    L = [(f, [f"{LOP_CUA[dung]} " + d.split(" ", 1)[1] for d in nhan], f"quay/{dung}") for f, nhan, _ in L]
                elif not dung and nhom != "loi":
                    thong_ke[f"{nhom}: luot khong giai ma duoc khung nao (giu theo thu muc)"] += 1
                luot_ok.append(L)
            luot = luot_ok
            if luot:
                muc_theo_nguon[f"quay_{nhom}"].extend(luot)
                thong_ke[f"{nhom}: so luot"] += len(luot)

    # ---------- 2. Ảnh chẩn đoán lúc chạy thật, chỉ lượt đã giải mã được ----------
    if os.path.exists(a.nhan_nhap):
        theo_tep = defaultdict(list)
        for r in csv.DictReader(open(a.nhan_nhap, encoding="utf-8")):
            theo_tep[r["tep"]].append(r)
        luot_cd = defaultdict(list)
        for tep, ds in theo_tep.items():
            if any(not r["kl"].startswith("QR_") for r in ds):
                thong_ke["chan doan: bo vi co ma chua ro"] += 1
                continue
            nhan = [yolo_dong(LOP_CUA[r["kl"]], int(r["x1"]), int(r["y1"]), int(r["x2"]), int(r["y2"])) for r in ds]
            luot_cd[(ds[0]["kl"], ds[0]["luot"])].append((os.path.join(a.chan_doan, tep), nhan, "chan_doan/" + ds[0]["kl"]))
        for (kl, _), L in luot_cd.items():
            muc_theo_nguon[f"chandoan_{kl}"].append(L[::2])      # lấy cách một khung cho đỡ trùng
            thong_ke[f"chan doan {kl}: anh"] += len(L[::2])

    # ---------- 3. Bộ cũ (đã gán nhãn tay) ----------
    if os.path.isdir(a.cu):
        for lop in "ABC":
            ds = sorted(glob.glob(os.path.join(a.cu, f"QR_{lop} (*).jpg")), key=lambda f: int(f.split("(")[1].split(")")[0]))
            khoi = []
            for i in range(0, len(ds), 5):                       # khối 5 ảnh liên tiếp coi như một lượt
                L = []
                for f in ds[i:i + 5]:
                    f_txt = f[:-4] + ".txt"
                    if not os.path.exists(f_txt):
                        continue
                    dong = [d.strip() for d in open(f_txt, encoding="utf-8") if len(d.split()) == 5]
                    if dong:
                        L.append((f, dong, "cu/QR_" + lop))
                if L:
                    khoi.append(L)
            muc_theo_nguon[f"cu_QR_{lop}"].extend(khoi)
            thong_ke[f"cu QR_{lop}: anh"] += sum(len(L) for L in khoi)

    # ---------- chia tập và ghi ----------
    dem = Counter()
    for tap in ("train", "val", "test"):
        os.makedirs(os.path.join(a.ra, "images", tap))
        os.makedirs(os.path.join(a.ra, "labels", tap))
    with open(os.path.join(a.ra, "manifest.csv"), "w", newline="", encoding="utf-8") as f_man:
        w = csv.writer(f_man)
        w.writerow(["tap", "tep", "nguon", "anh_goc", "nhan"])
        stt = 0
        for khoa in sorted(muc_theo_nguon):
            for tap, ds in chia_luot(muc_theo_nguon[khoa], rng).items():
                for f, nhan, nguon in ds:
                    stt += 1
                    ten = f"{stt:06d}"
                    anh = cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_COLOR)
                    if anh is None:
                        continue
                    cv2.imwrite(os.path.join(a.ra, "images", tap, ten + ".jpg"), anh, [cv2.IMWRITE_JPEG_QUALITY, 95])
                    with open(os.path.join(a.ra, "labels", tap, ten + ".txt"), "w") as g:
                        g.write("\n".join(nhan) + ("\n" if nhan else ""))
                    w.writerow([tap, ten, nguon, f, " | ".join(nhan)])
                    lop = TEN_LOP[int(nhan[0].split()[0])] if nhan else "nen"
                    dem[(tap, lop)] += 1
                    dem[(tap, "tong")] += 1
    with open(os.path.join(a.ra, "data.yaml"), "w", encoding="utf-8") as f:
        f.write(f"path: {os.path.abspath(a.ra).replace(os.sep, '/')}\ntrain: images/train\nval: images/val\ntest: images/test\n")
        f.write("names:\n" + "".join(f"  {k}: {v}\n" for k, v in TEN_LOP.items()))

    dong = ["== Loc anh =="] + [f"  {k}: {v}" for k, v in sorted(thong_ke.items())] + ["", "== So anh theo tap va lop =="]
    for tap in ("train", "val", "test"):
        dong.append(f"  {tap}: " + ", ".join(f"{l} {dem[(tap, l)]}" for l in ["QR_A", "QR_B", "QR_C", "LOI", "nen", "tong"]))
    open(os.path.join(a.ra, "bao_cao.txt"), "w", encoding="utf-8").write("\n".join(dong) + "\n")
    print("\n".join(dong))


if __name__ == "__main__":
    main()
