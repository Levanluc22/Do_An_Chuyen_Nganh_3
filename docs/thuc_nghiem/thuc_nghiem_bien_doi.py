"""7 điều kiện ảnh dùng trong thực nghiệm offline.

Chép nguyên tham số từ thuc_nghiem_offline.py để kết quả so sánh được với nhau.
"""

import cv2
import numpy as np


def lam_toi(i):
    return np.clip(i.astype(np.float32) * 0.45, 0, 255).astype(np.uint8)


def lam_sang(i):
    return np.clip(i.astype(np.float32) * 1.6 + 20, 0, 255).astype(np.uint8)


def lam_mo(i):
    return cv2.GaussianBlur(i, (0, 0), 2.5)


def xoay(goc):
    def f(i):
        h, w = i.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), goc, 1.0)
        return cv2.warpAffine(i, M, (w, h), borderMode=cv2.BORDER_REPLICATE)

    return f


def nhieu(i):
    rng = np.random.default_rng(0)
    n = rng.normal(0, 18, i.shape)
    return np.clip(i.astype(np.float32) + n, 0, 255).astype(np.uint8)


KICH_BAN = {
    "Ảnh gốc": lambda i: i,
    "Thiếu sáng (x0.45)": lam_toi,
    "Quá sáng (x1.6+20)": lam_sang,
    "Mờ (Gaussian σ=2.5)": lam_mo,
    "Xoay +20°": xoay(20),
    "Xoay -20°": xoay(-20),
    "Nhiễu (σ=18)": nhieu,
}
