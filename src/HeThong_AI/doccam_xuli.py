import cv2
import numpy as np
import threading
import time
import os
import config as ch
from gui_dulieu_ESP32 import gui_lenh_dieu_khien
from giai_ma_qr import giai_ma
from theo_doi_hop import TheoDoiHop, NHAN_LOI


class LuongCamera:
    def __init__(self, bo_xu_ly_ai):
        self.ai = bo_xu_ly_ai
        self.khung_hinh_hien_tai = None

        if not self.mo_camera():
            print("[LỖI] Không thể mở Webcam!")
            exit(1)

        # Mỗi mã QR trong khung hình được theo dõi riêng; nhãn chỉ gửi khi mã đi qua vạch gửi.
        self.theo_doi = TheoDoiHop(
            x_vach=ch.VACH_GUI_X, huong=ch.HUONG_BANG_TAI, gui=self.gui_nhan,
        )
        self.nhan_gui_cuoi = "-"
        self.so_nhan_da_gui = 0

        # Luồng riêng chỉ để đọc camera: luôn giữ khung hình MỚI NHẤT kèm thời điểm chụp.
        # Nếu đọc camera ngay trong vòng xử lý (chậm hơn camera) thì nhận phải khung hình cũ nằm
        # trong bộ đệm, trễ không đều vài trăm ms -> sai thời điểm mã đi qua vạch gửi.
        self.khung_moi = None          # (đọc được?, khung hình, thời điểm chụp)
        self.so_khung_moi = 0
        self.khoa_khung = threading.Lock()
        self.dang_chay = True
        threading.Thread(target=self.doc_camera_lien_tuc, daemon=True).start()

        self.luong = threading.Thread(target=self.cap_nhat_lien_tuc)
        self.luong.daemon = True
        self.luong.start()

    def gui_nhan(self, nhan, x, tre_ms):
        """Được bộ theo dõi gọi khi một mã đi qua vạch gửi.
        Dạng tin: "QR_A,x,tre" - x: hoành độ tâm mã lúc gửi; tre: số ms đã trôi qua kể từ lúc
        tâm mã đi qua vạch (ESP32 trừ đi để mọi nhãn cùng quy về một mốc)."""
        self.so_nhan_da_gui += 1
        self.nhan_gui_cuoi = nhan
        if nhan == NHAN_LOI:
            print(f"[AI+SCAN] Mã đi qua vạch mà KHÔNG đọc được -> báo hộp lỗi ({nhan})")
        else:
            print(f"[AI+SCAN] >>> {nhan} qua vạch gửi (x={x}, trễ {tre_ms} ms) <<<")
        gui_lenh_dieu_khien(f"{nhan},{x},{tre_ms}")

    def luu_anh_chan_doan(self, khung_goc, khung_ve):
        """Lưu mọi khung hình có vật thể YOLO nhìn thấy (ảnh gốc + ảnh đã vẽ khung) để xem lại
        vì sao một hộp không đọc được, và để gom ảnh hộp lỗi làm dữ liệu sau này."""
        thu_muc = os.path.join(ch.THU_MUC_ANH_CHAN_DOAN, time.strftime("%Y%m%d"))
        os.makedirs(thu_muc, exist_ok=True)
        ten = time.strftime("%H%M%S") + f"_{int(time.time() * 1000) % 1000:03d}"
        cv2.imwrite(os.path.join(thu_muc, ten + "_goc.jpg"), khung_goc)
        cv2.imwrite(os.path.join(thu_muc, ten + "_ve.jpg"), khung_ve)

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

    def doc_camera_lien_tuc(self):
        while self.dang_chay:
            camera = self.camera
            try:
                thanh_cong, khung_hinh = camera.read()
            except Exception:
                thanh_cong, khung_hinh = False, None
            with self.khoa_khung:
                self.khung_moi = (thanh_cong, khung_hinh, time.time())
                self.so_khung_moi += 1
            if not thanh_cong:
                time.sleep(0.05)

    def lay_khung_moi(self, so_cu):
        """Chờ tới khi có khung hình mới hơn khung số so_cu. Trả về (số, đọc được?, khung, thời điểm)."""
        het_han = time.time() + 1.0
        while self.dang_chay and time.time() < het_han:
            with self.khoa_khung:
                if self.so_khung_moi != so_cu and self.khung_moi is not None:
                    return (self.so_khung_moi,) + self.khung_moi
            time.sleep(0.002)
        return so_cu, False, None, time.time()

    def cap_nhat_lien_tuc(self):
        so_khung_loi = 0
        so_khung = 0
        while self.dang_chay:
            so_khung, thanh_cong, khung_hinh, t_chup = self.lay_khung_moi(so_khung)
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

            khung_goc = khung_hinh.copy() if ch.LUU_ANH_CHAN_DOAN else None
            co_vat_the = False
            phat_hien = []   # (hoành độ tâm, nhãn đọc được hoặc "") của từng mã trong khung này

            for r in ket_qua_ai:
                # Tâm các mã QR (lớp A/B/C) trong khung này: hộp đã có mã thì không xét là hàng lỗi
                tam_ma = [((float(b.xyxy[0][0]) + float(b.xyxy[0][2])) / 2, (float(b.xyxy[0][1]) + float(b.xyxy[0][3])) / 2)
                          for b in r.boxes if r.names[int(b.cls[0])] != ch.TEN_LOP_LOI]
                for box in r.boxes:
                    conf = float(box.conf[0])
                    co_vat_the = True
                    x1, y1, x2, y2 = map(int, box.xyxy[0])

                    if r.names[int(box.cls[0])] == ch.TEN_LOP_LOI:
                        # Hàng lỗi (mã rách, mã lỗi, hộp trắng, hộp lủng): khung bao cả hộp.
                        # Chỉ tin khi hộp nằm trọn trong ảnh, đủ tin cậy và trong hộp không có mã QR nào.
                        co_ma = any(x1 <= mx <= x2 and y1 <= my <= y2 for mx, my in tam_ma)
                        tron = x1 > 3 and x2 < w_img - 4
                        dat = tron and not co_ma and conf >= ch.NGUONG_LOI
                        cv2.rectangle(khung_hinh, (x1, y1), (x2, y2), (0, 0, 255), 2 if dat else 1)
                        cv2.putText(khung_hinh, f"LOI {conf:.2f}", (x1, y1 - 5),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                        if dat:
                            # Nhãn rỗng = "thấy hộp nhưng không có mã đọc được": bộ theo dõi sẽ gửi QR_X
                            phat_hien.append(((x1 + x2) / 2, ""))
                        continue

                    cv2.putText(khung_hinh, f"{conf:.2f}", (x1, y2 + 18),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 0, 0), 2)
                    if conf < ch.NGUONG_GUI_DI:
                        # YOLO thấy nhưng chưa đủ tin cậy: vẽ khung mảnh để dễ chẩn đoán
                        cv2.rectangle(khung_hinh, (x1, y1), (x2, y2), (0, 165, 255), 1)
                    if conf >= ch.NGUONG_GUI_DI:
                        cv2.rectangle(khung_hinh, (x1, y1), (x2, y2), (255, 0, 0), 2)

                        pad = 20
                        y1_crop = max(0, y1 - pad)
                        y2_crop = min(h_img, y2 + pad)
                        x1_crop = max(0, x1 - pad)
                        x2_crop = min(w_img, x2 + pad)

                        vung_qr_crop = khung_hinh[y1_crop:y2_crop, x1_crop:x2_crop]
                        if vung_qr_crop.shape[0] < 10 or vung_qr_crop.shape[1] < 10:
                            continue

                        nhan_doc_duoc = giai_ma(vung_qr_crop, x1 > 2 and x2 < w_img - 3)
                        phat_hien.append(((x1 + x2) / 2, nhan_doc_duoc))

                        if nhan_doc_duoc != "":
                            cv2.putText(
                                khung_hinh,
                                f"QR OK: {nhan_doc_duoc}",
                                (x1, y1 - 5),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.7,
                                (0, 255, 0),
                                2,
                            )

            ds_vet = self.theo_doi.cap_nhat(phat_hien, t_chup)

            # Vạch gửi và trạng thái từng mã đang theo dõi
            cv2.line(khung_hinh, (ch.VACH_GUI_X, 0), (ch.VACH_GUI_X, h_img), (0, 255, 255), 1)
            for vet in ds_vet:
                if vet.da_gui is not None:
                    chu, mau = f"DA GUI {vet.da_gui}", (0, 0, 255)
                else:
                    chu, mau = f"{vet.nhan_thang() or '?'} ({vet.tong_phieu()} phieu)", (0, 255, 0)
                cv2.putText(khung_hinh, chu, (int(vet.x) - 60, h_img - 15),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, mau, 2)

            toc_do = self.theo_doi.toc_do
            cv2.putText(
                khung_hinh,
                f"Da gui: {self.so_nhan_da_gui} (cuoi: {self.nhan_gui_cuoi})  "
                f"Toc do: {int(toc_do) if toc_do else '-'} px/s",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 0),
                2,
            )

            if ch.LUU_ANH_CHAN_DOAN and co_vat_the:
                self.luu_anh_chan_doan(khung_goc, khung_hinh)

            self.khung_hinh_hien_tai = khung_hinh.copy()

    def dung_lai(self):
        self.dang_chay = False
        time.sleep(0.5)
        if self.camera.isOpened():
            self.camera.release()
        cv2.destroyAllWindows()
