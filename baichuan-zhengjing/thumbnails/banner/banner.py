"""白川政经 YouTube 横幅：胶片质感（颗粒、红色光晕、漏光、褪色黑位），我们的配色。
用法: python3 banner.py OUT_DIR
"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1]
A = "/home/user/josies601.github.io/baichuan-zhengjing/video/hyperframes/assets"
PITCH = "/home/user/baichuan-video-refs/素材库/纹理/Pitch.jpg"
W, H = 2560, 1440
SAFE = (W // 2 - 773, H // 2 - 212, W // 2 + 773, H // 2 + 212)  # 1546x423 所有设备可见区
rng = np.random.default_rng(8)

def f(x): return np.asarray(x, dtype=np.float32) / 255.0
def img(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def screen(a, b): return 1 - (1 - a) * (1 - b)
def blob(cx, cy, rx, ry, power=2.0):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    return np.exp(-d * power)[..., None]

# 1. 底：Pitch 纹理压暗成暖黑，黑位稍微抬起（胶片褪色感）
p = Image.open(PITCH).convert("RGB").crop((800, 2200, 800 + 5120, 2200 + 2880)).resize((W, H), Image.LANCZOS)
base = f(p)
lum = base.mean(axis=2, keepdims=True)
warm = np.array([0.071, 0.055, 0.047])  # #120E0C
base = warm + (lum - lum.mean()) * 0.55 * np.array([1.0, 0.85, 0.75])
base = np.clip(base, 0, 1)

# 2. 远景：金色中国地图线，大、虚、很淡（政经的暗示）
m = Image.open(f"{A}/img/w_map_gold.png").convert("RGBA")
m = m.resize((int(m.width * 1.25), int(m.height * 1.25)), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.6))
layer = Image.new("RGBA", (W, H)); ma = m.getchannel('A').point(lambda v: min(255, v * 3)); m.putalpha(ma)
layer.paste(m, (1560, 40), m)
la = f(layer)
base = base * (1 - la[..., 3:] * 0.0) + la[..., :3] * la[..., 3:] * 0.0

# 3. 远景：左上角一片很淡的手写般的文件字迹（模糊的文字层，像笔记本）
notes = Image.new("L", (W, H), 0); d = ImageDraw.Draw(notes)
fn = ImageFont.truetype(f"{A}/fonts/lt_el.ttf", 34)
lines = ["二十届政治局 24 人", "倒下：何卫东 张又侠 马兴瑞 陈吉宁", "376 → 279", "谁来补位？  二十一大",
         "上海 · 北京 · 新疆 · 重庆 · 广东 · 天津", "权力 = 位置 × 时间"]
for i, t in enumerate(lines):
    d.text((170 + (i % 2) * 40, 560 + i * 56), t, font=fn, fill=255)
notes = notes.rotate(-4, resample=Image.BICUBIC, center=(500, 720)).filter(ImageFilter.GaussianBlur(1.3))
na = f(notes)[..., None]
base = base * (1 - na * 0.30) + np.array([0.94, 0.86, 0.72]) * na * 0.30

# 4. 漏光：左下和右侧大片酒红/橙红光，中上方一抹淡金（screen 叠加）
leak = np.zeros((H, W, 3), np.float32)
leak += blob(-120, 1250, 900, 520, 1.6) * np.array([0.78, 0.20, 0.13]) * 0.85
leak += blob(2700, 520, 760, 900, 1.4) * np.array([0.62, 0.16, 0.12]) * 0.65
leak += blob(1300, -150, 1100, 380, 1.8) * np.array([0.94, 0.79, 0.60]) * 0.16
leak += blob(2350, 1350, 500, 260, 2.0) * np.array([0.90, 0.45, 0.20]) * 0.30
base = screen(base, leak)

cx, cy = W // 2, H // 2
# 6. 胶片：暗角、轻微色差、柔化、颗粒、灰尘
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
r = np.sqrt(((x - cx) / (W * 0.62)) ** 2 + ((y - cy) / (H * 0.62)) ** 2)
base *= (1 - np.clip(r - 0.45, 0, 1) ** 1.6 * 0.75)[..., None]
im = img(base)
rch, gch, bch = im.split()
rch = rch.transform(im.size, Image.AFFINE, (1, 0, -1.5, 0, 1, 0)); bch = bch.transform(im.size, Image.AFFINE, (1, 0, 1.5, 0, 1, 0))
im = Image.merge("RGB", (rch, gch, bch)).filter(ImageFilter.GaussianBlur(0.6))
b = f(im)
g = rng.normal(0, 1, (int(H / 1.6), int(W / 1.6))).astype(np.float32)
g = np.asarray(Image.fromarray(g).resize((W, H), Image.BICUBIC))
lumi = b.mean(axis=2, keepdims=True)
b = b + g[..., None] * 0.032 * (0.6 + 0.8 * (1 - lumi)) + rng.normal(0, 0.006, (H, W, 3)).astype(np.float32)
# 灰尘和细划痕
dust = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(dust)
for _ in range(140):
    px, py, s = rng.integers(0, W), rng.integers(0, H), rng.uniform(0.8, 2.6)
    dd.ellipse((px - s, py - s, px + s, py + s), fill=int(rng.integers(60, 160)))
for _ in range(5):
    px = rng.integers(0, W); dd.line((px, 0, px + rng.integers(-30, 30), H), fill=40, width=1)
b = screen(b, f(dust.filter(ImageFilter.GaussianBlur(0.7)))[..., None] * np.array([0.9, 0.85, 0.75]) * 0.5)
# 褪色黑位
b = 0.035 + b * 0.965
base = b
# 5. 标题：三极字海宋 “白川政经”，奶油色，红色胶片光晕（halation）
def text_layer(txt, font, xy, spacing=0, anchor="mm"):
    L = Image.new("L", (W, H), 0); dd = ImageDraw.Draw(L)
    if spacing:
        widths = [dd.textlength(c, font=font) for c in txt]
        total = sum(widths) + spacing * (len(txt) - 1)
        x = xy[0] - total / 2
        for c, w in zip(txt, widths):
            dd.text((x, xy[1]), c, font=font, fill=255, anchor="lm"); x += w + spacing
    else:
        dd.text(xy, txt, font=font, fill=255, anchor=anchor)
    return L

cx, cy = W // 2, H // 2
T = text_layer("白川政经", ImageFont.truetype(f"{A}/fonts/zhs.ttf", 178), (cx, cy - 28), spacing=40)
ta = f(T)[..., None]
halo = f(T.filter(ImageFilter.GaussianBlur(26)))[..., None]
halo2 = f(T.filter(ImageFilter.GaussianBlur(70)))[..., None]
base = screen(base, halo * np.array([0.80, 0.22, 0.14]) * 0.75 + halo2 * np.array([0.78, 0.30, 0.16]) * 0.35)
cream = np.array([0.95, 0.90, 0.80])
base = base * (1 - ta) + cream * ta

# 小字：上方出品行、下方英文副标、底部标签条
top = text_layer("BAICHUAN  ·  POLITICS  &  ECONOMY", ImageFont.truetype(f"{A}/fonts/ss4.ttf", 30), (cx, cy - 158), spacing=0)
sub = text_layer("Power, money and China — seen from another angle", ImageFont.truetype(f"{A}/fonts/lbi.ttf", 38), (cx, cy + 92))
for L, col, a in [(top, np.array([0.79, 0.57, 0.43]), 0.95), (sub, np.array([0.94, 0.79, 0.60]), 0.95)]:
    la = f(L)[..., None] * a
    base = base * (1 - la) + col * la
# 标签条：深色底 + 金色字
chip_txt = "独 立 视 角  ·  看 懂 中 国 政 经"
cf = ImageFont.truetype(f"{A}/fonts/lt_db.ttf", 30)
tw = ImageDraw.Draw(Image.new("L", (1, 1))).textlength(chip_txt, font=cf)
chip = Image.new("L", (W, H), 0); ImageDraw.Draw(chip).rectangle((cx - tw / 2 - 26, cy + 132, cx + tw / 2 + 26, cy + 180), fill=255)
ca = f(chip)[..., None] * 0.78
base = base * (1 - ca) + np.array([0.06, 0.045, 0.04]) * ca
ct = f(text_layer(chip_txt, cf, (cx, cy + 156)))[..., None]
base = base * (1 - ct) + np.array([0.94, 0.79, 0.60]) * ct

final = img(base)
os.makedirs(OUT, exist_ok=True)
final.save(f"{OUT}/白川政经_横幅_2560x1440.jpg", quality=95)

# 预览：标出各设备的可见范围
pv = final.copy(); dd = ImageDraw.Draw(pv)
for box, col, lab in [((0, H // 2 - 212, W, H // 2 + 212), (90, 200, 255), "电脑端可见 2560x423"),
                      ((W // 2 - 1235, H // 2 - 212, W // 2 + 1235, H // 2 + 212), (120, 255, 140), "平板 1855x423"),
                      (SAFE, (255, 220, 60), "所有设备都可见 1546x423")]:
    dd.rectangle(box, outline=col, width=4)
    dd.text((box[0] + 12, box[3] + 8 + 40 * ["电脑","平板","所有"].index(lab[:2])), lab, fill=col, font=ImageFont.truetype(f"{A}/fonts/lt_m.ttf", 30))
pv.save(f"{OUT}/横幅_安全区预览.jpg", quality=88)
final.crop((0, H // 2 - 212, W, H // 2 + 212)).save(f"{OUT}/横幅_电脑端实际显示.jpg", quality=92)
final.crop(SAFE).save(f"{OUT}/横幅_手机端实际显示.jpg", quality=92)
print("ok")
