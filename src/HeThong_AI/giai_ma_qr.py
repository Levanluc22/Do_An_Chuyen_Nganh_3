"""Giải mã QR trên vùng ảnh đã được YOLO cắt ra.

Dùng chung cho hệ thống chạy thật (doccam_xuli.py) và script thực nghiệm
(docs/thuc_nghiem) để số liệu đo phản ánh đúng code đang triển khai.
"""

import cv2
import numpy as np
from pyzbar.pyzbar import decode as pyzbar_decode

import config as ch

_wechat = None
if ch.BO_GIAI_MA == "wechat":
    try:
        _wechat = cv2.wechat_qrcode_WeChatQRCode()
    except AttributeError:
        print(
            "[CẢNH BÁO] OpenCV không có module wechat_qrcode "
            "(cần opencv-contrib-python). Chuyển sang dùng pyzbar."
        )


def ten_bo_giai_ma():
    """Tên bộ giải mã đang thực sự được dùng (sau khi xét khả năng của OpenCV)."""
    return "wechat" if _wechat is not None else "pyzbar"


def chuyen_thanh_nhan(du_lieu):
    """Đổi nội dung QR thành nhãn QR_A/QR_B/QR_C, hoặc '' nếu không hợp lệ."""
    du_lieu = du_lieu.strip().upper()
    for chu in "ABC":
        if du_lieu.endswith(chu):
            return "QR_" + chu
    return ""


def giai_ma_pyzbar(vung_crop):
    """Cách cũ: phóng 2x, nhị phân Otsu rồi đưa cho pyzbar."""
    phong_to = cv2.resize(vung_crop, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    xam = cv2.cvtColor(phong_to, cv2.COLOR_BGR2GRAY) if phong_to.ndim == 3 else phong_to
    _, nhi_phan = cv2.threshold(xam, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    nhan = ""
    for ma in pyzbar_decode(nhi_phan):
        nhan_moi = chuyen_thanh_nhan(ma.data.decode("utf-8", "ignore"))
        if nhan_moi:
            nhan = nhan_moi
    return nhan


def giai_ma_wechat(vung_crop):
    """WeChat QR (OpenCV contrib) trên crop màu gốc, không tiền xử lý."""
    cac_chuoi, _ = _wechat.detectAndDecode(vung_crop)
    for chuoi in cac_chuoi:
        nhan = chuyen_thanh_nhan(chuoi)
        if nhan:
            return nhan
    return ""


def khu_nhoe_ngang(anh_xam, do_dai, he_so_nhieu):
    """Lọc Wiener với vệt nhòe chuyển động nằm ngang dài `do_dai` điểm ảnh."""
    g = anh_xam.astype(np.float32) / 255.0
    cao, rong = g.shape
    le = 32  # đệm biên bằng cách lặp mép để giảm gợn sóng ở rìa
    g = cv2.copyMakeBorder(g, le, le, le, le, cv2.BORDER_REPLICATE)
    H, W = g.shape
    vet = np.zeros((H, W), np.float32)
    vet[0, :do_dai] = 1.0 / do_dai
    vet = np.roll(vet, -(do_dai // 2), axis=1)
    pho_vet = np.fft.rfft2(vet)
    loc = np.conj(pho_vet) / (np.abs(pho_vet) ** 2 + he_so_nhieu)
    ra = np.fft.irfft2(np.fft.rfft2(g) * loc, s=(H, W))[le:le + cao, le:le + rong]
    return np.clip(ra * 255, 0, 255).astype(np.uint8)


def giai_ma(vung_crop, ma_tron_khung=True):
    """Trả về nhãn đọc được từ vùng crop, hoặc '' nếu không đọc được.

    ma_tron_khung=False (mã còn bị mép ảnh cắt) thì không thử khử nhòe cho đỡ tốn thời gian.
    """
    if _wechat is None:
        return giai_ma_pyzbar(vung_crop)
    nhan = giai_ma_wechat(vung_crop)
    if nhan == "" and ch.DU_PHONG_PYZBAR:
        nhan = giai_ma_pyzbar(vung_crop)
    if nhan == "" and ch.KHU_NHOE_CHUYEN_DONG and ma_tron_khung:
        xam = cv2.cvtColor(vung_crop, cv2.COLOR_BGR2GRAY)
        da_khu = khu_nhoe_ngang(xam, ch.DO_DAI_NHOE_PX, ch.HE_SO_NHIEU_WIENER)
        nhan = giai_ma_pyzbar(da_khu) or giai_ma_wechat(da_khu)
    return nhan
