#!/usr/bin/env python3
"""人声质检和修复（频道主 2026-12-27：每期人声必须是录音棚、专业播客的水准）。

两个开源模型，都在本机跑，不收费：
  - DistillMOS（微软，听感评分，满分 5）：它和频道主的耳朵对得上，
    “前半段好、20 秒后突然变差”那条样片，它给的分正好从 4.4 掉到 3.1。
  - Sidon（东京大学等，MIT 许可，语音修复）：去掉嗓音里的沙沙声和房间声，输出 48kHz。

用法（由 laoyan_voice.py 自动调用，也可以单独用）：
  python3 voice_studio.py setup                     装环境、下模型（约 1.5GB，只需一次）
  python3 voice_studio.py score a.wav b.wav …       打分，输出 JSON
  python3 voice_studio.py restore 原.wav=修.wav …    修复
  python3 voice_studio.py check 成品.wav             每 4 秒打一次分，列出偏低的地方

注意：句子本身的发音会影响分数（没有清脆辅音的句子天然偏低 0.5 分左右），
所以挑选时只在同一句的几遍之间比，不跨句比。
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HOME = Path(os.environ.get("LAOYAN_STUDIO", Path.home() / ".cache/laoyan-studio"))
PY = HOME / "env/bin/python"
SIDON = "https://huggingface.co/sarulab-speech/sidon-v0.1/resolve/main/"
FILES = ("feature_extractor_cpu.pt", "decoder_cpu.pt")


def setup():
    HOME.mkdir(parents=True, exist_ok=True)
    if not (HOME / "ok").exists():
        subprocess.run(["uv", "venv", "-q", "--clear", "-p", "3.12", str(HOME / "env")], check=True)
        subprocess.run(["uv", "pip", "install", "-q", "--python", str(PY), "--index-url", "https://download.pytorch.org/whl/cpu",
                        "torch==2.8.0", "torchaudio==2.8.0"], check=True)
        subprocess.run(["uv", "pip", "install", "-q", "--python", str(PY), "distillmos", "transformers", "soundfile", "numpy"], check=True)
        (HOME / "ok").touch()
    for f in FILES:
        if not (HOME / f).exists():
            subprocess.run(["curl", "-sSfL", "--retry", "4", "-o", str(HOME / (f + ".part")), SIDON + f], check=True)
            (HOME / (f + ".part")).rename(HOME / f)


def call(*args):
    """从别的 Python 环境调用本文件，返回 JSON 结果。"""
    setup()
    r = subprocess.run([str(PY), str(Path(__file__).resolve()), *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def score_many(files, jobs=3):
    """{路径: [平均分, 最低分, 音高Hz]}，分几个进程同时算。"""
    from concurrent.futures import ThreadPoolExecutor
    setup()
    files, out = [str(f) for f in files], {}
    with ThreadPoolExecutor(jobs) as ex:
        for r in ex.map(lambda g: call("score", *g) if g else {}, [files[k::jobs] for k in range(jobs)]):
            out.update(r)
    return out


def restore_many(pairs):
    return call("restore", *[f"{a}={b}" for a, b in pairs])


def load16(p):
    import numpy as np
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def scorer():
    import distillmos
    import numpy as np
    import torch
    m = distillmos.ConvTransformerSQAModel()
    m.eval()

    @torch.inference_mode()
    def one(x):
        x = x / (np.abs(x).max() + 1e-9) * .7
        return float(m(torch.from_numpy(x)[None])[0])

    def windows(x, w, hop):
        n, o = 16000, []
        last = max(0, len(x) - int(w * n))  # 最后一窗贴着结尾取满长度，太短的窗分数会虚低
        for i in sorted({*range(0, last, int(hop * n)), last}):
            s = x[i:i + int(w * n)]
            if np.sqrt((s ** 2).mean()) > .01:
                o.append((round(i / n, 1), one(s)))
        return o
    return windows


def pitch(x):
    import numpy as np
    n, hop, f0 = 800, 320, []
    for i in range(0, len(x) - 2 * n, hop):
        s = x[i:i + 2 * n] - x[i:i + 2 * n].mean()
        a = np.fft.irfft(np.abs(np.fft.rfft(s * np.hanning(2 * n), 4 * n)) ** 2)
        k = 46 + int(a[46:246].argmax())  # 65–350 Hz
        if a[0] > .5 and a[k] > .45 * a[0]:
            f0.append(16000 / k)
    return float(np.median(f0)) if f0 else 100.0


def cmd_score(files):
    import torch
    torch.set_num_threads(1)
    f, out = scorer(), {}
    for p in files:
        x = load16(p)
        v = [b for _, b in f(x, 3, 2)] or [0.0]
        out[p] = [round(sum(v) / len(v), 3), round(min(v), 3), round(pitch(x), 1)]
    return out


def cmd_check(path):
    f, x = scorer(), load16(path)
    v = f(x, 4, 4)
    for k, (a, b) in enumerate(v):  # 窗口正好切在停顿上会误报：偏低的位置前后各挪一点再量，取中位数；真有问题的地方怎么挪都低
        if b < 3.8:
            t = [b] + [w[0][1] for o in (-1.3, -.7, .7, 1.3) if a + o >= 0 and (w := f(x[int((a + o) * 16000):int((a + o + 4) * 16000)], 4, 4))]
            v[k] = (a, sorted(t)[len(t) // 2])
    s = [b for _, b in v]
    return {"平均": round(sum(s) / len(s), 2), "最低": round(min(s), 2),
            "偏低": [[a, round(b, 2)] for a, b in v if b < 3.8], "逐段": [[a, round(b, 2)] for a, b in v]}


def cmd_restore(pairs):
    import numpy as np
    import soundfile as sf
    import torch
    import torchaudio
    import transformers
    pre = transformers.SeamlessM4TFeatureExtractor.from_pretrained("facebook/w2v-bert-2.0")
    fe, de = (torch.jit.load(str(HOME / f), map_location="cpu") for f in FILES)
    done = []
    with torch.inference_mode():
        for pair in pairs:
            src, dst = pair.split("=")
            x = load16(src)
            w = torchaudio.functional.highpass_biquad(torch.from_numpy(.9 * x / (np.abs(x).max() + 1e-9))[None], 16000, 50)
            w = torch.nn.functional.pad(w, (160, 24160)).view(-1)
            h = fe(pre(w.numpy(), sampling_rate=16000, return_tensors="pt")["input_features"])["last_hidden_state"]
            sf.write(dst, de(h.transpose(1, 2)).view(-1).numpy()[:len(x) * 3], 48000, subtype="FLOAT")
            done.append(dst)
    return done


if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    if c == "setup":
        setup()
        print("ok")
    elif Path(sys.prefix).resolve() != (HOME / "env").resolve():
        print(json.dumps(call(c, *a), ensure_ascii=False))
    else:
        import warnings
        warnings.filterwarnings("ignore")
        r = {"score": cmd_score, "restore": cmd_restore, "check": lambda x: cmd_check(x[0])}[c](a)
        print("\n" + json.dumps(r, ensure_ascii=False))
