import cv2, glob, os, re, time, json, csv, numpy as np
from ultralytics import YOLO
from pyzbar.pyzbar import decode
m = YOLO('best.pt'); print(m.names)
NGUONG_PH=0.5; NGUONG_GUI=0.85
def doc(img):
    """Tái hiện đúng xử lý trong doccam_xuli.py. Trả (co_box, nhan, t_ms)"""
    t=time.perf_counter()
    r=m(img,conf=NGUONG_PH,verbose=False)[0]
    h,w=img.shape[:2]; co=False; nhan=''
    for b in r.boxes:
        if float(b.conf[0])<NGUONG_GUI: continue
        co=True
        x1,y1,x2,y2=map(int,b.xyxy[0]); p=20
        c=img[max(0,y1-p):min(h,y2+p),max(0,x1-p):min(w,x2+p)]
        if c.shape[0]<10 or c.shape[1]<10: continue
        z=cv2.resize(c,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
        g=cv2.cvtColor(z,cv2.COLOR_BGR2GRAY)
        _,th=cv2.threshold(g,0,255,cv2.THRESH_BINARY|cv2.THRESH_OTSU)
        for bc in decode(th):
            d=bc.data.decode('utf-8','ignore').strip().upper()
            if d.endswith('A') or d in('A','QR_A'): nhan='QR_A'
            elif d.endswith('B') or d in('B','QR_B'): nhan='QR_B'
            elif d.endswith('C') or d in('C','QR_C'): nhan='QR_C'
    return co,nhan,(time.perf_counter()-t)*1000
def lam_toi(i): return np.clip(i.astype(np.float32)*0.45,0,255).astype(np.uint8)
def lam_sang(i): return np.clip(i.astype(np.float32)*1.6+20,0,255).astype(np.uint8)
def lam_mo(i): return cv2.GaussianBlur(i,(0,0),2.5)
def xoay(a):
    def f(i):
        h,w=i.shape[:2]; M=cv2.getRotationMatrix2D((w/2,h/2),a,1.0)
        return cv2.warpAffine(i,M,(w,h),borderMode=cv2.BORDER_REPLICATE)
    return f
def nhieu(i):
    rng=np.random.default_rng(0); n=rng.normal(0,18,i.shape)
    return np.clip(i.astype(np.float32)+n,0,255).astype(np.uint8)
KB={'Ảnh gốc':lambda i:i,'Thiếu sáng (x0.45)':lam_toi,'Quá sáng (x1.6+20)':lam_sang,
    'Mờ (Gaussian σ=2.5)':lam_mo,'Xoay +20°':xoay(20),'Xoay -20°':xoay(-20),'Nhiễu (σ=18)':nhieu}
files=sorted(glob.glob('ds/*.jpg'))
rows=[]
for ten,f in KB.items():
    for p in files:
        gt=re.search(r'QR_([ABC])',os.path.basename(p)).group(0)
        img=cv2.imread(p); co,nhan,t=doc(f(img))
        rows.append((ten,os.path.basename(p),gt,int(co),nhan,round(t,1)))
    print(ten,'xong',flush=True)
with open('ketqua_offline.csv','w',newline='',encoding='utf-8') as fo:
    w=csv.writer(fo); w.writerow(['kich_ban','anh','nhan_that','co_box','nhan_doc','ms']); w.writerows(rows)
