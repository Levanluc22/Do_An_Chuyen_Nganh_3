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

        self.loai_da_gui = ""
        self.thoi_gian_gui_cuoi = 0
        self.dang_khoa = False
        self.khung_khong_phat_hien = 0

        self.dang_chay = True
        self.ten_cua_so = "He Thong Nhan Dien"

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

            ten_lop_tot_nhat = None
            do_tin_cay_tot = 0.0
            box_tot_nhat = None

            for r in ket_qua_ai:
                for box in r.boxes:
                    conf = float(box.conf[0])
                    if conf > do_tin_cay_tot:
                        do_tin_cay_tot = conf
                        ten_lop_tot_nhat = self.ai.mo_hinh.names[int(box.cls[0])]
                        box_tot_nhat = list(map(int, box.xyxy[0]))

            if ten_lop_tot_nhat is not None:
                self.khung_khong_phat_hien = 0

                nhan_chuan = self._chuan_hoa_nhan(ten_lop_tot_nhat)

                mau_sac = (0, 200, 0)
                if box_tot_nhat:
                    x1, y1, x2, y2 = box_tot_nhat
                    cv2.rectangle(khung_hinh, (x1, y1), (x2, y2), mau_sac, 2)
                    nhan_hien_thi = f"{ten_lop_tot_nhat} ({do_tin_cay_tot:.2f})"
                    (w, h), _ = cv2.getTextSize(
                        nhan_hien_thi, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2
                    )
                    cv2.rectangle(khung_hinh, (x1, y1 - 22), (x1 + w, y1), mau_sac, -1)
                    cv2.putText(
                        khung_hinh,
                        nhan_hien_thi,
                        (x1, y1 - 5),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        (0, 0, 0),
                        2,
                    )

                thoi_gian_hien_tai = time.time()
                la_nhan_hop_le = nhan_chuan != ""
                du_do_tin_cay = do_tin_cay_tot >= ch.NGUONG_GUI_DI
                la_loai_moi = nhan_chuan != self.loai_da_gui
                het_thoi_gian_cho = thoi_gian_hien_tai - self.thoi_gian_gui_cuoi > 3.0

                if la_nhan_hop_le and du_do_tin_cay and not self.dang_khoa:
                    if la_loai_moi or het_thoi_gian_cho:
                        # THÊM LOG BÁO PHÁT HIỆN Ở ĐÂY
                        print(f"\n[AI] PHÁT HIỆN => {nhan_chuan} (Khóa chống spam!)")

                        gui_lenh_dieu_khien(nhan_chuan)
                        self.loai_da_gui = nhan_chuan
                        self.thoi_gian_gui_cuoi = thoi_gian_hien_tai
                        self.dang_khoa = True

            else:
                self.khung_khong_phat_hien += 1
                if self.khung_khong_phat_hien >= 90:
                    if self.dang_khoa:
                        # THÊM LOG BÁO MỞ KHÓA Ở ĐÂY
                        print("[AI] Hàng đã qua => MỞ KHÓA, Sẵn sàng!")

                    self.dang_khoa = False
                    self.loai_da_gui = ""
                    self.khung_khong_phat_hien = 0

            trang_thai_text = (
                f"Trang thai: {'DANG XU LY - CHO...' if self.dang_khoa else 'SAN SANG'}"
            )
            cv2.putText(
                khung_hinh,
                trang_thai_text,
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 255, 255),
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
