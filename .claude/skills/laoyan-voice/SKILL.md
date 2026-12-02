---
name: laoyan-voice
description: 《白川政经》长视频项目的配音技能：用 Fish Audio 克隆老颜的声音，再用老颜的声音念文稿，输出完整的 WAV/MP3 旁白。用户说“老颜的声音”“克隆老颜”“用老颜念”“配音”“念文稿”“生成旁白”“白川政经配音”，或者把老颜的录音、白川政经的文稿放进来时使用。替代原来的 MiniMax 配音。不用于 Tiny History（History-shorts）项目。
---

# 老颜声音克隆 + 文稿配音（《白川政经》）

工具脚本：`baichuan-zhengjing/voice/laoyan_voice.py`（Fish Audio 官方 Python SDK `fish-audio-sdk`）。
这只属于《白川政经》，不要用到 Tiny History / History-shorts。

## 前提检查（每次开始先做）

1. `python3 -c "import fishaudio"`，失败就 `pip install fish-audio-sdk`。
2. `which ffmpeg ffprobe`。
3. API Key：在云端会话里 Fish Audio 的 key 存在环境的网络密钥里（host `api.fish.audio`），由代理注入，脚本会自己填占位值，不需要 `FISH_API_KEY`。如果请求被拒（403 / `no rule allows host` / 401），用 `request_credential` 向用户要 `api.fish.audio` 的 key，绝不要让用户把 key 贴进聊天。在本地电脑上则 `export FISH_API_KEY=...`。

## 第一次：克隆老颜的声音

1. 把用户给的老颜录音放进 `baichuan-zhengjing/voice/samples/`。理想样本：总共 30 秒～3 分钟，只有老颜一个人，无背景音乐、无回声，正常口播语气（最好就是他讲政经的那种语气）。有逐字稿就存成同名 `.txt`。
2. `python3 baichuan-zhengjing/voice/laoyan_voice.py prepare`，再跑 `transcribe` 生成逐字稿 —— 转成单声道 44.1k、去首尾静音、统一响度，并报时长。时长不够就告诉用户再要素材，不要硬克隆。
3. `python3 baichuan-zhengjing/voice/laoyan_voice.py clone` —— 在 Fish Audio 建私有（private）模型“白川政经-老颜”，voice_id 写进 `voice_state.json`。
4. 先用一小段（3～5 句）试念，把结果发给用户听，确认像老颜再念整篇。

可以并存多个老颜声音（不同语气各克隆一个）：`clone --only <样本名> --title <名字>`，`speak/status --voice <名字>` 选择；不写 `--voice` 用第一个克隆的。`transcribe` 用 Fish Audio 语音识别给样本生成逐字稿，克隆前先跑它。

已有声音：`白川政经-老颜-1120`（51 秒录音）、`白川政经-老颜-minimax`（13 秒录音）。

voice_state.json 丢了（容器重建）也没关系：脚本会按标题在账号里找回模型，不要重复 clone。

## 念文稿

```
python3 baichuan-zhengjing/voice/laoyan_voice.py speak <文稿.txt|.md> [--speed 1.0] [--model s2.1-pro]
```

- 会自动去掉 Markdown 记号和 `【画面：…】`、`[B-roll]` 这类方括号备注，只念正文。
- 按句子切成每段 ≤300 字分别合成，段间 0.35 秒停顿，再拼接并统一到 -16 LUFS。
- 输出：`baichuan-zhengjing/voice/output/<文稿名>/<文稿名>_老颜.wav` 和 `.mp3`；分段编号在 `chunks.txt`。
- 中途断了重跑同一条命令，已完成的段会跳过。
- 某几段念得不好：`--redo 3,7` 只重做那几段。
- 多音字、缩写、数字读错：加到 `baichuan-zhengjing/voice/pronunciation.tsv`（原文<TAB>念法），再 `--redo` 对应段。

做完用 SendUserFile 把 MP3 发给用户。

## 隐私（重要）

这个仓库 `josies601.github.io` 是**公开的** GitHub Pages 网站。`baichuan-zhengjing/voice/.gitignore` 已排除所有音频、`samples/`、`output/` 和 `voice_state.json`。提交前必须 `git status` 确认没有任何音频文件被加入。老颜的声音模型保持 `private`，不要改成 public/unlist。克隆和使用老颜的声音应当得到老颜本人同意。
