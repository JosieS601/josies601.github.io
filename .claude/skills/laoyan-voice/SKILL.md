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

已有声音：`白川政经-老颜-1120`（51 秒录音，第 11 期之前的默认声音）、`白川政经-老颜-minimax`（13 秒录音，备用）。

voice_state.json 丢了（容器重建）也没关系：脚本会按标题在账号里找回模型，不要重复 clone。

## 念文稿

```
python3 baichuan-zhengjing/voice/laoyan_voice.py speak <文稿.txt|.md> [--style 语气指示]
```

- 支持 MiniMax 的停顿写法 `<#0.8#>`：在标记处插入精确的 0.8 秒静音（每段首尾的静音会先裁掉，所以停顿就是标记写的秒数）。用户的文稿通常带这种标记，原样保留即可。
- 文稿存到 `baichuan-zhengjing/scripts/<名字>.txt`（该目录已被 gitignore，发布前不进公开仓库）。
- 会自动去掉 Markdown 记号和 `【画面：…】`、`[B-roll]` 这类方括号备注，只念正文。
- 按句子切成每段 ≤70 字分别合成，段间 0.35 秒停顿，再拼接，只调音量到约 -17 LUFS。
- 输出：`baichuan-zhengjing/voice/output/<文稿名>/<文稿名>_老颜.wav` 和 `.mp3`；分段编号在 `chunks.txt`。
- 中途断了重跑同一条命令，已完成的段会跳过。
- 某几段念得不好：`--redo 3,7` 只重做那几段。
- 多音字、缩写、数字读错：加到 `baichuan-zhengjing/voice/phonemes.tsv`（词<TAB>拼音声调或英文 IPA），再 `--redo` 对应段。

做完先用 Fish Audio 语音识别把成品反听一遍，和原稿逐字对比，再用 SendUserFile 把 MP3（试听）和 WAV（剪辑用）发给用户。

## 价格（2026-12-02 实测）

按 UTF-8 字节计费，15 美元 / 100 万字节。一个汉字 3 字节，数字和英文 1 字节，停顿标记不计费。约等于每 1000 个汉字 0.045 美元。一期 ~1077 字的开场实扣 0.046725 美元。扣费会延迟几十秒才出现在余额里。

## 隐私（重要）

这个仓库 `josies601.github.io` 是**公开的** GitHub Pages 网站。`baichuan-zhengjing/voice/.gitignore` 已排除所有音频、`samples/`、`output/` 和 `voice_state.json`。提交前必须 `git status` 确认没有任何音频文件被加入。老颜的声音模型保持 `private`，不要改成 public/unlist。克隆和使用老颜的声音应当得到老颜本人同意。

## 人声质量流程（2026-12-27，频道主要求每期都必须是录音棚水准，优先级最高）

`speak` 已经自动做完下面每一步，不要跳过，也不要自己另写一套：

1. 每段不超过 70 字，各生成 5 遍。长段落念到后半截容易变糊，短句才好逐句挑。
2. 听写核对，按读音比，念错的不要。
3. `voice_studio.py` 用 DistillMOS 给每 3 秒打听感分，挑平均高、没有突然变差、音高和全片接近的一遍。
4. 最好的一遍仍不达标（平均低于 3.9，或最差 3 秒低于 3.6），自动再生成 5 遍。
5. Sidon 修复嗓音里的沙沙声和房间声，再对齐音色，加 C 版后期。
6. 成片每 4 秒复查一次，写进 `音质报告.json`。有低于 3.8 的位置，就查 `chunks.txt` 的编号用 `--redo` 重做，直到没有；反复做不上去的，告诉频道主是哪一句。

第一次用会自动装环境、下模型（约 1.5GB，放在 `~/.cache/laoyan-studio`），需要 `uv` 和 `pip install pypinyin`。模型都在本机跑，不收费。
没有清脆辅音的句子（例如“外面的筹码越堆越高”）天然会低 0.5 分左右，只在同一句的几遍之间比较。分数只能抓明显的问题，最后仍以频道主的耳朵为准。

试过但没采用（2026-12-27）：用修复过的样音重新克隆，分数更高，但声音没那么像老颜。

## 频道主定的配音规则（2026-12-26 更新，优先于下面的旧规则）

- **默认声音**：`北京的意志-老颜-1226`（样音先去掉房间回音再克隆；样音在私有仓库 `素材库/配音样音/`）（频道已改名「北京的意志」）。模型 `s3-pro`。
- **语速参数保持 1.0**：改这个参数会拉伸声音，嗓音变毛糙，连 1.05 都会。快慢用 `--style` 的文字调。目标约每秒 4.8–4.9 个字。
- **语气**：默认 `STYLE`，有起伏但不要戏剧腔。关键词可用 `<emphasis>词</emphasis>`，一句最多一处。
- **后期**：用脚本里的 `STUDIO_AF`（轻均衡、去齿音、轻压缩，频道主 2026-12-26 听过三版选定的 C），再调音量、限峰值。不要加重，不要用动态 loudnorm。
- **读音**：多音字和英文缩写写进 `phonemes.tsv`，长词优先。不要再用同音字替换（“调到→掉到”曾把“下调到”也改错）。
- **“上将”的“将”必须读第四声**（频道主说过很多遍）：拼音标记不管用，已在 `phonemes.tsv` 用 `=上酱军衔` 这种写法直接换同音字。其他字标了拼音仍读错的，也这样换。每期配完要量这类字的音高：第四声应明显下降（例如 140→80 Hz），平着走就是读错了，重做。
- 语音识别听不出声调。改过读音的字要看音高走向，或请频道主听。

## 旧规则（2026-12-11，第 10 期用，仅供参考）

- **语速 0.95**（脚本默认值已改）。第 9 期用 1.0，频道主觉得偏快。
- **多音字**：每次配音会在输出文件夹生成 `polyphone_report.txt`，列出所有常见多音字和上下文。配音前逐条看，AI 可能读错的加进 `pronunciation.tsv`（用同音字替换，例如“调到”→“掉到”）。配完再抽听这些位置。
- **音质**：老颜的克隆声音发闷（4 kHz 以上比中频低近 20 dB）。成片前要做降噪 + 均衡（方案 B/C 等频道主选定后写在这里）。根本办法是让老颜在安静房间重录 1–3 分钟 WAV 样音再克隆。
