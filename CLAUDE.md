# 项目说明（给 Claude）

这个仓库目前放着两类东西：
- 根目录的 Tiny History 网站页面（index.html 等，公开的 GitHub Pages）。
- `baichuan-zhengjing/`：长视频频道《白川政经》的制作工具（配音、封面）。它和 Tiny History / History-shorts 是不同的项目。

## 《白川政经》工作规则（用户要求，长期有效）

1. **拿到新一期定稿文案后，第一件事是起标题、做缩略图**（标题和封面决定观众点不点进来），然后才是配音和其他制作。先读 `baichuan-zhengjing/thumbnails/STYLE_GUIDE.md`，从 6 类封面版式里**选 2 类最合适的**，说明理由，各做一版给用户对比。
2. **交给 OpenAI 生图之前，先自己想一轮**：构图、配色是否和整张图协调（例如换了国旗后，标题框和高亮色要跟着换）、标题字数和排版是否放得下、哪些元素该由模型画、哪些该由我后期合成。想清楚再写提示词。
3. 封面风格：复刻用户给的参考博主封面（Deep State 九宫格、Century of Coups 拼贴、JFK 档案等），只换配色和人物；主角彩色、配角黑白；主角用用户提供的照片，没有照片的位置放空白剪影。
4. 标题由我用字体文件排版，不让 OpenAI 画字；字必须干净，字里不能有噪点或做旧纹理。第 8 期定稿用思源黑体 Black 加粗描边；三极字海宋 GBK（用户的字体）是备选。
5. 暂时不加“白川政经”红底白字频道标，等主图风格定下来再单独设计。
6. 调试阶段出图用最小尺寸 1280x720（模型下限）；定稿用 `thumbnails/finish/` 轻降噪（保留质感）并输出 2160P。
7. 默认配音：Fish Audio 声音“白川政经-老颜-1120”，只出 WAV。

工具：`.claude/skills/laoyan-voice/`（配音）、`baichuan-zhengjing/thumbnails/`（封面：`STYLE_GUIDE.md` 风格库与流程，`openai_gen.py` 生图，`finish/title.js` 排标题，`finish/finish.py` 降噪+2160P）。
音频、照片、字体文件、文稿都不进公开仓库（已 gitignore）。
