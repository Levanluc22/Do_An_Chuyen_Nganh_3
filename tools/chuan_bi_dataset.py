"""Chuẩn bị bộ dữ liệu YOLO v2: 2 lớp  0 = qr,  1 = defect.

Việc script làm:
  1. Dữ liệu CŨ (Dataset_qr: 350 ảnh QR_A/B/C): gộp cả 3 lớp thành lớp 0 "qr", loại box lỗi/suy biến,
     xóa chữ "Zoom/Saved" chồng trên ảnh, chia theo KHỐI liên tiếp (70/15/15) để tránh rò rỉ khung hình giống nhau.
  2. Dữ liệu MỚI (RAW đã gán nhãn): chia theo PHIÊN chụp (cả phiên vào train, hoặc val, hoặc test).
  3. Kiểm tra nhãn, kiểm tra trùng ảnh giữa các tập, ghi data.yaml + manifest.csv + bao_cao.txt.

Cấu trúc dữ liệu mới (--moi):  <moi>/<phien>/<nhom>/<ten>.jpg  và  <ten>.txt (nhãn YOLO, đặt cạnh ảnh)
  nhóm ok / rach / mop  : BẮT BUỘC có nhãn
  nhóm khongqr / nen    : nhãn có thể trống (ảnh nền, không có đối tượng)

Ví dụ:
  python tools/chuan_bi_dataset.py --cu "E:/Do_An_Chuyen_Nganh_2/Dataset_qr" --ra DATASET_V2
  python tools/chuan_bi_dataset.py --cu "E:/Do_An_Chuyen_Nganh_2/Dataset_qr" --moi RAW \
         --val-phien P3 --test-phien P4 --ra DATASET_V2 --ghi-de
"""
import argparse
import csv
import hashlib
import os
import re
import shutil
import sys
from collections import Counter

import cv2
import numpy as np

TEN_LOP = {0: "qr", 1: "defect"}
NHOM_BAT_BUOC_NHAN = {"ok", "rach", "mop"}
NHOM_CHO_PHEP_TRONG = {"khongqr", "nen"}
DIEN_TICH_TOI_THIEU = 0.02   # w*h (đã chuẩn hóa); QR thật trong bộ cũ >= ~0.11 nên 0.02 là ngưỡng an toàn
VUNG_CHU = (0, 100, 0, 230)  # y0,y1,x0,x1: nơi chương trình chụp cũ in chữ "Zoom/Saved"


# ---------- tiện ích đọc/ghi (an toàn với đường dẫn Unicode trên Windows) ----------
def doc_anh(duong_dan):
    return cv2.imdecode(np.fromfile(duong_dan, np.uint8), cv2.IMREAD_COLOR)


def ghi_anh(duong_dan, anh):
    ok, buf = cv2.imencode(".jpg", anh, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if not ok:
        raise IOError(f"Không mã hóa được {duong_dan}")
    with open(duong_dan, "wb") as f:
        f.write(buf.tobytes())


def doc_nhan(duong_dan):
    """Trả về list (lop, xc, yc, w, h). Báo lỗi nếu dòng sai định dạng."""
    kq = []
    if not os.path.exists(duong_dan):
        return kq
    with open(duong_dan, encoding="utf-8") as f:
        for so_dong, dong in enumerate(f, 1):
            p = dong.split()
            if not p:
                continue
            if len(p) != 5:
                raise ValueError(f"{duong_dan}:{so_dong} cần 5 giá trị, có {len(p)}")
            kq.append((int(p[0]), *map(float, p[1:])))
    return kq


def ghi_nhan(duong_dan, hop):
    with open(duong_dan, "w", encoding="utf-8", newline="\n") as f:
        for lop, xc, yc, w, h in hop:
            f.write(f"{lop} {xc:.6f} {yc:.6f} {w:.6f} {h:.6f}\n")


def md5_file(duong_dan):
    with open(duong_dan, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


# ---------- xử lý ảnh cũ ----------
def xoa_chu_chong(anh):
    """Xóa chữ vàng/xanh 'Zoom/Saved' ở góc trên trái bằng inpaint. Trả về (ảnh, số điểm ảnh đã xử lý)."""
    y0, y1, x0, x1 = VUNG_CHU
    vung = anh[y0:y1, x0:x1].astype(np.int16)
    b, g, r = vung[..., 0], vung[..., 1], vung[..., 2]
    vang = (g > 180) & (r > 170) & (b < 110)
    xanh = (g > 180) & (r < 110) & (b < 110)
    mat_na_nho = (vang | xanh).astype(np.uint8) * 255
    so_diem = int(np.count_nonzero(mat_na_nho))
    if so_diem < 40:
        return anh, 0
    mat_na_nho = cv2.dilate(mat_na_nho, np.ones((3, 3), np.uint8), iterations=2)
    mat_na = np.zeros(anh.shape[:2], np.uint8)
    mat_na[y0:y1, x0:x1] = mat_na_nho
    return cv2.inpaint(anh, mat_na, 3, cv2.INPAINT_TELEA), so_diem


def lam_sach_nhan_cu(hop):
    giu, bo = [], []
    for lop, xc, yc, w, h in hop:
        if w * h < DIEN_TICH_TOI_THIEU:
            bo.append((lop, xc, yc, w, h))
        else:
            giu.append((0, xc, yc, w, h))  # mọi lớp cũ (A/B/C) -> 0 = qr
    return giu, bo


def chia_khoi(n, ti_le=(0.70, 0.15, 0.15)):
    """Trả về 'train'/'val'/'test' cho từng chỉ số 0..n-1, theo khối liên tiếp."""
    c1 = int(round(n * ti_le[0]))
    c2 = c1 + int(round(n * ti_le[1]))
    return ["train" if i < c1 else "val" if i < c2 else "test" for i in range(n)]


def thu_thap_cu(thu_muc, giu_chu, thong_bao):
    """Trả về list mục: dict(nguon, ten, hop, anh_ndarray|None, tap, phien, nhom)."""
    mau = re.compile(r"^QR_([ABC]) \((\d+)\)\.jpg$", re.IGNORECASE)
    theo_lop = {"A": [], "B": [], "C": []}
    for ten in os.listdir(thu_muc):
        m = mau.match(ten)
        if m:
            theo_lop[m.group(1).upper()].append((int(m.group(2)), ten))
        elif ten.lower().endswith(".jpg"):
            thong_bao.append(f"[BỎ QUA] tên không đúng mẫu QR_X (n).jpg: {ten}")
    muc = []
    xoa_chu_dem = 0
    for chu, ds in theo_lop.items():
        ds.sort()
        tap = chia_khoi(len(ds))
        for (so, ten), t in zip(ds, tap):
            ten_nhan = ten[:-4] + ".txt"
            hop_cu = doc_nhan(os.path.join(thu_muc, ten_nhan))
            hop, bo = lam_sach_nhan_cu(hop_cu)
            if bo:
                thong_bao.append(f"[SỬA NHÃN] {ten}: bỏ {len(bo)} box quá nhỏ/suy biến {[tuple(round(v,4) for v in b[3:]) for b in bo]}")
            if not hop:
                thong_bao.append(f"[LỖI] {ten}: không còn box hợp lệ sau khi làm sạch")
                continue
            anh = doc_anh(os.path.join(thu_muc, ten))
            if anh is None:
                thong_bao.append(f"[LỖI] không đọc được ảnh {ten}")
                continue
            if not giu_chu:
                anh, n = xoa_chu_chong(anh)
                xoa_chu_dem += 1 if n else 0
            muc.append(dict(nguon="cu", ten=f"cu_{chu}_{so:03d}", hop=hop, anh=anh, tap=t,
                            phien="cu", nhom=f"QR_{chu}", goc=os.path.join(thu_muc, ten)))
    thong_bao.append(f"[INFO] Đã xóa chữ chồng trên {xoa_chu_dem} ảnh cũ")
    return muc


# ---------- xử lý dữ liệu mới ----------
def thu_thap_moi(thu_muc, val, test, thong_bao):
    muc = []
    phien_ds = sorted(d for d in os.listdir(thu_muc) if os.path.isdir(os.path.join(thu_muc, d)))
    if not phien_ds:
        raise SystemExit(f"Không thấy thư mục phiên nào trong {thu_muc}")
    thieu = (set(val) | set(test)) - set(phien_ds)
    if thieu:
        raise SystemExit(f"Phiên khai báo val/test không tồn tại: {sorted(thieu)}. Có: {phien_ds}")
    if set(val) & set(test):
        raise SystemExit("Một phiên không thể vừa là val vừa là test")
    for ph in phien_ds:
        tap = "val" if ph in val else "test" if ph in test else "train"
        for nhom in sorted(os.listdir(os.path.join(thu_muc, ph))):
            d = os.path.join(thu_muc, ph, nhom)
            if not os.path.isdir(d):
                continue
            if nhom not in NHOM_BAT_BUOC_NHAN | NHOM_CHO_PHEP_TRONG:
                thong_bao.append(f"[BỎ QUA] nhóm lạ '{nhom}' trong phiên {ph}")
                continue
            for ten in sorted(os.listdir(d)):
                if not ten.lower().endswith(".jpg"):
                    continue
                duong = os.path.join(d, ten)
                hop = doc_nhan(duong[:-4] + ".txt")
                loi = []
                for lop, xc, yc, w, h in hop:
                    if lop not in TEN_LOP:
                        loi.append(f"lớp {lop} không hợp lệ")
                    if not (0 <= xc <= 1 and 0 <= yc <= 1 and 0 < w <= 1 and 0 < h <= 1):
                        loi.append("tọa độ ngoài [0,1]")
                    elif w * h < 0.005:
                        loi.append(f"box quá nhỏ ({w:.3f}x{h:.3f})")
                if nhom in NHOM_BAT_BUOC_NHAN and not hop:
                    loi.append("nhóm này bắt buộc có nhãn nhưng nhãn trống/thiếu")
                if nhom in {"rach", "mop"} and hop and not any(b[0] == 1 for b in hop):
                    loi.append("ảnh hộp lỗi nhưng không có box defect (lớp 1)")
                if loi:
                    thong_bao.append(f"[LỖI NHÃN] {ph}/{nhom}/{ten}: " + "; ".join(sorted(set(loi))))
                    continue
                muc.append(dict(nguon="moi", ten=f"{ph}_{ten[:-4]}", hop=hop, anh=None, tap=tap,
                                phien=ph, nhom=nhom, goc=duong))
    return muc


# ---------- ghi kết quả ----------
def ghi_ket_qua(muc, ra, thong_bao):
    anh_md5 = {}
    for tap in ("train", "val", "test"):
        os.makedirs(os.path.join(ra, "images", tap), exist_ok=True)
        os.makedirs(os.path.join(ra, "labels", tap), exist_ok=True)
    ten_da_dung = set()
    dong_man = []
    for m in muc:
        ten = m["ten"]
        if ten in ten_da_dung:
            raise SystemExit(f"Trùng tên file đầu ra: {ten}")
        ten_da_dung.add(ten)
        d_anh = os.path.join(ra, "images", m["tap"], ten + ".jpg")
        if m["anh"] is not None:
            ghi_anh(d_anh, m["anh"])
        else:
            shutil.copyfile(m["goc"], d_anh)
        ghi_nhan(os.path.join(ra, "labels", m["tap"], ten + ".txt"), m["hop"])
        md5 = md5_file(d_anh)
        anh_md5.setdefault(md5, []).append((m["tap"], ten))
        dong_man.append([ten + ".jpg", m["tap"], m["nguon"], m["phien"], m["nhom"]])
    trung_cheo = [v for v in anh_md5.values() if len({t for t, _ in v}) > 1]
    if trung_cheo:
        thong_bao.append(f"[CẢNH BÁO] {len(trung_cheo)} ảnh giống hệt nhau nằm ở các tập khác nhau (rò rỉ): {trung_cheo[:3]}")
    with open(os.path.join(ra, "manifest.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "tap", "nguon", "phien", "nhom"])
        w.writerows(dong_man)
    with open(os.path.join(ra, "data.yaml"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Đặt file này ở thư mục gốc của dataset (không khai báo 'path' để Ultralytics tự lấy thư mục chứa file)\n")
        f.write("train: images/train\nval: images/val\ntest: images/test\n")
        f.write("names:\n" + "".join(f"  {k}: {v}\n" for k, v in TEN_LOP.items()))


def bao_cao(muc):
    dong = ["", "=== BÁO CÁO DATASET V2 ==="]
    for tap in ("train", "val", "test"):
        ds = [m for m in muc if m["tap"] == tap]
        dem_lop = Counter(b[0] for m in ds for b in m["hop"])
        nen = sum(1 for m in ds if not m["hop"])
        dong.append(f"{tap:5s}: {len(ds):4d} ảnh | qr={dem_lop.get(0,0):4d} defect={dem_lop.get(1,0):4d} | ảnh nền (không nhãn)={nen}")
    dong.append("Theo nhóm: " + ", ".join(f"{k}={v}" for k, v in sorted(Counter(m['nhom'] for m in muc).items())))
    thieu = [t for t in ("train", "val", "test") if not any(m["tap"] == t and any(b[0] == 1 for b in m["hop"]) for m in muc)]
    if thieu:
        dong.append(f"[LƯU Ý] Tập {thieu} CHƯA có ví dụ lớp 'defect' -> chưa đánh giá được khả năng phát hiện hộp lỗi trên tập đó.")
    return "\n".join(dong)


def main():
    ap = argparse.ArgumentParser(description="Chuẩn bị dataset YOLO v2 (qr, defect)")
    ap.add_argument("--cu", help="Thư mục dữ liệu cũ (Dataset_qr)")
    ap.add_argument("--moi", help="Thư mục dữ liệu mới đã gán nhãn (RAW)")
    ap.add_argument("--ra", required=True, help="Thư mục dataset đầu ra, ví dụ DATASET_V2")
    ap.add_argument("--val-phien", default="", help="Các phiên dùng làm tập val, cách nhau bằng dấu phẩy")
    ap.add_argument("--test-phien", default="", help="Các phiên dùng làm tập test, cách nhau bằng dấu phẩy")
    ap.add_argument("--giu-chu", action="store_true", help="Không xóa chữ chồng trên ảnh cũ")
    ap.add_argument("--ghi-de", action="store_true", help="Xóa thư mục đầu ra nếu đã tồn tại")
    a = ap.parse_args()
    if not a.cu and not a.moi:
        raise SystemExit("Cần ít nhất một trong --cu hoặc --moi")
    if os.path.exists(a.ra) and os.listdir(a.ra):
        if not a.ghi_de:
            raise SystemExit(f"{a.ra} đã tồn tại và không trống. Dùng --ghi-de để xóa và tạo lại.")
        shutil.rmtree(a.ra)
    thong_bao, muc = [], []
    if a.cu:
        muc += thu_thap_cu(a.cu, a.giu_chu, thong_bao)
    if a.moi:
        val = [x for x in a.val_phien.split(",") if x]
        test = [x for x in a.test_phien.split(",") if x]
        muc += thu_thap_moi(a.moi, val, test, thong_bao)
    loi = [t for t in thong_bao if t.startswith("[LỖI")]
    ghi_ket_qua(muc, a.ra, thong_bao)
    kq = "\n".join(thong_bao) + "\n" + bao_cao(muc)
    with open(os.path.join(a.ra, "bao_cao.txt"), "w", encoding="utf-8") as f:
        f.write(kq + "\n")
    print(kq)
    if loi:
        print(f"\n>>> Có {len(loi)} lỗi nhãn. Sửa rồi chạy lại (ảnh lỗi đã bị loại khỏi dataset).")
        sys.exit(1)
    print(f"\n>>> Xong. Dataset ở: {a.ra}  (nén thư mục này thành zip để đưa lên Colab)")


if __name__ == "__main__":
    main()
