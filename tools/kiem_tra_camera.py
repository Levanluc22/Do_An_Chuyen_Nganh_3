"""Chạy thử pipeline AI (YOLO + giải mã QR) trực tiếp trên camera, KHÔNG gửi MQTT.

Dùng đúng model và hàm giải mã của hệ thống chạy thật (src/HeThong_AI).
Ghi log từng khung ra CSV và lưu vài ảnh minh chứng để xem lại.

Chạy:  python tools/kiem_tra_camera.py [so_giay] [chi_so_camera] [thu_muc_ket_qua]
       Nhấn q trên cửa sổ hình để dừng sớm.
"""

import csv
import os
import sys
import time

import cv2

THU_MUC_AI = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "HeThong_AI")
)
sys.path.insert(0, THU_MUC_AI)

import config as ch  # noqa: E402
import giai_ma_qr as gm  # noqa: E402
from ultralytics import YOLO  # noqa: E402

so_giay = float(sys.argv[1]) if len(sys.argv) > 1 else 60
chi_so = int(sys.argv[2]) if len(sys.argv) > 2 else ch.CHI_SO_CAMERA
thu_muc = sys.argv[3] if len(sys.argv) > 3 else "ket_qua_kiem_tra_camera"
os.makedirs(thu_muc, exist_ok=True)

mo_hinh = YOLO(os.path.join(THU_MUC_AI, ch.DUONG_DAN_MO_HINH))
camera = cv2.VideoCapture(chi_so, cv2.CAP_DSHOW)
if not camera.isOpened():
    sys.exit(f"Không mở được camera {chi_so}")
camera.set(cv2.CAP_PROP_FRAME_WIDTH, ch.CHIEU_RONG_KHUNG)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, ch.CHIEU_CAO_KHUNG)
camera.set(cv2.CAP_PROP_FPS, 60)

co_cua_so = True
cac_dong = []
da_luu = {}  # loại sự kiện -> số ảnh đã lưu
bat_dau = time.time()
print(f"Bộ giải mã: {gm.ten_bo_giai_ma()} | camera {chi_so} | chạy {so_giay:.0f} giây", flush=True)


def luu_anh(loai, khung, toi_da=6):
    if da_luu.get(loai, 0) < toi_da:
        da_luu[loai] = da_luu.get(loai, 0) + 1
        cv2.imwrite(os.path.join(thu_muc, f"{loai}_{da_luu[loai]}.jpg"), khung)


while time.time() - bat_dau < so_giay:
    t0 = time.perf_counter()
    ok, khung = camera.read()
    if not ok:
        cac_dong.append((round(time.time() - bat_dau, 2), 0, "", "", "", "", "", "", "", ""))
        time.sleep(0.01)
        continue
    t1 = time.perf_counter()
    ket_qua = mo_hinh(khung, conf=ch.NGUONG_PHAT_HIEN, verbose=False)[0]
    t2 = time.perf_counter()

    cao, rong = khung.shape[:2]
    hien_thi = khung.copy()
    conf_max = 0.0
    lop_yolo = nhan_w = nhan_p = ""
    kich_thuoc = ""
    t_w = t_p = 0.0
    for box in ket_qua.boxes:
        conf = float(box.conf[0])
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        dat = conf >= ch.NGUONG_GUI_DI
        cv2.rectangle(hien_thi, (x1, y1), (x2, y2), (255, 0, 0) if dat else (0, 165, 255), 2)
        if conf > conf_max:
            conf_max = conf
            lop_yolo = mo_hinh.names[int(box.cls[0])]
            kich_thuoc = f"{x2 - x1}x{y2 - y1}"
        if not dat:
            continue
        pad = 20
        crop = khung[max(0, y1 - pad):min(cao, y2 + pad), max(0, x1 - pad):min(rong, x2 + pad)]
        if crop.shape[0] < 10 or crop.shape[1] < 10:
            continue
        ta = time.perf_counter()
        n = gm.giai_ma_wechat(crop) if gm.ten_bo_giai_ma() == "wechat" else ""
        tb = time.perf_counter()
        nhan_w = n or nhan_w
        n = gm.giai_ma_pyzbar(crop)
        t_w += (tb - ta) * 1000
        t_p += (time.perf_counter() - tb) * 1000
        nhan_p = n or nhan_p
        cv2.putText(hien_thi, f"{conf:.2f} W:{nhan_w or '-'} P:{nhan_p or '-'}", (x1, max(15, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0) if nhan_w else (0, 0, 255), 2)

    con_lai = so_giay - (time.time() - bat_dau)
    cv2.putText(hien_thi, f"Con {con_lai:.0f}s - nhan q de dung", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)

    if conf_max >= ch.NGUONG_GUI_DI:
        if nhan_w and lop_yolo and nhan_w != lop_yolo:
            luu_anh("LECH_yolo_khac_qr", hien_thi)
        elif nhan_w:
            luu_anh("doc_duoc_" + nhan_w, hien_thi, 3)
        else:
            luu_anh("co_box_khong_doc_duoc", hien_thi)
            luu_anh("goc_co_box_khong_doc_duoc", khung)
    elif conf_max > 0:
        luu_anh("box_duoi_nguong", hien_thi)
    if len(cac_dong) % 150 == 0:
        luu_anh("dinh_ky", hien_thi, 8)

    cac_dong.append((
        round(time.time() - bat_dau, 2), 1, len(ket_qua.boxes), round(conf_max, 3), lop_yolo, kich_thuoc,
        nhan_w, nhan_p, round((t2 - t1) * 1000, 1), round(t_w, 2),
    ))

    if co_cua_so:
        try:
            cv2.imshow("Kiem tra camera (q de dung)", hien_thi)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
        except cv2.error:
            co_cua_so = False  # bản OpenCV không có giao diện: vẫn chạy và ghi log

camera.release()
if co_cua_so:
    cv2.destroyAllWindows()

with open(os.path.join(thu_muc, "log_khung.csv"), "w", newline="", encoding="utf-8-sig") as f:
    ghi = csv.writer(f)
    ghi.writerow(["giay", "doc_duoc_khung", "so_box", "conf_max", "lop_yolo", "kich_thuoc_box",
                  "nhan_wechat", "nhan_pyzbar", "ms_yolo", "ms_wechat"])
    ghi.writerows(cac_dong)

tong = len(cac_dong)
doc = [d for d in cac_dong if d[1] == 1]
co_box = [d for d in doc if d[3] != "" and d[3] >= ch.NGUONG_GUI_DI]
duoi = [d for d in doc if d[3] != "" and 0 < d[3] < ch.NGUONG_GUI_DI]
thoi_gian = cac_dong[-1][0] if cac_dong else 0
print(f"Tổng vòng lặp: {tong} | khung đọc được: {len(doc)} | lỗi đọc khung: {tong - len(doc)}"
      f" | ~{len(doc) / max(thoi_gian, 0.01):.1f} khung/s")
print(f"Khung có box >= {ch.NGUONG_GUI_DI}: {len(co_box)} | chỉ có box dưới ngưỡng: {len(duoi)}")
if co_box:
    w = sum(1 for d in co_box if d[6])
    p = sum(1 for d in co_box if d[7])
    lech = sum(1 for d in co_box if d[6] and d[6] != d[4])
    print(f"  WeChat đọc được: {w} ({w / len(co_box):.1%}) | pyzbar đọc được: {p} ({p / len(co_box):.1%})")
    print(f"  Khung mà lớp YOLO khác nhãn QR đọc được: {lech}")
    for nhan in ("QR_A", "QR_B", "QR_C"):
        print(f"  {nhan}: YOLO {sum(1 for d in co_box if d[4] == nhan)} khung,"
              f" WeChat {sum(1 for d in co_box if d[6] == nhan)} khung")
if doc:
    ms = sorted(d[8] for d in doc)
    print(f"YOLO ms: trung vị {ms[len(ms) // 2]} | p95 {ms[int(len(ms) * 0.95)]}")
print("Kết quả lưu ở:", os.path.abspath(thu_muc))
