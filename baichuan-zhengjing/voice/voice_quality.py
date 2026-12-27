"""配音音质：Fish Audio 每次生成的音质有随机差别（同一句话，高频能差 7 分贝以上）。
所以每段多生成几遍，挑最干净、最清楚的一遍，再把音色轻微对齐到频道主认可的标准（2026-12-27）。"""
import subprocess
import numpy as np

SR = 44100
BANDS = np.array([80, 125, 200, 320, 500, 800, 1250, 2000, 3200, 5000, 8000, 12000])
REF = np.array([1.7, 10.8, 8.7, 7.1, 5.8, -0.0, -5.7, -11.3, -16.1, -21.5, -30.0, -26.8])  # 频道主认可的那一版（后期之前）的频谱


def load(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)


def measure(x):
    """高频、齿音、清晰度、浑浊度、尾音衰减、底噪，加上人声和杂声的比例（hnr，越大越干净）。"""
    from scipy.signal import welch
    h = 441
    d = 20 * np.log10(np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)) + 1e-7)
    pk = np.percentile(d, 90)
    sp = np.concatenate([x[i * h:(i + 1) * h] for i in np.where(d > pk - 15)[0]])
    f, P = welch(sp, SR, nperseg=min(4096, len(sp)))
    b = lambda a, c: 10 * np.log10(P[(f >= a) & (f < c)].sum() + 1e-15)
    r = b(100, 1000)
    dr = [d[i] - d[i + 10] for i in range(5, len(d) - 12)
          if d[i] > pk - 12 and d[i + 1:i + 11].max() < d[i] and d[i + 10] < pk - 14]
    return dict(mud=b(200, 500) - r, pres=b(2000, 5000) - r, sib=b(5000, 9000) - r, air=b(9000, 15000) - r,
                decay=float(np.median(dr)) if dr else 0.0, floor=float(np.percentile(d, 4) - pk), hnr=hnr(x))


def hnr(x):
    o, n = [], 3528
    e = np.sqrt(np.convolve(x ** 2, np.ones(1764) / 1764, "same"))
    th, w = np.percentile(e, 70), np.hanning(n)
    fw = np.fft.irfft(np.abs(np.fft.rfft(w, 8192)) ** 2)[:900]
    for i in range(0, len(x) - n, 1764):
        if e[i + 1764] < th:
            continue
        s = x[i:i + n]
        r = np.fft.irfft(np.abs(np.fft.rfft((s - s.mean()) * w, 8192)) ** 2)[:900]
        p = (r / r[0] / (fw / fw[0]))[140:640].max()
        if .4 < p < .9999:
            o.append(10 * np.log10(p / (1 - p)))
    return float(np.median(o)) if o else 0.0


def score(m):
    return (min(m["air"], -20) * .5 + min(m["sib"], -23) * .6 + min(m["pres"], -13) * .6 - max(0, m["mud"] + 2.6) * 2
            + min(m["decay"], 24) * .25 + min(-m["floor"], 70) * .04 + m["hnr"] * 1.5)


def match_file(src, dst):
    """音色往标准靠，每个频段最多动 4 分贝。"""
    import scipy.io.wavfile as wf
    from scipy.signal import fftconvolve, firwin2, welch
    x, h = load(src), 441
    e = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1))
    y = x[:len(e) * h][np.repeat(e > np.percentile(e, 90) * .15, h)]
    f, P = welch(y, SR, nperseg=min(4096, len(y)))
    d = np.array([10 * np.log10(P[(f >= c / 1.27) & (f < c * 1.27)].mean() + 1e-15) for c in BANDS])
    g = np.clip((REF - (d - d[4:7].mean())) * .7, -4, 4)
    g[BANDS < 200] *= .5
    k = firwin2(2049, np.r_[0, BANDS, SR / 2] / (SR / 2), 10 ** (np.r_[g[0], g, g[-1]] / 20))
    o = fftconvolve(x, k)[1024:1024 + len(x)]
    on = np.abs(o) > .02
    o = o * (.1 / np.sqrt((o[on] ** 2).mean())) if on.any() else o
    wf.write(str(dst), SR, o.astype("float32"))
