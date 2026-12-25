# Buoc 2: so cac phuong an giai ma tren ma nam tron trong khung (conf >= 0.85).
import json, os, sys, time, csv
import cv2, numpy as np
from pyzbar.pyzbar import decode as pz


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


