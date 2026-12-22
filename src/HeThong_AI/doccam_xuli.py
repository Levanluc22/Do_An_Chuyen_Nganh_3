import cv2
import numpy as np
import threading
import time
import config as ch
from gui_dulieu_ESP32 import gui_lenh_dieu_khien
from giai_ma_qr import giai_ma


class LuongCamera:
    def __init__(self, bo_xu_ly_ai):
        self.ai = bo_xu_ly_ai
        self.khung_hinh_hien_tai = None

        if not self.mo_camera():
            print("[LỖI] Không thể mở Webcam!")
            exit(1)

        self.phieu_bau = {"QR_A": 0, "QR_B": 0, "QR_C": 0}
        self.khoa_gui_lenh = False
        self.thoi_gian_nhin_thay_cuoi = time.time()
        # Hoành độ tâm mã QR (pixel) ở lần đọc được gần nhất: gửi kèm nhãn để ESP32 biết
        # hộp đang ở đâu trong khung hình lúc nhãn được phát đi.
        self.x_tam_doc_cuoi = -1

        self.dang_chay = True
        self.luong = threading.Thread(target=self.cap_nhat_lien_tuc)
        self.luong.daemon = True
        self.luong.start()

    def mo_camera(self):
        """Mở webcam băng tải; không được thì thử camera còn lại (chỉ số 0/1)."""
        for chi_so in (ch.CHI_SO_CAMERA, 1 - ch.CHI_SO_CAMERA):
            camera = cv2.VideoCapture(chi_so, cv2.CAP_DSHOW)
            if not camera.isOpened():
                camera.release()
                continue
            if chi_so != ch.CHI_SO_CAMERA:
                print(
                    f"[CẢNH BÁO] Không mở được camera {ch.CHI_SO_CAMERA}, "
                    f"đang dùng camera {chi_so}. Kiểm tra xem có đúng webcam băng tải không!"
                )
            else:
                print(f"[CAMERA] Đang dùng camera {chi_so}")
            camera.set(cv2.CAP_PROP_FRAME_WIDTH, ch.CHIEU_RONG_KHUNG)
            camera.set(cv2.CAP_PROP_FRAME_HEIGHT, ch.CHIEU_CAO_KHUNG)
            camera.set(cv2.CAP_PROP_FPS, 60)
            self.camera = camera
            return True
        return False

    @staticmethod
    def la_khung_hong(khung_hinh):
        """Khung toàn nhiễu hạt (webcam bị rút/cắm lại khi đang chạy): hai điểm ảnh
        cạnh nhau khác nhau rất nhiều trên toàn ảnh. Ảnh thật chỉ khoảng dưới 20."""
        mau = khung_hinh[::4, ::4, 1].astype(np.int16)
        return float(np.mean(np.abs(mau[:, 1:] - mau[:, :-1]))) > 50

    def cap_nhat_lien_tuc(self):
        so_khung_loi = 0
        while self.dang_chay:
            thanh_cong, khung_hinh = self.camera.read()
            if not thanh_cong or self.la_khung_hong(khung_hinh):
                so_khung_loi += 1
                if so_khung_loi >= 15:  # khoảng 1 giây liên tục không có ảnh dùng được
                    print("[CAMERA] Mất hình hoặc ảnh nhiễu -> mở lại camera...")
                    self.camera.release()
                    bao_loi = np.zeros((ch.CHIEU_CAO_KHUNG, ch.CHIEU_RONG_KHUNG, 3), np.uint8)
                    cv2.putText(bao_loi, "MAT CAMERA - dang ket noi lai...", (40, 240),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
                    self.khung_hinh_hien_tai = bao_loi
                    time.sleep(1.0)
                    while self.dang_chay and not self.mo_camera():
                        time.sleep(1.0)
                    so_khung_loi = 0
                else:
                    time.sleep(0.01)
                continue
            so_khung_loi = 0

            ket_qua_ai = self.ai.phat_hien_doi_tuong(khung_hinh)
            h_img, w_img = khung_hinh.shape[:2]

            co_nhin_thay_box = False

            for r in ket_qua_ai:
                for box in r.boxes:
                    conf = float(box.conf[0])
                    if conf >= ch.NGUONG_GUI_DI:
                        co_nhin_thay_box = True
                        self.thoi_gian_nhin_thay_cuoi = time.time()

                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        cv2.rectangle(khung_hinh, (x1, y1), (x2, y2), (255, 0, 0), 2)

                        pad = 20
                        y1_crop = max(0, y1 - pad)
                        y2_crop = min(h_img, y2 + pad)
                        x1_crop = max(0, x1 - pad)
                        x2_crop = min(w_img, x2 + pad)

                        vung_qr_crop = khung_hinh[y1_crop:y2_crop, x1_crop:x2_crop]
                        if vung_qr_crop.shape[0] < 10 or vung_qr_crop.shape[1] < 10:
                            continue

                        nhan_doc_duoc = giai_ma(vung_qr_crop)

                        if nhan_doc_duoc != "":
                            self.x_tam_doc_cuoi = (x1 + x2) // 2
                            cv2.putText(
                                khung_hinh,
                                f"QR OK: {nhan_doc_duoc}",
                                (x1, y1 - 5),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.7,
                                (0, 255, 0),
                                2,
                            )

                            if not self.khoa_gui_lenh:
                                self.phieu_bau[nhan_doc_duoc] += 1
                                print(
                                    f"[VOTING] Đã đọc được {nhan_doc_duoc} ({self.phieu_bau[nhan_doc_duoc]}/2 phiếu)"
                                )

            if not self.khoa_gui_lenh:
                tong_phieu = sum(self.phieu_bau.values())
                if tong_phieu >= 2:
                    nhan_win = max(self.phieu_bau, key=self.phieu_bau.get)
                    print(f"\n[AI+SCAN] >>> CHỐT ĐƠN SỚM: {nhan_win} <<<")
                    print(
                        f"[AI+SCAN] >>> Đang đẩy lệnh xuống Hàng Đợi (Queue) của ESP32...\n"
                    )

                    # Dạng "QR_A,412": nhãn + hoành độ tâm mã QR. ESP32 vẫn nhận dạng "QR_A" cũ.
                    gui_lenh_dieu_khien(f"{nhan_win},{self.x_tam_doc_cuoi}")
                    self.khoa_gui_lenh = True

            thoi_gian_hien_tai = time.time()

            # --- SỬA LỖI 2: Giảm thời gian mở khóa xuống 0.4s để test tay liên tục không bị kẹt ---
            if not co_nhin_thay_box and (
                thoi_gian_hien_tai - self.thoi_gian_nhin_thay_cuoi > 0.4
            ):
                if self.khoa_gui_lenh or sum(self.phieu_bau.values()) > 0:
                    print("[SYS] Băng tải trống. Xóa dữ liệu cũ, mở khóa đón hộp mới.")
                    self.phieu_bau = {"QR_A": 0, "QR_B": 0, "QR_C": 0}
                    self.khoa_gui_lenh = False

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

            trang_thai = (
                "KHOA (Dang cho cam bien...)"
                if self.khoa_gui_lenh
                else "DANG TIM KIEM..."
            )
            mau_tt = (0, 0, 255) if self.khoa_gui_lenh else (0, 255, 0)
            cv2.putText(
                khung_hinh,
                trang_thai,
                (10, 60),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                mau_tt,
                2,
            )

            self.khung_hinh_hien_tai = khung_hinh.copy()
            time.sleep(0.01)

    def dung_lai(self):
        self.dang_chay = False
        time.sleep(0.5)
        if self.camera.isOpened():
            self.camera.release()
        cv2.destroyAllWindows()
