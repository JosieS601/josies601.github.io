#!/usr/bin/env python3
"""《白川政经》老颜声音克隆 + 文稿配音（Fish Audio）。

子命令：
  prepare  把 samples/ 里的原始录音整理成干净的单声道 WAV，并检查时长
  clone    用整理好的样本在 Fish Audio 上建一个私有声音模型，记下 voice_id
  speak    用老颜的声音念一篇文稿，分段合成后拼成一个完整音频
  transcribe  用 Fish Audio 语音识别给样本生成逐字稿（克隆更准）
  status   查看当前声音模型的状态

可以同时存在多个老颜声音（比如不同语气的录音各克隆一个），
clone --only 样本名 --title 名字 创建，speak/status 用 --voice 名字 选择。

API Key 从环境变量 FISH_API_KEY 读取；在云端会话里由网络代理注入，
所以没有设置时会自动填一个占位值。
"""
from __future__ import annotations

import argparse
import difflib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import voice_quality as VQ
import voice_studio as VS

HERE = Path(__file__).resolve().parent
SAMPLES = HERE / "samples"
PREPARED = SAMPLES / "prepared"
OUTPUT = HERE / "output"
STATE_FILE = HERE / "voice_state.json"
PRON_FILE = HERE / "pronunciation.tsv"
PHONEME_FILE = PRON_FILE.with_name("phonemes.tsv")

VOICE_TITLE = "北京的意志-老颜-1226"  # 默认声音（频道主 2026-12-26 选定：样音先去回音再克隆，旧默认是 北京的意志-老颜-1225）
DEFAULT_MODEL = "s3-pro"
AUDIO_EXT = {".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".mp4", ".mov", ".webm"}


# 录音棚后期（频道主 2026-12-26 听过 A/B/C 选定 C）。数值是定稿，不要自行加重。
STUDIO_AF = ("highpass=f=70:p=2,equalizer=f=320:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=0.9:g=2,"
             "highshelf=f=6000:g=4.5,deesser=i=0.35:m=0.5:f=0.5,volume=6dB,"
             "acompressor=threshold=-20dB:ratio=2.2:attack=12:release=140:knee=6")


# ---------- 通用 ----------

def client():
    try:
        from fishaudio import FishAudio
    except ImportError:
        sys.exit("缺少 SDK：pip install fish-audio-sdk")
    # 云端会话里真实 key 由代理注入，这里给 SDK 一个占位值让它能启动
    key = os.environ.get("FISH_API_KEY") or "proxy-injected"
    return FishAudio(api_key=key)


def run(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"命令失败：{' '.join(cmd)}\n{r.stderr[-2000:]}")
    return r.stdout


def duration(path: Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nw=1:nk=1", str(path)])
    return float(out.strip() or 0)


def load_state() -> dict:
    return json.loads(STATE_FILE.read_text("utf-8")) if STATE_FILE.exists() else {}


def save_state(state: dict) -> None:
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), "utf-8")


# ---------- prepare ----------

def cmd_prepare(args) -> None:
    if not shutil.which("ffmpeg"):
        sys.exit("需要 ffmpeg")
    raw = sorted(p for p in SAMPLES.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXT)
    if not raw:
        sys.exit(f"samples/ 里没有音频。把老颜的录音放到 {SAMPLES} 再运行。")
    PREPARED.mkdir(exist_ok=True)
    total = 0.0
    for src in raw:
        dst = PREPARED / (src.stem + ".wav")
        # 单声道 44.1k，去掉首尾静音，响度统一到 -16 LUFS（口播常用）
        af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.2,"
              "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.2,areverse,"
              "highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11")
        run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "44100",
             "-af", af, str(dst)])
        d = duration(dst)
        total += d
        note = "  ⚠ 太短（<10 秒）" if d < 10 else ""
        print(f"  {src.name} → prepared/{dst.name}  {d:.1f} 秒{note}")
    print(f"合计 {total:.1f} 秒。", end="")
    if total < 30:
        print("建议至少 30 秒～1 分钟干净、无背景音乐、只有老颜一个人说话的录音。")
    elif total > 600:
        print("超过 10 分钟，克隆时只会用前面的几个文件，挑最干净的就够。")
    else:
        print("时长合适，可以运行 clone。")
    print("如果有对应的逐字稿，把它存成同名 .txt 放在 samples/ 里（例如 a.wav ↔ a.txt），克隆会更准。")


# ---------- transcribe ----------

def cmd_transcribe(args) -> None:
    files = sorted(PREPARED.glob("*.wav")) if PREPARED.exists() else []
    if not files:
        sys.exit("先运行 prepare。")
    fa = client()
    for f in files:
        t = SAMPLES / (f.stem + ".txt")
        if t.exists() and not args.force:
            print(f"  {t.name} 已存在，跳过（--force 重做）")
            continue
        r = fa.asr.transcribe(audio=f.read_bytes(), language="zh", include_timestamps=False)
        t.write_text(r.text.strip() + "\n", "utf-8")
        print(f"  {f.stem}: {r.text.strip()}")
    print("请核对逐字稿，有错字直接改对应的 .txt，再运行 clone。")


# ---------- clone ----------

def cmd_clone(args) -> None:
    files = sorted(PREPARED.glob("*.wav")) if PREPARED.exists() else []
    if args.only:
        files = [f for f in files if f.stem in args.only.split(",")]
    if not files:
        sys.exit("没有可用的样本：先运行 prepare，或检查 --only 的样本名。")
    voices, texts = [], []
    for f in files:
        voices.append(f.read_bytes())
        t = SAMPLES / (f.stem + ".txt")
        texts.append(t.read_text("utf-8").strip() if t.exists() else "")
    use_texts = all(texts)
    if any(texts) and not use_texts:
        print("⚠ 只有部分样本有逐字稿；为避免错位，这次不上传逐字稿。")

    fa = client()
    title = args.title or VOICE_TITLE
    voice = fa.voices.create(
        title=title,
        voices=voices,
        texts=texts if use_texts else None,
        description="《白川政经》长视频旁白用声音，仅供本频道使用",
        visibility="private",
        enhance_audio_quality=not args.no_enhance,
    )
    state = load_state()
    state.setdefault("voices", {})[title] = voice.id
    state.setdefault("default", title)
    save_state(state)
    print(f"已创建私有声音模型：{title}\nvoice_id = {voice.id}\n状态：{voice.state}")


def find_voice_id(fa, title: str | None = None) -> str:
    state = load_state()
    # 频道主 2026-12-27：以前的样音声音一律不用。只认 VOICE_TITLE，不看本机旧记录里的 default
    title = title or VOICE_TITLE
    if title != VOICE_TITLE:
        sys.exit(f"声音“{title}”是以前的样音，频道主不让再用。去掉 --voice，默认就是“{VOICE_TITLE}”。")
    vid = state.get("voices", {}).get(title)
    if vid:
        return vid
    # 容器重建后 voice_state.json 可能丢了：按标题在自己的模型里找回来
    page = fa.voices.list(self_only=True, title=title, page_size=20)
    items = [v for v in (getattr(page, "items", None) or []) if v.title == title]
    if not items:
        sys.exit(f"找不到声音模型“{title}”，先运行 prepare 和 clone。")
    vid = items[0].id
    state.setdefault("voices", {})[title] = vid
    state["default"] = title
    save_state(state)
    return vid


def cmd_status(args) -> None:
    fa = client()
    vid = find_voice_id(fa, args.voice)
    v = fa.voices.get(vid)
    print(f"{v.title}  id={v.id}  状态={v.state}  可见性={v.visibility}  语言={v.languages}")


# ---------- speak ----------

def clean_script(raw: str) -> str:
    """去掉 Markdown 记号、方括号里的导演备注，保留正文。"""
    lines = []
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith(("<!--", "---", "```")):
            lines.append("")
            continue
        s = re.sub(r"^#{1,6}\s*", "", s)           # 标题
        s = re.sub(r"^[-*>]\s+", "", s)             # 列表/引用
        s = re.sub(r"[【\[]([^】\]]*)[】\]]", "", s)  # 【画面：…】 [B-roll] 之类的备注
        s = re.sub(r"[*_`]", "", s)
        lines.append(s)
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def load_phonemes() -> list[tuple[str, str]]:
    """phonemes.tsv：词 -> 拼音/IPA，长词排前面。"""
    if not PHONEME_FILE.exists():
        return []
    rules = [tuple(l.split("\t", 1)) for l in PHONEME_FILE.read_text("utf-8").splitlines()
             if "\t" in l and not l.startswith("#")]
    return sorted(((w.strip(), r.strip()) for w, r in rules), key=lambda x: -len(x[0]))


def _tag(ph: str) -> str:
    return f"<|phoneme_start|>{ph}<|phoneme_end|>"


def apply_phonemes(text: str, model: str = "s3-pro") -> str:
    """给多音字和英文缩写加音标标记。每个位置只匹配一条（最长的那条）。"""
    rules = load_phonemes()
    lookup, pats = {}, []
    for w, r in rules:
        ipa = r.startswith("/")
        if ipa and model != "s3-pro":  # 其他模型不认 IPA
            continue
        if not ipa and not r.startswith("=") and len(r.split()) != len(w):
            sys.exit(f"phonemes.tsv：「{w}」有 {len(w)} 个字，但写了 {len(r.split())} 个读音")
        lookup[w] = r
        pats.append(rf"(?<![A-Za-z]){re.escape(w)}(?![A-Za-z])" if ipa else re.escape(w))
    if not pats:
        return text

    def sub(m):
        w = m.group(0)
        r = lookup[w]
        if r.startswith("/"):
            return _tag(r[1:])
        if r.startswith("="):  # 直接换成同音字：拼音标记不管用时才用
            return r[1:]
        return "".join(c if p == "-" else _tag(p) for c, p in zip(w, r.split()))

    return re.sub("|".join(pats), sub, text)


def apply_pronunciation(text: str, model: str = "s3-pro") -> str:
    """先换 pronunciation.tsv（数字、年份等整段替换），再按 phonemes.tsv 标读音。"""
    if PRON_FILE.exists():
        for line in PRON_FILE.read_text("utf-8").splitlines():
            if not line.strip() or line.startswith("#") or "\t" not in line:
                continue
            src, dst = line.split("\t", 1)
            text = text.replace(src, dst)
    return apply_phonemes(text, model) if model else text


# 频道主 2026-12-25 定的语气：有起伏，但不要戏剧腔
STYLE = "语速稍快，节奏紧凑，沉稳自然，有起伏但不夸张，像跟懂行的朋友分析局势"


# 容易读错的多音字：合成前把出现的位置列出来，人工确认后再配音（结果写进 polyphone_report.txt）。
POLYPHONES = "调重行长还曾处降朝薄单解仇区查任乐会弹系角说率藏度传难相将便省数种"


def polyphone_report(text: str) -> str:
    out = []
    for i, ch in enumerate(text):
        if ch in POLYPHONES:
            ctx = text[max(0, i - 8): i + 9].replace("\n", " ")
            out.append(f"{ch}\t…{ctx}…")
    return "\n".join(out)


def split_chunks(text: str, limit: int) -> list[str]:
    """按段落、再按句号切块，每块不超过 limit 字，保证不在句子中间断开。"""
    chunks: list[str] = []
    for para in [p.strip() for p in text.split("\n\n") if p.strip()]:
        para = para.replace("\n", "")
        sentences = re.findall(r"[^。！？!?；;]+[。！？!?；;”」』]*", para) or [para]
        buf = ""
        for s in sentences:
            if len(buf) + len(s) > limit and buf:
                chunks.append(buf)
                buf = ""
            while len(s) > limit:  # 超长单句：退而按逗号切
                cut = max(s.rfind("，", 0, limit), s.rfind(",", 0, limit))
                cut = cut + 1 if cut > 0 else limit
                chunks.append(s[:cut])
                s = s[cut:]
            buf += s
        if buf:
            chunks.append(buf)
    return chunks


PAUSE_RE = re.compile(r"<#\s*([0-9]*\.?[0-9]+)\s*#>")


def build_plan(text: str, limit: int, gap: float) -> list[tuple[str, float]]:
    """把文稿变成 [(要念的文字, 念完后停顿秒数)]。

    支持 MiniMax 的停顿写法 <#0.8#>：标记处插入精确的 0.8 秒静音。
    没有标记的地方（长段落内部切开的位置、空行分段处）用默认 gap。
    """
    plan: list[tuple[str, float]] = []
    pieces = PAUSE_RE.split(text)  # 文字, 秒数, 文字, 秒数, ..., 文字
    for idx in range(0, len(pieces), 2):
        seg = pieces[idx]
        pause = float(pieces[idx + 1]) if idx + 1 < len(pieces) else 0.0
        seg_chunks = split_chunks(seg, limit)
        if not seg_chunks:
            if plan and pause:  # 连续两个标记：停顿累加
                plan[-1] = (plan[-1][0], plan[-1][1] + pause)
            continue
        for c in seg_chunks[:-1]:
            plan.append((c, gap))
        plan.append((seg_chunks[-1], pause if idx + 1 < len(pieces) else gap))
    if plan and PAUSE_RE.search(text) is None:
        plan[-1] = (plan[-1][0], 0.0)
    return plan


def cmd_speak(args) -> None:
    script = Path(args.script).resolve()
    if not script.exists():
        sys.exit(f"找不到文稿：{script}")
    text = apply_pronunciation(clean_script(script.read_text("utf-8")), "")  # 音标在合成时才加，免得影响切段
    rep_dir = OUTPUT / (args.name or script.stem)
    try:
        rep_dir.mkdir(parents=True, exist_ok=True)
        (rep_dir / "polyphone_report.txt").write_text(polyphone_report(text), "utf-8")
        print(f"多音字清单：{rep_dir / 'polyphone_report.txt'}（配音前逐条看，读错的加进 phonemes.tsv）")
    except Exception as e:  # 清单只是提示，不影响配音
        print("多音字清单没写成：", e)
    plan = build_plan(text, args.chunk, args.gap)  # [(文字, 之后停顿秒数)]
    if not plan:
        sys.exit("文稿是空的。")
    chunks = [c for c, _ in plan]

    from fishaudio.types import Prosody, TTSConfig

    fa = client()
    vid = find_voice_id(fa, args.voice)
    name = args.name or script.stem
    work = OUTPUT / name
    parts = work / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    (work / "chunks.txt").write_text(
        "\n".join(f"{i+1:03d}\t停{pause:.2f}s\t{c}" for i, (c, pause) in enumerate(plan)), "utf-8")

    # 文稿改过之后，编号相同但文字不同的段要重做
    manifest_file = work / "manifest.json"
    manifest = json.loads(manifest_file.read_text("utf-8")) if manifest_file.exists() else {}

    config = TTSConfig(
        format="wav",
        sample_rate=44100,
        normalize=True,
        latency="normal",
        prosody=Prosody(speed=args.speed, volume=0.0),
        temperature=args.temperature,
        top_p=args.top_p,
    )
    total_chars = sum(len(c) for c in chunks)
    print(f"文稿 {total_chars} 字，分成 {len(chunks)} 段，声音 {args.voice or '默认'}，模型 {args.model}，语速 {args.speed}")

    only = set(int(x) for x in args.redo.split(",")) if args.redo else set()
    says = [(f"[{args.style}] " if args.style else "") + apply_phonemes(c, args.model) for c in chunks]
    todo = [i for i in range(1, len(chunks) + 1)
            if i in only or manifest.get(f"{i:03d}") != says[i - 1] or not (parts / f"{i:03d}.wav").exists()]
    from pypinyin import lazy_pinyin  # 按读音比，听写写成同音字不算错
    only_cn = lambda t: lazy_pinyin(re.sub(r"[^\u4e00-\u9fff]", "", t))
    for i in only:  # 指定重做的段：旧的几遍不再参选
        for p in parts.glob(f"{i:03d}_t*"):
            p.unlink()

    def one(job):
        i, k = job
        tp = parts / f"{i:03d}_t{k}.wav"
        tag = tp.with_suffix(".json")  # 记下文字和听写误差，中断后可以接着做
        if tp.exists() and tag.exists():
            old = json.loads(tag.read_text("utf-8"))
            if old["say"] == says[i - 1] and "heard" in old:
                return i, tp, old["bad"]
        for attempt in range(4):
            try:
                data = fa.tts.convert(text=says[i - 1], reference_id=vid, config=config, model=args.model)
                heard = fa.asr.transcribe(audio=data, language="zh", include_timestamps=False).text
                bad = 1 - difflib.SequenceMatcher(None, only_cn(chunks[i - 1]), only_cn(heard), autojunk=False).ratio()
                tp.write_bytes(data)
                tag.write_text(json.dumps({"say": says[i - 1], "bad": bad, "heard": heard}, ensure_ascii=False), "utf-8")
                return i, tp, bad
            except Exception as e:  # 网络或限流：退避重试
                if attempt == 3:
                    raise RuntimeError(f"第 {i} 段失败：{e}\n已完成的会保留，重跑同一条命令会接着做。")
                time.sleep(2 ** (attempt + 1))

    # 每段生成几遍，用听感评分挑最好的；最好的一遍仍不达标，就再生成一轮
    cand: dict[int, list] = {i: [] for i in todo}
    todo_now, best = list(todo), {}
    for rnd in range(2):
        if not todo_now:
            break
        jobs = [(i, k) for i in todo_now for k in range(rnd * args.takes + 1, (rnd + 1) * args.takes + 1)]
        print(f"第 {rnd + 1} 轮：{len(todo_now)} 段 × {args.takes} 遍")
        with ThreadPoolExecutor(5) as ex:
            got = list(ex.map(one, jobs))
        sc = VS.score_many([p for _, p, _ in got])
        for i, p, bad in got:
            cand[i].append((p, bad, *sc[str(p)]))
        pitch = sorted(c[4] for v in cand.values() for c in v)[len(got) // 2]
        for i in todo_now:
            low = min(c[1] for c in cand[i])
            # 听感平均分 + 最差的 3 秒 - 音高偏离全片太多的扣分（免得前后像两个人）
            best[i] = max((c for c in cand[i] if c[1] <= low + .01),
                          key=lambda c: c[2] + .6 * c[3] - .05 * abs(12 * math.log2(c[4] / pitch)))
        todo_now = [i for i in todo_now if best[i][2] < 3.9 or best[i][3] < 3.6 or best[i][1] > .05]
    if best:
        print("修复嗓音里的沙沙声和房间声…")
        VS.restore_many([(b[0], parts / f"{i:03d}.wav") for i, b in best.items()])
        for i, b in sorted(best.items()):
            manifest[f"{i:03d}"] = says[i - 1]
            print(f"  [{i:03d}] 听感 {b[2]:.2f}（最差 {b[3]:.2f}）" + ("  ⚠ 听写对不上，请核对" if b[1] > .05 else "") + f"  {chunks[i - 1][:20]}…")
        manifest_file.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), "utf-8")

    # 每段去掉首尾静音，再按计划插入精确的停顿，拼接后统一响度
    trim = ("silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,"
            "areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,areverse")
    times, clock = [], 0.0
    lst = work / "concat.txt"
    silences: dict[str, Path] = {}
    with lst.open("w", encoding="utf-8") as f:
        for i, (_, pause) in enumerate(plan, 1):
            p = parts / f"{i:03d}.wav"
            n = p.with_suffix(".n.wav")
            run(["ffmpeg", "-y", "-v", "error", "-i", str(p), "-ac", "1", "-ar", "44100",
                 "-af", trim, str(n)])
            VQ.match_file(n, n)  # 每段音色和音量对齐到频道主认可的标准
            q = n.with_suffix(".q.wav")  # 统一成和静音文件一样的格式，否则拼接时停顿会变成一半长
            run(["ffmpeg", "-y", "-v", "error", "-i", str(n), "-ac", "1", "-ar", "44100", "-c:a", "pcm_s16le", str(q)])
            q.replace(n)
            f.write(f"file '{n}'\n")
            dn = duration(n)
            times.append([round(clock, 3), round(clock + dn, 3), chunks[i - 1]])  # 每段在成品里的起止秒数，剪辑对时用
            clock += dn + pause
            if pause > 0:
                k = f"{pause:.2f}"
                if k not in silences:
                    silences[k] = work / f"sil_{k}.wav"
                    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                         "anullsrc=r=44100:cl=mono", "-t", k, "-c:a", "pcm_s16le", str(silences[k])])
                f.write(f"file '{silences[k]}'\n")
    (work / "段落时间.json").write_text(json.dumps(times, ensure_ascii=False, indent=0), "utf-8")
    base = Path(name).name
    final_wav = work / (f"{base}.wav" if args.wav_only else f"{base}_老颜.wav")
    # 录音棚后期 + 调音量 + 限峰值。不要用动态 loudnorm。
    probe = subprocess.run(["ffmpeg", "-hide_banner", "-f", "concat", "-safe", "0", "-i", str(lst),
                            "-af", f"{STUDIO_AF},ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    gain = -16.7 - float(re.findall(r"I:\s+(-[\d.]+)", probe)[-1])
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
         "-af", f"{STUDIO_AF},volume={gain}dB,aresample=192000,"
                "alimiter=limit=0.84:attack=5:release=80:level=0,aresample=48000",
         "-c:a", "pcm_s16le", str(final_wav)])
    if abs(duration(final_wav) - times[-1][1]) > .5:
        print(f"⚠ 成品 {duration(final_wav):.1f} 秒，应该是 {times[-1][1]:.1f} 秒，拼接有问题，先别用")
    final_mp3 = final_wav.with_suffix(".mp3")
    if not args.wav_only:
        run(["ffmpeg", "-y", "-v", "error", "-i", str(final_wav), "-b:a", "192k", str(final_mp3)])
    for p in list(parts.glob("*.n.wav")) + list(silences.values()):
        p.unlink()
    chk = VS.call("check", final_wav)  # 成片复查：每 4 秒一个分数
    (work / "音质报告.json").write_text(json.dumps(chk, ensure_ascii=False, indent=1), "utf-8")
    print(f"成片听感：平均 {chk['平均']}，最低 {chk['最低']}；偏低的位置（秒, 分）：{chk['偏低'] or '没有'}")
    print(f"\n完成：{final_wav}" + ("" if args.wav_only else f"\n      {final_mp3}") + f"\n总时长 {duration(final_wav)/60:.1f} 分钟")
    print(f"某段念得不好：查 {work/'chunks.txt'} 里的编号，然后加 --redo 3,7 重新合成那几段。")


# ---------- main ----------

def main() -> None:
    ap = argparse.ArgumentParser(description="《白川政经》老颜声音克隆与配音")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("prepare", help="整理 samples/ 里的录音")

    c = sub.add_parser("clone", help="在 Fish Audio 上创建老颜的私有声音模型")
    c.add_argument("--title", help=f"模型名，默认 {VOICE_TITLE}")
    c.add_argument("--no-enhance", action="store_true", help="不让服务端做音质增强")
    c.add_argument("--only", help="只用这些样本（文件名不带扩展名，逗号分隔）")

    tr = sub.add_parser("transcribe", help="给样本生成逐字稿")
    tr.add_argument("--force", action="store_true")

    st = sub.add_parser("status", help="查看声音模型状态")
    st.add_argument("--voice", help="声音模型名，默认用第一个克隆的")

    s = sub.add_parser("speak", help="用老颜的声音念文稿")
    s.add_argument("script", help="文稿路径（.txt 或 .md）")
    s.add_argument("--name", help="输出文件夹名，默认用文稿文件名")
    s.add_argument("--voice", help="声音模型名，默认用第一个克隆的")
    s.add_argument("--model", default=DEFAULT_MODEL, choices=["s3-pro"], help="只用 s3-pro。s2.1-pro 是旧一代，频道主 2026-12-31 听过后禁用")
    s.add_argument("--style", default=STYLE, help="语气指示，写进方括号交给模型；空字符串表示不加")
    s.add_argument("--speed", type=float, default=1.0, help="保持 1.0：改这个参数会拉伸声音、伤音质；快慢用 --style 的文字来调")
    s.add_argument("--chunk", type=int, default=70, help="每段最多字数，默认 70（短一点才好逐句挑；长段落后半截容易变糊）")
    s.add_argument("--gap", type=float, default=0.35, help="段间停顿秒数")
    s.add_argument("--temperature", type=float, default=0.7)
    s.add_argument("--top-p", dest="top_p", type=float, default=0.7)
    s.add_argument("--takes", type=int, default=5, help="每段生成几遍，自动挑音质最好的一遍（费用按遍数算）")
    s.add_argument("--redo", help="只重做这些段，例如 3,7,12")
    s.add_argument("--wav-only", action="store_true", help="只出 WAV，文件名就是 --name，不加“_老颜”")

    args = ap.parse_args()
    {"prepare": cmd_prepare, "clone": cmd_clone, "transcribe": cmd_transcribe, "status": cmd_status, "speak": cmd_speak}[args.cmd](args)


if __name__ == "__main__":
    main()
