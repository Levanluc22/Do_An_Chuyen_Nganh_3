"""Theo dõi từng mã QR đi ngang khung hình và quyết định lúc nào gửi nhãn cho ESP32.

Vì sao cần: trước đây nhãn được gửi ngay khi đọc được mã (ở bất kỳ vị trí nào trong ảnh) và
chỉ có một "khóa" chung cho cả khung hình. Hệ quả:
  - thời gian từ lúc gửi nhãn đến lúc hộp chạm cảm biến dao động lớn (đo 22/12/2026:
    1202-1879 ms), nên ESP32 không phân biệt chắc được nhãn này của hộp nào;
  - hai hộp cùng nằm trong khung hình thì hộp thứ hai không bao giờ được gửi nhãn;
  - hộp có mã nhưng không đọc được thì không để lại dấu vết gì trong hàng đợi.

Cách làm ở đây:
  - mỗi mã QR mà YOLO thấy là một "vệt" riêng, bám theo hoành độ tâm (hộp chỉ đi một chiều);
  - phiếu bầu nhãn được cộng riêng cho từng vệt;
  - nhãn chỉ được gửi khi tâm mã đi qua VẠCH GỬI (một hoành độ cố định), nên mọi nhãn đều
    xuất phát từ cùng một vị trí trên băng tải -> thời gian tới cảm biến gần như không đổi;
  - tới vạch mà vẫn chưa đọc được mã thì gửi nhãn "QR_X" (mã hỏng) để giữ đúng thứ tự;
  - kèm theo nhãn là "độ trễ": đã bao nhiêu ms kể từ lúc tâm mã đi qua vạch (ước lượng từ tốc độ
    băng tải đo được trong ảnh). ESP32 trừ độ trễ này đi, nên dù nhãn được gửi sớm hay muộn vài
    khung hình thì mốc thời gian của nó vẫn quy về đúng lúc qua vạch.

Mô-đun này không phụ thuộc OpenCV hay MQTT để có thể chạy thử bằng dữ liệu giả lập.
"""

NHAN_LOI = "QR_X"


class Vet:
    def __init__(self, x, t):
        self.x = x                # hoành độ tâm mã ở lần thấy gần nhất
        self.x_dau = x            # hoành độ lúc mới xuất hiện
        self.t_cuoi = t           # lần cuối còn thấy
        self.phieu = {}           # nhãn -> số lần đọc được
        self.da_gui = None        # nhãn đã gửi (None = chưa gửi)
        self.so_lan_thay = 1      # số khung hình đã thấy mã này
        self.da_xin_dung = False  # đã xin băng tải tạm dừng để đọc mã này chưa

    def nhan_thang(self):
        if not self.phieu:
            return None
        return max(self.phieu, key=self.phieu.get)

    def tong_phieu(self):
        return sum(self.phieu.values())


class TheoDoiHop:
    def __init__(self, x_vach, huong=-1, x_chot_them=80, ban_kinh=200, lui_toi_da=40,
                 mat_sau_s=0.4, so_phieu_som=2, gui=None, xin_dung=None, vung_dung=(60, 280)):
        """
        x_vach       : hoành độ vạch gửi (pixel)
        huong        : -1 nếu hộp đi về phía x giảm (phải -> trái), +1 nếu ngược lại
        x_chot_them  : qua vạch thêm ngần này pixel mà vẫn chưa đọc được thì chốt là mã hỏng
        ban_kinh     : một phát hiện được coi là cùng vệt nếu tiến không quá ngần này pixel
                       (chỉ dùng khi chưa ước lượng được tốc độ băng tải; có tốc độ rồi thì
                       giới hạn tính theo thời gian đã không thấy mã)
        lui_toi_da   : ...và lùi không quá ngần này pixel (rung/nhiễu của khung bao)
        mat_sau_s    : không thấy vệt quá ngần này giây thì coi như mã đã ra khỏi khung hình
        so_phieu_som : số phiếu tối thiểu để coi nhãn là chắc chắn khi tới vạch
        gui          : hàm gui(nhan, x, tre_ms) được gọi mỗi khi cần gửi một nhãn
        """
        self.x_vach = x_vach
        self.huong = 1 if huong > 0 else -1
        self.x_chot_them = x_chot_them
        self.ban_kinh = ban_kinh
        self.lui_toi_da = lui_toi_da
        self.mat_sau_s = mat_sau_s
        self.so_phieu_som = so_phieu_som
        self.gui = gui
        # xin_dung(): được gọi khi một mã đã thấy vài khung hình mà chưa đọc được lần nào và đang
        # nằm trước vạch gửi trong khoảng vung_dung (pixel) -> nhờ băng tải dừng một nhịp để có ảnh
        # đứng yên, không nhòe. Mỗi mã chỉ xin một lần.
        self.xin_dung = xin_dung
        self.vung_dung = vung_dung
        self.ds_vet = []
        self.vua_gui = []         # (x, t) của các vệt đã gửi nhãn rồi mới khuất
        self.toc_do = None        # tốc độ băng tải ước lượng trong ảnh (pixel/giây)
        self.mau_toc_do = []
        self.dung_den = 0.0       # băng tải đang được yêu cầu đứng yên tới thời điểm này

    # Quãng đường đã đi qua vạch (dương = đã qua vạch), tính theo chiều chuyển động
    def _qua_vach(self, x):
        return (x - self.x_vach) * self.huong

    def _lech_du_doan(self, x, x_cu, dt):
        """Phát hiện ở x có thể là mã lần trước thấy ở x_cu (cách đây dt giây) không?
        Trả về độ lệch so với vị trí dự đoán (pixel), hoặc None nếu không thể là nó.
        Băng tải có thể đang chạy (mã tiến khoảng tốc_độ*dt) hoặc đang dừng để gắp (mã đứng yên),
        nên chấp nhận mọi quãng tiến từ 0 tới hơi quá mức dự đoán."""
        tien = (x - x_cu) * self.huong               # dương = đi đúng chiều băng tải
        v = self.toc_do if self.toc_do else 1000     # chưa đo được tốc độ: giả định rộng rãi
        # +150: đo thật 25/12/2026, giữa hai khung hình liên tiếp mã có lúc nhảy 160 px trong khi
        # tốc độ ước lượng chỉ cho ~45 px (webcam rớt khung) -> giới hạn chặt làm tách vệt.
        if tien < -self.lui_toi_da or tien > v * dt * 1.5 + 150:
            return None
        return abs(tien - (self.toc_do or 0) * dt)

    def bao_tam_dung(self, t, so_giay):
        """Bên ngoài báo: băng tải sẽ đứng yên khoảng so_giay kể từ t. Trong lúc đó mã không
        di chuyển, nên không được dự đoán nó tiến tiếp hay coi nó đã ra khỏi khung hình."""
        self.dung_den = max(self.dung_den, t + so_giay)

    def _gui(self, vet, nhan, t):
        vet.da_gui = nhan
        # Thời gian đã trôi qua kể từ lúc tâm mã đi qua vạch (âm = chưa tới vạch)
        tre = t - vet.t_cuoi
        if self.toc_do:
            tre += self._qua_vach(vet.x) / self.toc_do
        if self.gui:
            self.gui(nhan, int(vet.x), int(round(tre * 1000)))

    def cap_nhat(self, phat_hien, t):
        """phat_hien: danh sách (x_tam, nhan) của khung hình này; nhan == "" nếu không đọc được.
        t: thời điểm của khung hình (giây). Trả về danh sách vệt đang theo dõi."""
        da_ghep = set()
        # Ghép phát hiện đi trước (gần lối ra) trước, để hai hộp sát nhau không bị ghép chéo
        for x, nhan in sorted(phat_hien, key=lambda p: -p[0] * self.huong):
            tot, kc_tot = None, None
            for vet in self.ds_vet:
                if id(vet) in da_ghep:
                    continue
                kc = self._lech_du_doan(x, vet.x, t - vet.t_cuoi)
                if kc is not None and (kc_tot is None or kc < kc_tot):
                    tot, kc_tot = vet, kc
            if tot is None:
                tot = Vet(x, t)
                # Mã vừa gửi nhãn xong, khuất một lúc rồi hiện lại đúng chỗ nó phải tới: vẫn là hộp cũ
                for x_cu, t_cu in self.vua_gui:
                    if self._lech_du_doan(x, x_cu, t - t_cu) is not None:
                        tot.da_gui = "(da gui)"
                self.ds_vet.append(tot)
            da_ghep.add(id(tot))
            dt = t - tot.t_cuoi
            if dt > 0.02:
                v = (x - tot.x) * self.huong / dt
                if 100 <= v <= 3000:      # chỉ lấy lúc băng tải thật sự đang chạy
                    self.mau_toc_do = (self.mau_toc_do + [v])[-7:]
                    self.toc_do = sorted(self.mau_toc_do)[len(self.mau_toc_do) // 2]   # trung vị
            tot.x = x
            tot.t_cuoi = t
            tot.so_lan_thay += 1
            if nhan:
                tot.phieu[nhan] = tot.phieu.get(nhan, 0) + 1

        con_lai = []
        for vet in self.ds_vet:
            if (self.xin_dung and vet.da_gui is None and not vet.da_xin_dung
                    and vet.tong_phieu() == 0 and vet.so_lan_thay >= 2 and vet.t_cuoi == t
                    and self.vung_dung[0] <= -self._qua_vach(vet.x) <= self.vung_dung[1]):
                vet.da_xin_dung = True
                self.xin_dung()

            # Vị trí dự đoán ở khung hình này: mã hụt một vài khung thì vẫn chốt đúng lúc qua vạch,
            # không phải chờ tới khi nó khuất hẳn.
            dang_dung = t < self.dung_den
            if dang_dung:
                vet.t_cuoi = max(vet.t_cuoi, t - 0.05)   # đứng yên: coi như vẫn đang thấy ở chỗ cũ
            x_du_doan = vet.x + self.huong * (self.toc_do or 0) * (t - vet.t_cuoi)
            qua = self._qua_vach(x_du_doan)
            if vet.da_gui is None and qua >= 0:
                if vet.tong_phieu() >= self.so_phieu_som:
                    self._gui(vet, vet.nhan_thang(), t)
                elif qua >= self.x_chot_them:
                    # Hết đường: có một phiếu thì vẫn dùng (thực nghiệm offline: 0 lần giải mã sai
                    # trên 2.450 lần thử), không có phiếu nào thì báo mã hỏng.
                    self._gui(vet, vet.nhan_thang() or NHAN_LOI, t)

            if t - vet.t_cuoi > self.mat_sau_s:
                # Mã đã khuất mà chưa kịp gửi (YOLO hụt mấy khung cuối): chốt luôn để hộp nào
                # cũng có đúng một nhãn. Nếu mã hiện lại phía trước thì vệt mới thừa hưởng
                # trạng thái "đã gửi" (xem vua_gui), không gửi lần hai.
                if vet.da_gui is None:
                    self._gui(vet, vet.nhan_thang() or NHAN_LOI, t)
                if vet.da_gui is not None:
                    self.vua_gui.append((vet.x, vet.t_cuoi))
                continue
            con_lai.append(vet)
        self.ds_vet = con_lai
        self.vua_gui = [(x, tc) for x, tc in self.vua_gui if t - tc <= 1.0]
        return self.ds_vet
