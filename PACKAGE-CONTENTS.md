# Package contents / 发行范围

Ship only the files in this allowlist. 此仓库只发布下列文件；其余本地文件不纳入版本管理。

| Path | Purpose |
| --- | --- |
| `.gitignore` | Exclude runtime and local data |
| `LICENSE` | License for this package |
| `README.md` | Standalone usage in Chinese and English |
| `PACKAGE-CONTENTS.md` | Release allowlist |
| `SKILL.md` | Skill frontmatter and instructions |
| `player.html` | Offline HTML/JS player template |
| `sample.json` | Fully synthetic bilingual records |
| `translation.md` | Fidelity and row-schema reference |
| `readalong.py` | Local audio assembly, playback-page generation and validation |
| `render-en.ps1` | Optional Windows SAPI narration helper |
| `smoke.py` | Synthetic test source; outputs are transient |

No original publications, real translations or recordings, dependencies, reusable credentials, build outputs, or runtime data are included. 在公开之前，逐项比对实际文件和表格，确认版权持有人一栏已核实。不要从父目录导入文件、历史记录或配置。
