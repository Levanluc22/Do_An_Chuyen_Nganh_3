"""Giải mã QR trên vùng ảnh đã được YOLO cắt ra.

Dùng chung cho hệ thống chạy thật (doccam_xuli.py) và script thực nghiệm
(docs/thuc_nghiem) để số liệu đo phản ánh đúng code đang triển khai.
"""

import cv2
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
    xam = cv2.cvtColor(phong_to, cv2.COLOR_BGR2GRAY)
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


def giai_ma(vung_crop):
    """Trả về nhãn đọc được từ vùng crop, hoặc '' nếu không đọc được."""
    if _wechat is None:
        return giai_ma_pyzbar(vung_crop)
    nhan = giai_ma_wechat(vung_crop)
    if nhan == "" and ch.DU_PHONG_PYZBAR:
        nhan = giai_ma_pyzbar(vung_crop)
    return nhan
