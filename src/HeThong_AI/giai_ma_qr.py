"""Giải mã QR trên vùng ảnh đã được YOLO cắt ra, bằng bộ giải mã WeChat QR của OpenCV contrib.

Dùng chung cho hệ thống chạy thật (doccam_xuli.py) và script thực nghiệm
(docs/thuc_nghiem) để số liệu đo phản ánh đúng code đang triển khai.
"""

import cv2

try:
    _wechat = cv2.wechat_qrcode_WeChatQRCode()
except AttributeError as loi:
    raise ImportError("OpenCV không có module wechat_qrcode: cần cài opencv-contrib-python.") from loi


def ten_bo_giai_ma():
    """Tên bộ giải mã đang dùng (hệ thống chỉ dùng một bộ giải mã)."""
    return "wechat"


def chuyen_thanh_nhan(du_lieu):
    """Đổi nội dung QR thành nhãn QR_A/QR_B/QR_C, hoặc '' nếu không hợp lệ."""
    du_lieu = du_lieu.strip().upper()
    for chu in "ABC":
        if du_lieu.endswith(chu):
            return "QR_" + chu
    return ""


def giai_ma_wechat(vung_crop):
    """WeChat QR (OpenCV contrib) trên crop màu gốc, không tiền xử lý."""
    cac_chuoi, _ = _wechat.detectAndDecode(vung_crop)
    for chuoi in cac_chuoi:
        nhan = chuyen_thanh_nhan(chuoi)
        if nhan:
            return nhan
    return ""


def giai_ma(vung_crop, ma_tron_khung=True):
    """Trả về nhãn đọc được từ vùng crop, hoặc '' nếu không đọc được.

    Tham số ma_tron_khung được giữ để nơi gọi không phải đổi; hiện không dùng.
    """
    return giai_ma_wechat(vung_crop)
