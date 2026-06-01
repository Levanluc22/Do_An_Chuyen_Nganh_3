import cv2
import threading
import time
import config as ch
from gui_dulieu_ESP32 import gui_lenh_dieu_khien


class LuongCamera:
    def __init__(self, bo_xu_ly_ai):
        self.ai = bo_xu_ly_ai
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
        self.VACH_BAT_DAU = 150  # Điểm bắt đầu thu thập kết quả
        self.VACH_CHOT_DON = 500  # Điểm chốt đơn gửi lệnh

        self.dang_chay = True
        self.luong = threading.Thread(target=self.cap_nhat_lien_tuc)
        self.luong.daemon = True
        self.luong.start()

    def _chuan_hoa_nhan(self, ten_lop: str) -> str:
        ten = ten_lop.strip().upper()
        if ten in ("QR_A", "QR_B", "QR_C"):
            return ten
        if ten in ("A", "B", "C"):
            return f"QR_{ten}"
        return ""

    def cap_nhat_lien_tuc(self):
        while self.dang_chay:
            thanh_cong, khung_hinh = self.camera.read()
            if not thanh_cong:
                time.sleep(0.01)
                continue

            ket_qua_ai = self.ai.phat_hien_doi_tuong(khung_hinh)

            co_hop_trong_vung_bau_chon = False
            co_hop_vuot_vach_dich = False

            for r in ket_qua_ai:
                for box in r.boxes:
                    conf = float(box.conf[0])
                    if conf >= ch.NGUONG_GUI_DI:
                        ten_lop = self.ai.mo_hinh.names[int(box.cls[0])]
                        nhan = self._chuan_hoa_nhan(ten_lop)

                        if nhan != "":
                            x1, y1, x2, y2 = map(int, box.xyxy[0])
                            cx = (x1 + x2) // 2  # Tính tọa độ tâm X của hộp hàng

                            cv2.rectangle(
                                khung_hinh, (x1, y1), (x2, y2), (0, 255, 0), 2
                            )
                            cv2.putText(
                                khung_hinh,
                                f"{nhan} ({conf:.2f})",
                                (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.6,
                                (0, 255, 0),
                                2,
                            )

                            # LOGIC TÍNH PHIẾU BẦU DỰA TRÊN TỌA ĐỘ X
                            if self.VACH_BAT_DAU <= cx <= self.VACH_CHOT_DON:
                                self.phieu_bau[nhan] += 1
                                co_hop_trong_vung_bau_chon = True
                            elif cx > self.VACH_CHOT_DON:
                                co_hop_vuot_vach_dich = True

            # Vẽ hai đường ranh giới để bạn dễ quan sát trên Dashboard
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

            # Hiện số phiếu trực tiếp lên Camera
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

            # NẾU CÓ HỘP VƯỢT VẠCH ĐÍCH -> CHỐT KẾT QUẢ
            if co_hop_vuot_vach_dich:
                tong_phieu = sum(self.phieu_bau.values())
                # Phải thu thập ít nhất 5 phiếu và cách lần chốt trước 0.8 giây để tránh spam
                if tong_phieu > 5 and (
                    thoi_gian_hien_tai - self.thoi_gian_gui_cuoi > 0.8
                ):
                    nhan_win = max(self.phieu_bau, key=self.phieu_bau.get)
                    print(
                        f"\n[AI] >>> ĐÃ CHỐT HÀNG: {nhan_win} (Với {self.phieu_bau[nhan_win]}/{tong_phieu} khung hình đúng) <<<"
                    )

                    gui_lenh_dieu_khien(nhan_win)

                    # Xóa sạch phiếu bầu để đón hộp tiếp theo ngay lập tức
                    self.phieu_bau = {"QR_A": 0, "QR_B": 0, "QR_C": 0}
                    self.thoi_gian_gui_cuoi = thoi_gian_hien_tai

            # Nếu băng chuyền trống trơn, tự động dọn rác thùng phiếu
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
