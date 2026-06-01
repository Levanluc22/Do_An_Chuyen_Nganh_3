import cv2
import threading
import time
from pyzbar.pyzbar import decode  # THƯ VIỆN GIẢI MÃ QR TỰ ĐỘNG
import config as ch
from gui_dulieu_ESP32 import gui_lenh_dieu_khien


class LuongCamera:
    def __init__(self, bo_xu_ly_ai):
        self.ai = bo_xu_ly_ai  # (Vẫn giữ lại để không báo lỗi main.py, nhưng ta không dùng YOLO nữa)
        self.khung_hinh_hien_tai = None

        self.camera = cv2.VideoCapture(1, cv2.CAP_DSHOW)
        if not self.camera.isOpened():
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                print("[LỖI] Không thể mở Webcam!")
                exit(1)

        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, ch.CHIEU_RONG_KHUNG)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, ch.CHIEU_CAO_KHUNG)
        self.camera.set(cv2.CAP_PROP_FPS, 60)

        # --- HỆ THỐNG BẦU CỬ (VOTING SYSTEM) ---
        self.phieu_bau = {"QR_A": 0, "QR_B": 0, "QR_C": 0}
        self.thoi_gian_gui_cuoi = 0
        self.VACH_BAT_DAU = 150
        self.VACH_CHOT_DON = 500

        self.dang_chay = True
        self.luong = threading.Thread(target=self.cap_nhat_lien_tuc)
        self.luong.daemon = True
        self.luong.start()

    def cap_nhat_lien_tuc(self):
        while self.dang_chay:
            thanh_cong, khung_hinh = self.camera.read()
            if not thanh_cong:
                time.sleep(0.01)
                continue

            co_hop_trong_vung_bau_chon = False
            co_hop_vuot_vach_dich = False

            # ========================================================
            # LÕI QUÉT MÃ QR (Thay thế hoàn toàn sự đoán mò của YOLO)
            # ========================================================
            barcodes = decode(khung_hinh)

            for barcode in barcodes:
                # Giải mã chính xác 100% văn bản ẩn trong mã QR
                data_qr = barcode.data.decode("utf-8").strip().upper()
                nhan = ""

                if data_qr in ("A", "B", "C"):
                    nhan = f"QR_{data_qr}"
                elif data_qr in ("QR_A", "QR_B", "QR_C"):
                    nhan = data_qr

                # Nếu giải mã thành công đúng loại hàng ta cần
                if nhan != "":
                    # Lấy tọa độ (x, y, w, h) của mã QR để theo dõi
                    x, y, w, h = barcode.rect
                    cx = x + (w // 2)  # Tâm X của mã QR

                    # Vẽ khung xanh và kết quả scan lên màn hình
                    cv2.rectangle(khung_hinh, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    cv2.putText(
                        khung_hinh,
                        f"SCAN OK: {nhan}",
                        (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 255, 0),
                        2,
                    )

                    # LOGIC TÍNH PHIẾU BẦU DỰA TRÊN TỌA ĐỘ X
                    if self.VACH_BAT_DAU <= cx <= self.VACH_CHOT_DON:
                        self.phieu_bau[nhan] += 1
                        co_hop_trong_vung_bau_chon = True
                    elif cx > self.VACH_CHOT_DON:
                        co_hop_vuot_vach_dich = True

            # Vẽ vạch và hiển thị số phiếu
            cv2.line(
                khung_hinh,
                (self.VACH_BAT_DAU, 0),
                (self.VACH_BAT_DAU, 480),
                (0, 255, 255),
                2,
            )
            cv2.line(
                khung_hinh,
                (self.VACH_CHOT_DON, 0),
                (self.VACH_CHOT_DON, 480),
                (0, 0, 255),
                2,
            )
            txt_phieu = f"Phieu: A:{self.phieu_bau['QR_A']} B:{self.phieu_bau['QR_B']} C:{self.phieu_bau['QR_C']}"
            cv2.putText(
                khung_hinh,
                txt_phieu,
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 0),
                2,
            )

            thoi_gian_hien_tai = time.time()

            # NẾU MÃ QR VƯỢT VẠCH ĐÍCH -> CHỐT KẾT QUẢ
            if co_hop_vuot_vach_dich:
                tong_phieu = sum(self.phieu_bau.values())
                # Dù chỉ quét được 1-2 khung hình đúng, pyzbar vẫn đảm bảo chính xác tuyệt đối
                if tong_phieu > 1 and (
                    thoi_gian_hien_tai - self.thoi_gian_gui_cuoi > 0.8
                ):
                    nhan_win = max(self.phieu_bau, key=self.phieu_bau.get)
                    print(
                        f"\n[SCANNER] >>> ĐÃ CHỐT HÀNG: {nhan_win} (Xác nhận {self.phieu_bau[nhan_win]} lần quét) <<<"
                    )

                    gui_lenh_dieu_khien(nhan_win)

                    self.phieu_bau = {"QR_A": 0, "QR_B": 0, "QR_C": 0}
                    self.thoi_gian_gui_cuoi = thoi_gian_hien_tai

            # Dọn thùng phiếu nếu băng chuyền trống
            if not co_hop_trong_vung_bau_chon and not co_hop_vuot_vach_dich:
                if sum(self.phieu_bau.values()) > 0 and (
                    thoi_gian_hien_tai - self.thoi_gian_gui_cuoi > 0.8
                ):
                    self.phieu_bau = {"QR_A": 0, "QR_B": 0, "QR_C": 0}

            self.khung_hinh_hien_tai = khung_hinh.copy()
            time.sleep(0.01)

    def dung_lai(self):
        self.dang_chay = False
        time.sleep(0.5)
        if self.camera.isOpened():
            self.camera.release()
        cv2.destroyAllWindows()
