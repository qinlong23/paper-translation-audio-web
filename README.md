# 文献双语听读 · Bilingual Paper Read-Along

把英文科研文献做成可离线打开的听读页：每句英文下方显示对应中文，只朗读英文。点击中英文跳转，阅读时自动高亮，支持章节、进度及倍速。

## 快速开始

1. **准备句对。** 参照 [合成示例](sample.json) 和 [格式约定](translation.md)。用你信任的本机工具提取正文并校对译文。此仓库不含 PDF 识别、OCR 或机器翻译模型。
2. **在仓库根目录运行。** Python 3.10+；如本机有 Windows SAPI 英文语音和支持运行脚本的 PowerShell，或已安装 eSpeak NG/eSpeak：
    
   ```shell
   python readalong.py build sample.json output --title "文献双语听读示例"
   python readalong.py check output
   ```

   Windows 默认用英语（美国）SAPI；其他平台需安装可执行的 `espeak-ng` 或 `espeak`。可用 `--tts espeak` 显式选择后者。默认生成 WAV；用 `--mp3` 改为 MP3（另需本机 FFmpeg，或加 `--ffmpeg` 指定已安装路径）。不会下载程序或更改系统执行策略。
3. **打开结果。** 直接用浏览器打开 `output/ReadAlong.html`，不需要服务器、账户或网络。音频嵌在网页里，也可单独使用。请对照原稿核验译文及朗读；检查脚本只验证文件、句对顺序和时间轴，不判定译文是否正确。

### 已有录音或仅修订译文

在句对 JSON 内保存真实测得的 `start`、`end`。WAV 导入只需 Python；MP3 导入另需 FFprobe（可用 `--ffprobe` 指定已安装路径）。必须由你确认导入音频说的内容与句对一致。

```shell
python readalong.py build timed-rows.json output-1 --audio english.wav --title "我的英文文献"
python readalong.py build revised-rows.json output-2 --reuse output-1 --title "中文校订版"
```

修订译文时，将句对 JSON 复制到原输出目录以外，不改英文内容、口播、行序和原音轨。输入、音频和输出默认只存本机。较长文档建议按章拆分；工具将拒绝超过 250 MiB 的音频。

### 在 Codex 中使用

按照 [Codex 官方技能文档](https://learn.chatgpt.com/docs/build-skills)，把包含 `SKILL.md` 的整个文件夹放到用户目录 `$HOME/.agents/skills/paper-translation-audio-web`，或工作仓库中的 `.agents/skills/paper-translation-audio-web`。技能可用后在会话中调用 `$paper-translation-audio-web`。不安装技能，也能独立运行脚本。

### 自检

```shell
python smoke.py
python smoke.py --tts
```

第一个命令用程序生成的合成音调检验装配和复用，不测试朗读真实性；第二个还会调用此机的本地英语语音。均在临时目录运行，不使用真实文献。

## English

Create a self-contained offline page with English sentences, reviewed Chinese translations, and synchronized English-only narration. Click either line to seek to the segment. Chapter navigation and playback speed are built in.

- Start with the [synthetic example](sample.json); see the [row schema](translation.md). This toolkit **does not extract or machine-translate documents**. A skill-compatible agent can prepare and review the bilingual records with separately authorized tools.
- Run the quick-start commands above from the repository root. Python 3.10+ handles WAV import and page assembly without Python packages. New English speech optionally uses a Windows desktop SAPI voice with PowerShell or an installed eSpeak NG/eSpeak executable. Use “`--mp3`” with local FFmpeg for MP3 output. Importing an existing MP3 also needs local FFprobe. The importer needs measured timestamps and cannot check what was said.
- Open `ReadAlong.html` from the output folder in a browser. No server is required. The reader contains its audio, and the standalone audio and JSON are also kept. To correct only the translations, edit a copy of the records and use `--reuse`; the prior English track and timing are preserved.
- To use as a Codex skill, copy the containing folder into `$HOME/.agents/skills/paper-translation-audio-web` or `.agents/skills/paper-translation-audio-web` in your working repository, per the [official skill documentation](https://learn.chatgpt.com/docs/build-skills). Invoke `$paper-translation-audio-web` once discovered. The scripts also run on their own.
- Run `python smoke.py` for a dependency-free synthetic test; `--tts` additionally exercises the local voice. Please do not submit sensitive documents, recordings, or paths with issue reports.

[MIT license](LICENSE) applies to the repository materials, not to documents or recordings processed with the toolkit. Local executables and installed voices are not redistributed here and keep their own terms.
