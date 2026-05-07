import time
import sys
# Import các lớp từ các file khác. Tên lớp phải khớp chính xác.
from AI_nhandien import BoXuLyAI
from doccam_xuli import LuongCamera

# ==============================================================================
# CHƯƠNG TRÌNH CHÍNH
# ==============================================================================
if __name__ == "__main__":
    print("\n=== KHỞI ĐỘNG HỆ THỐNG PYTHON (AI + CAMERA) ===")

    # 1. Khởi tạo AI
    try:
        bo_xu_ly_ai = BoXuLyAI()
    except Exception:
        sys.exit(1) # Thoát nếu lỗi AI

    # 2. Khởi tạo Camera (truyền AI vào)
    luong_camera = LuongCamera(bo_xu_ly_ai)

    print("\n--- Hệ thống đang chạy. Nhấn 'q' trên cửa sổ video để thoát. ---")

    try:
        # Vòng lặp chính giữ chương trình sống
        while luong_camera.dang_chay:
            time.sleep(0.5) # Ngủ để giảm tải CPU

    except KeyboardInterrupt:
        print("\n--- Nhận tín hiệu dừng (Ctrl+C)... ---")
    finally:
        print("--- Đang dừng hệ thống... ---")
        luong_camera.dung_lai()
        print("Đã thoát an toàn.")