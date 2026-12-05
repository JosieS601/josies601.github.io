"""《白川政经》30 秒样片：照片慢推 + 片段 + 旁白 + 原声 + 解码字幕 + 统一调色。
所有素材路径在 CFG 里；输出到 video/out/。"""
import numpy as np, subprocess, random, os, json, sys
from PIL import Image, ImageDraw, ImageFont
W,H,FPS,SR=1920,1080,30,48000
FOOT="/home/user/baichuan-video-refs/footage/ep08_ch01"
NARR="/home/user/josies601.github.io/baichuan-zhengjing/voice/output/ep08/01_政治局_中国真正的董事会/parts"
FONTS="/home/user/josies601.github.io/baichuan-zhengjing/thumbnails/node_modules/@fontsource/noto-sans-sc/files"
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"out"); TMP=os.path.join(OUT,"tmp"); os.makedirs(TMP,exist_ok=True)
F500=f"{FONTS}/noto-sans-sc-chinese-simplified-500-normal.woff"; F700=f"{FONTS}/noto-sans-sc-chinese-simplified-700-normal.woff"
MONO="/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Medium.ttf"
if not os.path.exists(MONO): MONO="/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

# ---------- timeline ----------
SEG=[ # (start,end,kind,src,params)
 (0.0, 3.0,"photo",f"{FOOT}/02_新华门夜景.jpg",dict(z0=1.00,z1=1.07,c0=(0.5,0.5),c1=(0.5,0.45))),
 (3.0, 8.0,"photo",f"{FOOT}/01_陈吉宁会见布林肯_上海.jpg",dict(z0=1.00,z1=1.45,c0=(0.62,0.42),c1=(0.83,0.28))),
 (8.0,12.9,"photo",f"{FOOT}/04_人民大会堂礼堂.jpg",dict(z0=1.12,z1=1.00,c0=(0.5,0.45),c1=(0.5,0.5))),
 (12.9,19.3,"clip",f"{FOOT}/精选片段/C_七常委一字排开_24s.mp4",dict(ss=0.0)),
 (19.3,26.2,"clip",f"{FOOT}/精选片段/B_习近平率常委走出_20s.mp4",dict(ss=0.0)),
 (26.2,30.0,"clip",f"{FOOT}/精选片段/F_大会堂仪仗_55s.mp4",dict(ss=29.0)),
]
LABELS=[ # (t_in,t_out,text,pos)
 (0.6,2.8,"北京 · 中南海","ll"),
 (3.6,7.8,"陈吉宁 · 上海市委书记","ll"),
 (8.6,12.7,"全国代表大会 · 五年一次","ll"),
 (13.6,19.0,"二十届中央政治局常委","ll"),
 (19.8,25.9,"2022.10.23 · 人民大会堂","ll"),
]
CARD=(26.6,29.4,"第一章","政治局：中国真正的董事会")
AUD=[ # (t,file,ss,dur,gain_db)
 (3.1,f"{NARR}/001.wav",0,None,0),
 (8.4,f"{NARR}/002.wav",0,4.45,0),
 (13.1,f"{NARR}/002.wav",16.52,6.0,0),
 (19.3,f"{FOOT}/03_常委见面会_2022.webm",0.5,6.9,-1),
]
DUR=30.0

def photo_frames(src,n,z0,z1,c0,c1):
    im=Image.open(src).convert("RGB"); iw,ih=im.size
    base=max(W/iw,H/ih)  # cover
    for i in range(n):
        t=i/max(1,n-1); e=t*t*(3-2*t)
        z=z0+(z1-z0)*e; cx=c0[0]+(c1[0]-c0[0])*e; cy=c0[1]+(c1[1]-c0[1])*e
        s=base*z; vw,vh=W/s,H/s
        x0=min(max(cx*iw-vw/2,0),iw-vw); y0=min(max(cy*ih-vh/2,0),ih-vh)
        fr=im.transform((W,H),Image.AFFINE,(vw/W,0,x0,0,vh/H,y0),resample=Image.BICUBIC)
        yield fr.tobytes()

def render_segments():
    parts=[]
    for k,(a,b,kind,src,p) in enumerate(SEG):
        n=round((b-a)*FPS); out=f"{TMP}/seg{k}.mp4"; parts.append(out)
        if kind=="photo":
            pr=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
                "-c:v","libx264","-crf","16","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
            for fr in photo_frames(src,n,**p): pr.stdin.write(fr)
            pr.stdin.close(); pr.wait()
        else:
            subprocess.run(["ffmpeg","-v","error","-y","-ss",str(p["ss"]),"-i",src,"-frames:v",str(n),"-an",
                "-vf",f"scale={W}:{H},fps={FPS}","-c:v","libx264","-crf","16","-pix_fmt","yuv420p",out],check=True)
    lst=f"{TMP}/list.txt"; open(lst,"w").write("".join(f"file '{x}'\n" for x in parts))
    subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy",f"{TMP}/video_raw.mp4"],check=True)

GLYPHS="政治局常委中央会议北京上海人民代表大会党国家书记全体二十届零一二三四五六七八九"
def decode(text,t,dur=0.7):
    k=len(text); out=""
    for i,ch in enumerate(text):
        reveal=dur*(i+1)/k
        if ch in " ·.:：" or t>=reveal: out+=ch
        elif t>=reveal-0.35: out+=random.choice(GLYPHS)
        else: out+=" " if ch.isascii() else "　"
    return out

def render_overlay():
    f500=ImageFont.truetype(F500,38); f700=ImageFont.truetype(F700,78); fm=ImageFont.truetype(F700,40)
    pr=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgba","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-c:v","qtrle",f"{TMP}/overlay.mov"],stdin=subprocess.PIPE)
    random.seed(3)
    for i in range(round(DUR*FPS)):
        t=i/FPS; im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
        for a,b,txt,pos in LABELS:
            if a<=t<b:
                al=min(1,(b-t)/0.3); s=decode(txt,t-a)
                x,y=110,H-150
                d.rectangle((x-28,y+12,x-18,y+22),fill=(225,32,36,int(255*al)))
                d.text((x,y),s,font=f500,fill=(255,255,255,int(240*al)),spacing=0)
        a,b,t1,t2=CARD
        if a<=t<b:
            al=min(1,(b-t)/0.4,(t-a)/0.2)
            dim=min(1,(t-a)/0.5,(b-t)/0.4); d.rectangle((0,0,W,H),fill=(0,0,0,int(130*dim)))
            s1=decode(t1,t-a,0.4); s2=decode(t2,t-a-0.3,1.0)
            w1=d.textlength(t1,font=fm); w2=d.textlength(t2,font=f700)
            d.text(((W-w1)/2,H/2-110),s1,font=fm,fill=(225,32,36,int(255*al)))
            d.text(((W-w2)/2,H/2-40),s2,font=f700,fill=(255,255,255,int(255*al)))
        pr.stdin.write(im.tobytes())
    pr.stdin.close(); pr.wait()

def load(path,ss,dur):
    cmd=["ffmpeg","-v","error","-ss",str(ss)]+(["-t",str(dur)] if dur else [])+["-i",path,"-ac","2","-ar",str(SR),"-f","f32le","-"]
    return np.frombuffer(subprocess.run(cmd,capture_output=True,check=True).stdout,np.float32).reshape(-1,2).copy()

def music():
    n=int(DUR*SR); t=np.arange(n)/SR; m=np.zeros(n)
    sw=np.clip(t/3,0,1)*np.clip((DUR-t)/1.5,0,1)
    for f,a in [(73.42,.30),(110.0,.16),(146.83,.10),(220.0,.04)]:
        m+=a*np.sin(2*np.pi*f*t+0.3*np.sin(2*np.pi*0.07*t))
    m*=sw*(0.75+0.25*np.sin(2*np.pi*0.11*t))
    rng=np.random.default_rng(1); air=np.convolve(rng.normal(0,1,n),np.ones(200)/200,"same")*0.25*sw; m+=air
    beat=0.75
    for k in range(int(19.3/beat)):
        st=int(k*beat*SR); L=int(0.5*SR); tt=np.arange(L)/SR
        g=0.35+0.45*k/(19.3/beat)
        m[st:st+L]+=g*np.sin(2*np.pi*(48+30*np.exp(-tt*30))*tt)*np.exp(-tt*9)
    st=int(26.2*SR); L=int(3.5*SR); tt=np.arange(L)/SR
    m[st:st+L]+=0.9*np.sin(2*np.pi*(38+25*np.exp(-tt*8))*tt)*np.exp(-tt*1.4)
    rs=int(25.2*SR); L=st-rs; ramp=np.linspace(0,1,L)**3
    m[rs:st]+=np.convolve(rng.normal(0,1,L),np.ones(40)/40,"same")*ramp*0.5
    return np.stack([m,m],1)

def render_audio():
    n=int(DUR*SR); voice=np.zeros((n,2))
    for t0,p,ss,dur,g in AUD:
        x=load(p,ss,dur)*10**(g/20); st=int(t0*SR); L=min(len(x),n-st)
        fade=np.ones(L); f=int(0.03*SR); fade[:f]=np.linspace(0,1,f); fade[-f:]=np.linspace(1,0,f)
        voice[st:st+L]+=x[:L]*fade[:,None]
    env=np.convolve(np.abs(voice[:,0]),np.ones(int(0.2*SR))/(0.2*SR),"same")
    duck=np.where(env>0.01,0.30,1.0); duck=np.convolve(duck,np.ones(int(0.25*SR))/(0.25*SR),"same")
    mu=music(); mu=mu/np.max(np.abs(mu))*0.22
    mix=voice+mu*duck[:,None]
    open(f"{TMP}/mix.f32","wb").write(mix.astype(np.float32).tobytes())

def final():
    out=f"{OUT}/第8期_第01章_样片30s.mp4"
    grade="eq=saturation=0.86:contrast=1.06:brightness=-0.01,vignette=angle=PI/5,noise=alls=5:allf=t"
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"{TMP}/video_raw.mp4","-i",f"{TMP}/overlay.mov",
        "-f","f32le","-ar",str(SR),"-ac","2","-i",f"{TMP}/mix.f32",
        "-filter_complex",f"[0:v]{grade}[g];[g][1:v]overlay=format=auto,fade=t=in:st=0:d=0.5,fade=t=out:st={DUR-0.6}:d=0.6[v];[2:a]loudnorm=I=-14:TP=-1.5:LRA=11,afade=t=out:st={DUR-0.8}:d=0.8[a]",
        "-map","[v]","-map","[a]","-t",str(DUR),"-c:v","libx264","-crf","18","-preset","slow","-pix_fmt","yuv420p",
        "-c:a","aac","-b:a","256k","-ar","48000","-movflags","+faststart",out],check=True)
    print(out)

if __name__=="__main__":
    render_segments(); render_overlay(); render_audio(); final()
