import cv2
import threading
import time
import math
import config as ch
from gui_dulieu_ESP32 import gui_du_lieu_bat_dong_bo

class LuongCamera:
    def __init__(self, bo_xu_ly_ai):
        self.ai = bo_xu_ly_ai # Lưu đối tượng AI được truyền vào
        
        print("--- Đang mở Camera... ---")
        # Thử mở với backend DSHOW trên Windows để khởi động nhanh hơn
        self.camera = cv2.VideoCapture(1, cv2.CAP_DSHOW)
        if not self.camera.isOpened():
             print("Backend DSHOW thất bại, thử mặc định...")
             self.camera = cv2.VideoCapture(1)
             if not self.camera.isOpened():
                print("LỖI: Không thể mở Webcam!")
                exit(1)
             
        # Cài đặt độ phân giải
        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, ch.CHIEU_RONG_KHUNG)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, ch.CHIEU_CAO_KHUNG)
        self.camera.set(cv2.CAP_PROP_FPS, 60)

        # Các biến trạng thái
        self.loai_gui_gan_nhat = ""
        self.thoi_gian_gui_cuoi = 0
        self.dang_chay = True
        self.ten_cua_so = "He Thong Nhan Dien (Nhan 'q' de thoat)"

        # Khởi động luồng xử lý
        self.luong = threading.Thread(target=self.cap_nhat_lien_tuc)
        self.luong.daemon = True
        self.luong.start()
        print(f"--- Camera OK. Cửa sổ hiển thị: '{self.ten_cua_so}' ---")

    def cap_nhat_lien_tuc(self):
        """Vòng lặp chính: Đọc -> AI -> Logic gửi -> Hiển thị"""
        while self.dang_chay:
            thanh_cong, khung_hinh = self.camera.read()
            if not thanh_cong:
                time.sleep(0.01)
                continue
            
            # 1. GỌI AI NHẬN DIỆN
            # >>> LƯU Ý TÊN HÀM NÀY PHẢI KHỚP VỚI FILE xu_ly_ai.py <<<
            ket_qua_ai = self.ai.phat_hien_doi_tuong(khung_hinh)
            
            phat_hien_trong_khung_nay = None

            # 2. DUYỆT KẾT QUẢ VÀ XỬ LÝ
            for r in ket_qua_ai:
                for box in r.boxes:
                    id_lop = int(box.cls[0])
                    # Lấy tên lớp (ví dụ: "QR_A", "QR_B", "chai_nuoc"...)
                    ten_lop = self.ai.mo_hinh.names[id_lop] 
                    do_tin_cay = box.conf[0]
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    
                    phat_hien_trong_khung_nay = ten_lop

                    # --- LOGIC GỬI (Chống Spam) ---
                    thoi_gian_hien_tai = time.time()
                    la_loai_moi = (ten_lop != self.loai_gui_gan_nhat)
                    het_thoi_gian_cho = (thoi_gian_hien_tai - self.thoi_gian_gui_cuoi > ch.THOI_GIAN_CHO_GUI)

                    if la_loai_moi or het_thoi_gian_cho:
                        # Chỉ gửi nếu độ tin cậy rất cao
                        if do_tin_cay >= ch.NGUONG_GUI_DI:
                            print(f">>> Phát hiện '{ten_lop}' ({do_tin_cay:.2f}) -> Gửi ESP32")
                            gui_du_lieu_bat_dong_bo(ten_lop)
                            
                            self.loai_gui_gan_nhat = ten_lop
                            self.thoi_gian_gui_cuoi = thoi_gian_hien_tai
                            mau_sac = (0, 255, 0) # Xanh lá (Đã gửi)
                        else:
                            mau_sac = (0, 165, 255) # Cam (Chưa đủ tin cậy)
                    else:
                         mau_sac = (0, 255, 255) # Vàng (Đang chờ gửi lại)

                    # --- VẼ KHUNG VÀ CHỮ ---
                    cv2.rectangle(khung_hinh, (x1, y1), (x2, y2), mau_sac, 2)
                    nhan_hien_thi = f"{ten_lop} ({do_tin_cay:.2f})"
                    # Vẽ nền chữ cho dễ đọc
                    (w, h), _ = cv2.getTextSize(nhan_hien_thi, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)
                    cv2.rectangle(khung_hinh, (x1, y1 - 20), (x1 + w, y1), mau_sac, -1)
                    cv2.putText(khung_hinh, nhan_hien_thi, (x1, y1 - 5), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,0,0), 2)

            # Reset trạng thái nếu lâu không thấy gì
            if phat_hien_trong_khung_nay is None and (time.time() - self.thoi_gian_gui_cuoi > ch.THOI_GIAN_CHO_GUI):
                 self.loai_gui_gan_nhat = ""

            # 3. HIỂN THỊ LÊN MÀN HÌNH
            cv2.imshow(self.ten_cua_so, khung_hinh)

            # Kiểm tra phím nhấn 'q' hoặc đóng cửa sổ
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or cv2.getWindowProperty(self.ten_cua_so, cv2.WND_PROP_VISIBLE) < 1:
                self.dang_chay = False
            
    def dung_lai(self):
        """Dọn dẹp tài nguyên khi tắt"""
        self.dang_chay = False
        time.sleep(0.5) # Chờ luồng kết thúc
        if self.camera.isOpened():
            self.camera.release()
        cv2.destroyAllWindows()
        print("Đã đóng Camera.")