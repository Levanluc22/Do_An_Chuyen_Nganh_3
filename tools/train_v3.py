"""Train YOLO11n 4 lớp (QR_C, QR_A, QR_B, LOI) trên DATASET_V3, khởi đầu từ trọng số best.pt hiện tại.

KHÔNG ghi đè src/HeThong_AI/best.pt. Kết quả nằm trong runs_v3/<tên>/weights/best.pt.

Chạy bằng môi trường có GPU:
    E:/venv_train/Scripts/python.exe tools/train_v3.py
"""
import argparse
import os

from ultralytics import YOLO

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join("DATASET_V3", "data.yaml"))
    ap.add_argument("--tu", default=os.path.join("src", "HeThong_AI", "best.pt"))
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--ten", default="v3")
    ap.add_argument("--device", default=None)
    a = ap.parse_args()

    mo_hinh = YOLO(a.tu)
    mo_hinh.train(
        data=a.data, epochs=a.epochs, imgsz=640, batch=a.batch, patience=15,
        project="runs_v3", name=a.ten, exist_ok=True, device=a.device, workers=2, seed=2026,
        # Nội dung mã QR quyết định lớp, và hộp luôn đi một chiều: không lật ảnh, không trộn ảnh
        fliplr=0.0, flipud=0.0, mosaic=0.0, mixup=0.0,
        degrees=180.0,      # hộp có thể xoay bất kỳ trên băng tải
        translate=0.1, scale=0.2, hsv_v=0.3, hsv_s=0.3,
    )
    # Đánh giá trên tập test (các lượt hộp model chưa từng thấy)
    kq = YOLO(os.path.join("runs_v3", a.ten, "weights", "best.pt")).val(
        data=a.data, split="test", project="runs_v3", name=a.ten + "_test", exist_ok=True)
    print("TEST mAP50 = %.4f, mAP50-95 = %.4f" % (kq.box.map50, kq.box.map))
