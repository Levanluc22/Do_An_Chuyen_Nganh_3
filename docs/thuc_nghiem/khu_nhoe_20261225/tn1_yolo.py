# Buoc 1: chay YOLO tren moi anh goc, luu hop vao json de cac thu nghiem giai ma dung lai.
import glob, json, os, sys
from ultralytics import YOLO

thu_muc = sys.argv[1]
mo_hinh = YOLO(sys.argv[2])
ra = {}
ds = sorted(glob.glob(os.path.join(thu_muc, "*_goc.jpg")))
for i, f in enumerate(ds):
    r = mo_hinh.predict(f, conf=0.5, verbose=False)[0]
    ra[os.path.basename(f)] = [
        [int(v) for v in b.xyxy[0]] + [float(b.conf[0]), int(b.cls[0])] for b in r.boxes
    ]
    if i % 200 == 0:
        print(i, len(ds), flush=True)
json.dump(ra, open(sys.argv[3], "w"))
print("xong", len(ra))
