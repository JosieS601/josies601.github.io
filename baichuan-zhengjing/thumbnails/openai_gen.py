#!/usr/bin/env python3
"""用 OpenAI 图像模型生成《白川政经》封面。

用法：
  python3 openai_gen.py prompts/第8期_B.txt out/第8期_B.png 图1.png 图2.png ... [--model gpt-image-2] [--n 2]
第一张输入图是本期主角照片，其余是风格参考图。
key 由云端代理注入（host api.openai.com），这里只发占位值。
"""
import argparse, base64, json, subprocess, sys
from pathlib import Path
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("prompt"); ap.add_argument("out"); ap.add_argument("images", nargs="+")
ap.add_argument("--model", default="gpt-image-2")
ap.add_argument("--size", default="1280x720")  # 16:9 且宽高为 16 的倍数时的最小尺寸（模型有最低像素限制）
ap.add_argument("--quality", default="low")  # 样品一律低画质，省钱
ap.add_argument("--final", action="store_true", help="频道主已经点头，才加这个出大图")
ap.add_argument("--n", type=int, default=1)
ap.add_argument("--fidelity", default="", help="input_fidelity：high 尽量保留输入照片的人脸")
a = ap.parse_args()
if not a.final and (a.quality != "low" or a.size not in ("1280x720", "1024x1024")):
    sys.exit("样品只出 1280x720（封面）或 1024x1024（头像）低画质。频道主确认要做大图后，再加 --final。")

cmd = ["curl", "-sS", "--max-time", "600", "https://api.openai.com/v1/images/edits",
       "-H", "Authorization: Bearer proxy-injected",
       "--form-string", f"model={a.model}", "--form-string", f"size={a.size}",
       "--form-string", f"quality={a.quality}", "--form-string", f"n={a.n}",
       *([ "--form-string", f"input_fidelity={a.fidelity}"] if a.fidelity else []),
       "--form-string", "prompt=" + Path(a.prompt).read_text("utf-8")]
for im in a.images:
    cmd += ["-F", f"image[]=@{im}"]
r = subprocess.run(cmd, capture_output=True, text=True)
try:
    d = json.loads(r.stdout)
except json.JSONDecodeError:
    sys.exit(r.stdout[:500] + r.stderr[-500:])
if "error" in d:
    sys.exit(json.dumps(d["error"], ensure_ascii=False))
out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
for i, item in enumerate(d["data"], 1):
    p = out if a.n == 1 else out.with_name(f"{out.stem}_{i}{out.suffix}")
    raw = p.with_suffix(".raw.png"); raw.write_bytes(base64.b64decode(item["b64_json"]))
    # 原图（高清，上传 YouTube 用）+ 1280x720 预览
    im = Image.open(raw).convert("RGB"); w, h = im.size; nh = round(w * 9 / 16)
    if w != h and abs(h - nh) > 2:  # 不是 16:9 才裁
        top = (h - nh) // 2; im = im.crop((0, top, w, top + nh))
    im.save(p)
    raw.unlink(); print("saved", p, im.size)
print("usage", json.dumps(d.get("usage", {})))
