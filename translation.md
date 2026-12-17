# 文本提取、译文核对与句对数据 / Extraction, fidelity, and input format

## 提取与校对

1. 比照原稿核对标题和所有纳入的章节。按作者的分栏顺序阅读，合并跨页段落与纯排版断词，不改变合法连字符、符号或指数。正文 “Fig. 3 shows ...” 不是图注。不能提取的图表、公式或图形文字以原件对照，按需披露遗漏。
2. 按阅读顺序拆为短句，保护缩写、节号、小数、范围和化学式。特殊发音用 `spoken` 单列；不改原文，不把译注放进朗读。
3. 逐句比对英中内容：量级、单位、否定、比较对象、程度词及置信水平。不要把“可能”译成“证实”。第一次有用时保留术语缩写。发现原文错误或歧义，在 `note` 中标注，不悄悄改原文。
4. 术语按上下文判断，例如 Bayesian inference＝贝叶斯推断、prior/posterior distribution＝先验/后验分布、credible interval＝可信区间、confidence interval＝置信区间、reaction order＝反应级数。区分这些术语，不用单一习惯替代论文本身的定义。

Inspect the actual source layout and keep scope explicit. Preserve quantities, signs, units, caveats, terms, and figures or notes requested in scope. Record ambiguous text in a separate note without silently rewriting the source. Use English speech text for formulae and abbreviations when their literal rendering would be ambiguous.

## JSON format

UTF-8 array in reading order. [示例 / Synthetic example](sample.json).

| 字段 / Field | 含义 / Meaning |
| --- | --- |
| `en` | 英文单元原文 / English source text, required |
| `zh` | 已核对的中文译文 / Reviewed Chinese translation, required |
| `kind` | `H` 章或节标题 / heading; `p` 正文 / prose (default); `F` 公式 / formula |
| `spoken` | 单独的英文口播；公式必需，其他可选 / English speech text, required for formulae |
| `page` | 可选原文 PDF 页序，正整数 / Optional 1-based source PDF page index |
| `note` | 可选译注，不朗读 / Optional commentary, not narrated |
| `start`, `end` | 语音起止秒数（允许小数）；在导入音轨时必需，由本机合成时生成 / Audio times in seconds, required for imported audio; generated for TTS |

只改译文时，在旧成品目录以外编辑一份句对 JSON。保持英语原文、`spoken`、`kind` 和行顺序固定。`--reuse` 继承旧时间轴，旧成品哈希不变。只有已由实际录音确定的时间戳才可以用于 `--audio`；不要按字数估算或假称匹配。

For a translation-only correction, edit a copy of the rows file, not the verified bundle. Reuse keeps the original English text, order, spoken text, audio bytes, and timings. Imported audio must have timestamps measured against that exact recording; the packer checks bounds, not whether the recording speaks the text.
