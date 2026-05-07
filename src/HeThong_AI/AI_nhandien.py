from ultralytics import YOLO
import config as ch
import sys

class BoXuLyAI:
    def __init__(self):
        print(f"--- Đang tải mô hình AI từ: {ch.DUONG_DAN_MO_HINH} ---")
        try:
            # Tải mô hình YOLO
            self.mo_hinh = YOLO(ch.DUONG_DAN_MO_HINH)
            # Chạy thử một lần để làm nóng mô hình (tùy chọn, giúp lần đầu nhanh hơn)
            print("--- Tải thành công! Đang khởi động engine... ---")
            self.mo_hinh("https://ultralytics.com/images/bus.jpg", verbose=False)
            print("--- AI đã sẵn sàng! ---")
        except Exception as e:
            print(f"\nLỖI NGHIÊM TRỌNG: Không thể tải file mô hình '{ch.DUONG_DAN_MO_HINH}'.")
            print(f"Chi tiết lỗi: {e}")
            print("Hãy chắc chắn file .pt nằm đúng thư mục.")
            sys.exit(1) # Thoát chương trình

    def phat_hien_doi_tuong(self, khung_hinh):
        """Nhận vào một khung ảnh, trả về kết quả nhận diện"""
        # conf=ch.NGUONG_PHAT_HIEN: Chỉ lấy kết quả có độ tin cậy >= ngưỡng này
        ket_qua = self.mo_hinh(khung_hinh, conf=ch.NGUONG_PHAT_HIEN, verbose=False)
        return ket_qua