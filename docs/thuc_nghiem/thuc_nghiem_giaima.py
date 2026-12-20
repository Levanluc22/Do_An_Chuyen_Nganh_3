import cv2, glob, os, re, numpy as np, csv
from ultralytics import YOLO
from pyzbar.pyzbar import decode
m=YOLO('best.pt')
def lab(d):
    d=d.strip().upper()
    for L in 'ABC':
        if d.endswith(L) or d in (L,'QR_'+L): return 'QR_'+L
    return ''
qd=cv2.QRCodeDetector()
def variants(c):
    z=cv2.resize(c,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC); g=cv2.cvtColor(z,cv2.COLOR_BGR2GRAY)
    _,otsu=cv2.threshold(g,0,255,cv2.THRESH_BINARY|cv2.THRESH_OTSU)
    ad=cv2.adaptiveThreshold(g,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,31,5)
    g1=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY)
    return {'otsu_x2(hiện tại)':otsu,'xám_x2':g,'xám_gốc':g1,'adaptive_x2':ad}
res={}; n=0; chain=0
for p in sorted(glob.glob('ds/*.jpg')):
    gt='QR_'+re.search(r'QR_([ABC])',p).group(1); img=cv2.imread(p); h,w=img.shape[:2]
    r=m(img,conf=0.5,verbose=False)[0]
    bs=[b for b in r.boxes if float(b.conf[0])>=0.85]
    if not bs: continue
    n+=1; b=bs[0]; x1,y1,x2,y2=map(int,b.xyxy[0]); pd_=20
    c=img[max(0,y1-pd_):min(h,y2+pd_),max(0,x1-pd_):min(w,x2+pd_)]
    got=set(); 
    for k,v in variants(c).items():
        L=''.join(lab(x.data.decode('utf-8','ignore')) for x in decode(v)[:1])
        res.setdefault(k,[0,0]); res[k][0]+= (L==gt); res[k][1]+= (L!='' and L!=gt)
        if L==gt: got.add(k)
    zc=cv2.resize(c,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
    try: t,_,_=qd.detectAndDecode(zc)
    except Exception: t=''
    L=lab(t); res.setdefault('cv2_QRDetector',[0,0]); res['cv2_QRDetector'][0]+=(L==gt); res['cv2_QRDetector'][1]+=(L!='' and L!=gt)
    if L==gt: got.add('cv')
    chain+= bool(got)
print('n=',n)
for k,v in res.items(): print(f'{k:22s} đúng={v[0]} ({v[0]/n:.1%}) sai={v[1]}')
print('chuỗi dự phòng (thử lần lượt, đúng nếu bất kỳ cách nào đúng):',chain,f'{chain/n:.1%}')
