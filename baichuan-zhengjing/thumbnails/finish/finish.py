"""定稿后期：轻降噪（主角更轻）+ 放大到 3840x2160 + 轻锐化。
用法: python3 finish.py <in.png> <out.png> [--bg 6] [--keep 0.2] [--hero x0,y0,x1,y1]
--hero 给主角大致区域，用 rembg 抠出后只做很轻的降噪。"""
import argparse, numpy as np, cv2
from PIL import Image
ap=argparse.ArgumentParser(); ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--bg",type=float,default=6); ap.add_argument("--keep",type=float,default=0.2)
ap.add_argument("--hero",default="300,0,980,480"); ap.add_argument("--size",default="3840x2160")
a=ap.parse_args()
im=cv2.imread(a.inp)
bg=cv2.fastNlMeansDenoisingColored(im,None,a.bg,a.bg,7,21)
bg=cv2.addWeighted(bg,1-a.keep,im,a.keep,0)
light=cv2.fastNlMeansDenoisingColored(im,None,3,3,7,21)
xm=np.zeros(im.shape[:2],np.float32)
if a.hero:
    from rembg import remove, new_session
    x0,y0,x1,y1=map(int,a.hero.split(","))
    m=remove(Image.fromarray(im[y0:y1,x0:x1,::-1]),session=new_session("isnet-general-use"),only_mask=True)
    xm[y0:y1,x0:x1]=np.asarray(m).astype(np.float32)/255
xm=cv2.GaussianBlur(xm,(0,0),2)[...,None]
out=(light*xm+bg*(1-xm)).astype(np.float32)
W,H=map(int,a.size.split("x"))
up=cv2.resize(out,(W,H),interpolation=cv2.INTER_LANCZOS4)
bl=cv2.GaussianBlur(up,(0,0),2.2); up=np.clip(up*1.5-bl*0.5,0,255)
cv2.imwrite(a.out,up.astype(np.uint8))
