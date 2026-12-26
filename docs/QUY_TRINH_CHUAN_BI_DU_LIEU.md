# Quy trình chuẩn bị dữ liệu v2 (qr + defect)

## 1. Mục tiêu và lớp nhãn

YOLO chỉ làm 2 việc: khoanh vùng QR (để bộ giải mã WeChat QR đọc) và phát hiện hộp lỗi. Nội dung QR do bộ giải mã WeChat QR đọc.

| ID | Tên | Khoanh cái gì |
|---|---|---|
| 0 | `qr` | Mã QR còn nhận ra được bằng mắt (bất kỳ nội dung nào) |
| 1 | `defect` | **Cả hộp** bị rách hoặc móp (không khoanh riêng vết rách) |

Thứ tự khi tạo nhãn trong công cụ gán nhãn phải đúng: `qr` trước, `defect` sau (để xuất ra ID 0, 1).

## 2. Chuẩn bị hộp

- **Hộp lỗi: 5 đến 8 hộp, mỗi hộp một kiểu hỏng khác nhau.**
  - Rách: xé góc/mép 1 đến 3 cm; xé giữa mặt trên; rách xuyên qua vùng QR; rạch dọc cạnh.
  - Móp: ép góc; ép cạnh; ép lõm mặt trên; bẹp cả hộp.
- Giữ riêng **1 đến 2 hộp lỗi chỉ dùng cho phiên test** (không xuất hiện ở train/val) để đo khả năng tổng quát hóa.
- Hộp tốt: hộp QR A, B, và vài hộp QR "C" cũ (làm mã lạ).

## 3. Thiết lập chụp (giống lúc vận hành)

- Camera đúng vị trí và góc như khi chạy thật, đèn LED chiếu sáng bật như khi chạy.
- Băng tải **đang chạy** ở tốc độ vận hành (để có cả mờ chuyển động) và cả khi hộp đứng yên.
- Mỗi phiên đổi một yếu tố: xoay hộp ±20°, đặt lệch trái/phải, đổi mặt, đổi thời điểm trong ngày.
- Không để tay, dây điện lọt vào khung hình; không dùng zoom.
- Chạy chương trình chụp, **không** chạy `main.py` cùng lúc (webcam chỉ một chương trình dùng được).

## 4. Số lượng và phiên chụp

| Nhóm | Tối thiểu | Mục tiêu | Nhãn |
|---|---|---|---|
| `ok` (hộp tốt, QR rõ) | 40 | 60 | `qr` |
| `rach` | 80 | 120 | `defect` (+ `qr` nếu QR còn nhận ra) |
| `mop` | 80 | 120 | `defect` (+ `qr`) |
| `khongqr` (hộp tốt úp QR xuống) | 30 | 40 | không nhãn |
| `nen` (băng tải trống) | 20 | 30 | không nhãn |
| **Tổng** | **250** | **370** | |

Dữ liệu cũ (350 ảnh hộp tốt có QR) được dùng làm ví dụ "không lỗi" nên không cần chụp nhiều ảnh `ok` mới.

Tối thiểu **4 phiên**, mỗi phiên khoảng 1/4 số lượng từng nhóm:

| Phiên | Dùng làm | Ghi chú |
|---|---|---|
| P1, P2 | train | |
| P3 | val (chỉnh tham số) | |
| P4 | test (chỉ dùng đánh giá cuối) | Chứa các hộp lỗi dành riêng cho test |

## 5. Chụp ảnh

```
python tools/thu_thap_du_lieu.py --phien P1
```

Phím: `1` ok, `2` rach, `3` mop, `4` khongqr, `5` nen; `SPACE` chụp một ảnh; `a` bật/tắt chụp tự động (mặc định 0.7 giây); `q` hoặc `ESC` thoát.

- Ảnh lưu `RAW/P1/<nhom>/P1_<nhom>_000001.jpg` (640×480, không có chữ chồng).
- Chạy lại cùng tên phiên sẽ chụp tiếp, không ghi đè.
- Thêm `--khoa-lay-net` để tắt autofocus (giúp ảnh ổn định giữa các phiên).

## 6. Gán nhãn (Make Sense hoặc LabelImg)

1. Tải ảnh của các nhóm `ok`, `rach`, `mop` lên (nhóm `khongqr`, `nen` không cần gán nhãn).
2. Tạo danh sách nhãn theo thứ tự: `qr`, `defect`.
3. Quy tắc vẽ box:
   - Box bao sát đối tượng, không để quá nhiều nền.
   - `qr`: chỉ khi QR còn nhận ra là QR. QR bị xé nát thì **chỉ gán `defect`**.
   - `defect`: bao cả hộp. Một ảnh hộp rách có thể có 2 box (`defect` bao ngoài và `qr` bên trong).
   - Hộp bị cắt một phần ở mép ảnh: vẫn gán, phần box nằm trong ảnh.
4. Xuất theo định dạng **YOLO**, rồi chép file `.txt` về **cạnh ảnh cùng tên** trong `RAW/<phien>/<nhom>/`.
5. Mẹo tiết kiệm thời gian: gán các box `qr` trước cho cả bộ, sau đó chỉ thêm box `defect`.

## 6. Dựng dataset

```
python tools/chuan_bi_dataset.py --cu "E:/Do_An_Chuyen_Nganh_2/Dataset_qr" --moi RAW --val-phien P3 --test-phien P4 --ra DATASET_V2 --ghi-de
```

(Viết trên một dòng để chạy được cả trong CMD lẫn PowerShell.) Lần đầu chưa có dữ liệu mới thì bỏ `--moi`, `--val-phien`, `--test-phien` để chỉ dựng phần dữ liệu cũ.

Script sẽ:
- gộp dữ liệu cũ thành 1 lớp `qr`, loại box lỗi (`QR_C (3)`, `QR_C (66)`), xóa chữ "Zoom/Saved";
- chia dữ liệu cũ theo khối liên tiếp 70/15/15; dữ liệu mới theo phiên;
- kiểm tra nhãn (sai lớp, tọa độ ngoài [0,1], nhóm lỗi không có box `defect`, nhóm bắt buộc có nhãn mà trống) và loại ảnh lỗi khỏi dataset, kèm danh sách để sửa;
- kiểm tra ảnh giống hệt nhau nằm ở tập khác nhau;
- ghi `data.yaml`, `manifest.csv`, `bao_cao.txt`.

Đọc báo cáo cuối: tập `val` và `test` đều phải có ví dụ lớp `defect`. Nếu có dòng "[LƯU Ý]" thì chưa đủ để đánh giá.

## 7. Huấn luyện trên Colab

Nén thư mục `DATASET_V2` thành zip rồi tải lên Colab:

```
!pip install -q ultralytics
!unzip -q DATASET_V2.zip -d /content
!yolo detect train model=yolo11n.pt data=/content/DATASET_V2/data.yaml epochs=100 imgsz=640 batch=16 seed=0 patience=30
!yolo detect val model=runs/detect/train/weights/best.pt data=/content/DATASET_V2/data.yaml split=test
```

- Dùng `imgsz=640` giống lúc chạy thật.
- Tập `val` dùng để chọn `best.pt`; tập `test` chỉ chạy **một lần** để lấy số liệu đưa vào báo cáo.
- Tải về `best.pt`, `results.csv`, `confusion_matrix.png`, `args.yaml` để lưu lại (lần trước mất dữ liệu ngay vì Colab xóa `/content`).

## 8. Kiểm tra chất lượng trước khi train

- [ ] Script không báo lỗi nhãn nào.
- [ ] Mỗi tập có cả `qr` và `defect`.
- [ ] Mở `train_batch0.jpg` mà Ultralytics tạo ra ở đầu lần train để xem box có khớp đối tượng không.
- [ ] Ảnh không còn chữ "Zoom/Saved".
- [ ] Hộp lỗi dành riêng cho test không lọt vào train/val.

## 9. Lưu trữ

Sao chép `RAW/`, `DATASET_V2.zip`, kết quả train sang Google Drive cá nhân và một ổ khác. Không đưa ảnh vào git.
