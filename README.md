<p align="center"><img src="atb_icon_preview.png" width="110" alt="ATB icon"></p>

<h1 align="center">ATB — All Tool Box</h1>

<p align="center"><b>给 AI Agent 的全格式文件读取工具箱</b><br>
PDF / Office / 图片 / 音视频 / 压缩包 / 数据库……一个命令、一套 schema，<br>
把任意文件变成模型能直接消费的文本与结构化数据。</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+">
  <a href="https://github.com/Aniyra/ATB/releases/latest"><img src="https://img.shields.io/github/v/release/Aniyra/ATB" alt="Latest release"></a>
  <a href="https://github.com/Aniyra/ATB/actions/workflows/tests.yml"><img src="https://github.com/Aniyra/ATB/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <img src="https://img.shields.io/badge/MCP-stdio-8A2BE2.svg" alt="MCP stdio">
  <a href="https://m8ven.ai/mcp/aniyra-atb-1pfxyz?s=readme"><img src="https://m8ven.ai/badge/mcp/aniyra-atb-1pfxyz?v=e70802ed59d48c2622f317e34e435c80" alt="M8ven Score"></a>
</p>

<p align="center">
  <a href="https://github.com/Aniyra/ATB/releases/latest"><b>下载源码包</b></a>
  ·
  <a href="#30-秒接入-mcp">MCP 接入</a>
  ·
  <a href="#支持的格式">支持格式</a>
  ·
  <a href="#python-api">Python API</a>
</p>

---

## 30 秒接入 MCP

把 ATB 挂到 Trae / Claude Desktop / Cursor 等支持 MCP 的客户端，模型就能自己决定读哪个文件、怎么读。

```json
{
  "mcpServers": {
    "atb": {
      "command": "D:\\ATB\\dist\\ATB.exe",
      "args": ["mcp"]
    }
  }
}
```

没有 exe（已装依赖）时用源码方式：

```json
{
  "mcpServers": {
    "atb": {
      "command": "D:\\ATB\\.venv\\Scripts\\python.exe",
      "args": ["D:\\ATB\\main.py", "mcp"]
    }
  }
}
```

接入后直接这样要求模型：**「用 atb 读取 D:\docs\报告.pdf，按章节总结」**。

CLI 一条命令同样可以：

```bat
python main.py read "D:\docs\报告.pdf" --md
```

> 内置 14 个 MCP 工具：任意文件读取、视频抽帧 / 分镜 / 局部放大、文本搜索、批量读取、目录扫描、
> 额度查询、历史对话压缩、UI 精准编辑（实验性）。零额外 MCP 依赖，纯 stdio + JSON-RPC 2.0。

面向 Agent 的调用指南（何时用哪个工具、预算怎么控、哪些事不要做）：[skills/atb/SKILL.md](skills/atb/SKILL.md)。

---

## 为什么需要 ATB

Agent 读文件时最常遇到的四类问题：

1. **格式太多**——PDF / DOCX / XLSX / PPTX / EPUB / 压缩包 / 图片 / 音视频 / SQLite / Parquet……每个都要单独的库和调用方式；
2. **扩展名不可信**——`report.txt` 里其实是 PDF，`data.bin` 里其实是 ZIP；
3. **输出不统一**——有的库返回字符串，有的返回对象树，Agent 无法稳定解析；
4. **失败不友好**——报一个底层异常，Agent 不知道该重试、换参数还是放弃。

ATB 的做法：**统一探测 → 统一解析 → 统一 Document schema → 统一错误码（含解决方案）**。

---

## 核心能力

| 能力 | 说明 |
|---|---|
| 双重格式探测 | 扩展名映射 + 魔术字节（magic bytes）；改错扩展名也能识别；ZIP 容器自动细分 docx/xlsx/pptx/apk/epub/jar/whl |
| 统一输出 | `Document { metadata, blocks[], text, warnings, truncated, error }`，支持 `text / markdown / json` 三种渲染 |
| 结构感知 | 标题层级、段落、表格、代码块、图片、页码（PDF）、工作表名（Excel）、单元格（PPT）、字幕时间轴 |
| 优雅降级 | 缺少某个依赖时退回内置纯标准库实现，并明确告知降级原因，不会直接崩溃 |
| 安全默认 | 压缩包只列目录、不自动解压（防 Zip Slip）；大文件按字节/字符双重截断 |
| 错误码体系 | `ATB-Eccnnn`，每条都带**成因 + 分步解决方案**，Agent 可据此自主决策 |
| 三种接入 | CLI 子命令、`import atb` Python API、stdio MCP Server（零额外依赖） |
| 可选增强 | 额度查询、历史对话压缩；UI 精准编辑（实验性，仅 Windows） |

---

## 支持的格式

| 类别 | 格式 | 解析深度 |
|---|---|---|
| 文档 | `pdf` | 元数据、目录、逐页正文、表格、图片计数、加密检测 |
| Office | `docx` `docm` `xlsx` `xlsm` `pptx` `pptm` | 标题/段落/表格/工作表/幻灯片/备注 |
| OpenDocument | `odt` `ods` `odp` | 段落、标题、表格 |
| 旧版 Office | `doc` `xls` `ppt` `wps` `et` `dps` | OLE 容器字符串提取（建议先转换） |
| 文本 | `txt` `md` `rst` `log` `ini` `cfg` `properties` 等 | 编码探测（UTF-8/GBK/GB18030/Big5…）、Markdown 结构还原 |
| 源码 | 60+ 扩展名（py/js/ts/java/go/rs/c/cpp/cs/sql/sh/ps1…） | 语言标注、代码块输出 |
| 网页 | `html` `htm` `xml` `svg` `rss` `atom` | 标题、段落、链接数、表格、正文抽取 |
| 结构化数据 | `json` `jsonl` `yaml` `toml` `csv` `tsv` | 结构摘要、字段名、表格化、行数统计 |
| 数据库 | `sqlite` `db` | 表清单、字段类型、行数、采样数据 |
| 列式数据 | `parquet` `arrow` `feather` | Schema、行组、压缩方式、采样 |
| 表格 | `xlsx` `xls` `csv` | 逐工作表/逐行输出，支持 `--sheet` |
| 电子书 | `epub` `mobi` `azw3` `fb2` `cbz` `cbr` | EPUB 按 spine 顺序逐章抽取；MOBI 头部元数据 |
| 图片 | `png` `jpg` `webp` `gif` `tiff` `bmp` `heic` `avif` `psd` `ico` | 尺寸、模式、EXIF、帧数；可选 OCR |
| 音视频 | `mp3` `flac` `wav` `m4a` `ogg` `opus` · `mp4` `mkv` `avi` `mov` `webm` | 时长、码率、采样率、标签；有 ffprobe 时输出完整流信息 |
| 视频理解 | `mp4` `mkv` `avi` `mov` `webm` | **逐帧抽帧 + 时间轴 + MCP 图片回传**，让视觉模型真正看到画面；可导出音轨 |
| 视频分镜 | `mp4` `mkv` `avi` `mov` `webm` | **一张宫格图看全片**：编号 + 时间码 + 音频包络，按剪辑密度分格，格内取最清晰帧 |
| 压缩包 | `zip` `7z` `rar` `tar` `gz` `bz2` `xz` `jar` `apk` `whl` `iso` | 条目清单、压缩率、加密检测、`--member` 读取内部文本；`iso` 解析 ISO9660 目录 |
| 字幕 | `srt` `vtt` `ass` `ssa` `lrc` | 逐条字幕 + 时间轴 |
| 邮件 | `eml` `msg` `mbox` | 主题/收发人/正文/附件清单；mbox 逐封展开（默认前 20 封） |
| 日历联系人 | `ics` `vcf` | 事件/联系人字段 |
| 字体 | `ttf` `otf` `woff` `woff2` | name 表：字体族、子族、版本（WOFF2 需 `brotli`） |
| 可执行 | `exe` `dll` `sys` | PE 头：架构、节区、时间戳 |
| 未知二进制 | 任意 | 十六进制头、熵值、可打印字符串、格式线索 |

> 完整矩阵：`python main.py formats --json`

---

## 环境要求

<!-- MATRIX:START -->
### 格式矩阵摘要（自动生成，禁止手改）

- 分母：107 declared + 67 undeclared = 174；另有 1 个 resolver 变体 `mpegts`（不计入分母）。
- 完整 174 行：[docs/MATRIX.md](docs/MATRIX.md)
- matrix_digest: `94d1bcdb18fe232eb3efdd2f30a839da00d66d9ac61d9b38c32fbf5189eaed27`

| 环境 | pass | degraded | fail | untested |
|---|---|---|---|---|
| full | 20 | 0 | 0 | 154 |
| minimal | 13 | 7 | 0 | 154 |

> 音频/图片的 L3 由 `heading` / `kv` / `image` 块满足，与文档类 L3 语义不同。
<!-- MATRIX:END -->

- **Python 3.10+**（开发验证环境为 3.14）
- **Windows / Linux / macOS**
- 可选外部工具：`ffprobe`（音视频深解析）、`tesseract`（扫描件 OCR）、`unrar`（RAR 解压）

---

## 安装

源码包有三种获取方式（Release 不含预编译 exe）：

| 来源 | 位置 | 说明 |
|---|---|---|
| Release 资产 | `ATB-<版本>-src.zip` + `.sha256` | 打 tag 时由 CI 自动附加到 Release |
| Actions 制品 | `tests` 工作流 → `ATB-src-<短 SHA>` | 每次提交自动生成，保留 90 天 |
| GitHub 原生 | `https://github.com/Aniyra/ATB/archive/refs/tags/v2.1.0.zip` | 把 tag 换成 commit SHA 也可 |

> 自 `1.3.4` 起 Release 不再附带单文件 exe；需要 exe 时用 `build.bat` 在本地构建。

```bat
cd /d D:\ATB
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

:: 国内网络建议加镜像
.venv\Scripts\python -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

不装依赖也能启动：核心的文本/源码/CSV/JSON/压缩包/HTML 解析是纯标准库实现，
其余格式会降级并在 `warnings` 里说明原因。环境自检：

```bat
.venv\Scripts\python main.py doctor
```

---

## 快速开始

```bat
:: 读取文件（自动识别格式，人类可读输出）
python main.py read "D:\docs\报告.pdf"

:: 输出 Markdown（最适合喂给 Agent）
python main.py read "D:\docs\报告.pdf" --md

:: 输出 JSON（结构化，含 blocks / metadata / warnings）
python main.py read "D:\docs\数据.xlsx" --json --sheet 销售

:: 只取纯文本
python main.py text "D:\docs\合同.docx"

:: 轻量探测（不解析正文，返回格式/大小/哈希）
python main.py info "D:\downloads\unknown.bin"

:: 目录扫描：统计这堆文件是什么
python main.py scan "D:\downloads" --limit 2000

:: 读 PDF 指定页 / 压缩包指定条目
python main.py read "D:\docs\manual.pdf" --pages 3-8
python main.py read "D:\pkg\src.zip" --member src/main.py

:: 强制指定格式（扩展名不可信时）
python main.py read "D:\logs\weird.txt" --format pdf

:: 服务模式：MCP Server
python main.py mcp
```

### CLI 体验

- 长任务（视频抽帧、分镜）显示单行进度条与 ETA，输出到 stderr，不污染 `--json` 的 stdout：

  ```
  扫描切点 ⠋ 2.4s
  抽取画面 [████████░░░░░░░░] 50%  24/48  ETA 2.1s  5/16 格
  生成宫格 [████████████████] 100%  4/4  ETA 0.0s  sheet 4/4
  ```

- `--no-progress` 关闭进度；非 TTY 环境（管道、CI）自动关闭
- `--threads N` 指定工作线程：`0`=自动（最多 4）、`1`=单线程；放在子命令前后都可以
- 完成时输出耗时摘要：`完成 · 1.82s · 线程 4`

### 视频理解（让 Agent 真正看懂画面）

```bat
:: 默认抽 12 帧、768px
python main.py video "D:\videos\demo.mp4"

:: 长视频分段：30-60 秒一段，每段 8-16 帧
python main.py video "D:\videos\demo.mp4" --start 60 --end 120 --frames 12

:: 剪辑类视频按关键帧采样；同时导出音轨
python main.py video "D:\videos\demo.mp4" --scene --audio

:: 结构化输出（含帧路径、预算估算）
python main.py video "D:\videos\demo.mp4" --json
```

MCP 模式下 `atb_read_video` 会把帧作为 **image content** 直接回传，视觉模型看到的是真实画面，
而不是文字描述。时间轴用于定位，例如：

```
## 帧时间轴
- 0:13.8 · 768×432 · 21 KB · `D:\ATB\reports\frames\InterfaceWar_xxx\frame_001_t0013.83s.jpg`
```

**预算原则（不设硬上限，但必须给足风险提示）**：

| 项目 | 建议值 | 说明 |
|---|---|---|
| 单帧体积 | ≤ 1 MB | 768px 长边 + JPEG q80 通常 40–150 KB |
| 整包体积 | ≤ 8 MB | base64 后约 11 MB；默认 12 帧一般 1.5–4 MB |
| 单帧 tokens | `ceil(宽×高/750)` | 768×432≈442；1280×720≈1229；1920×1080≈2765 |
| 图片 token 预算 | ≤ 上下文 25% | 128k→32k≈72 帧(768p)；32k→8k≈18 帧 |
| 参数上限 | frames 1–240，width 128–1920 | 超出建议值仍会执行，但会写入 warnings |

**能力声明**：视频理解依赖模型的**原生图像输入能力**。MCP 的工具描述与 `initialize.instructions`
都明确要求模型：若自身不具备视觉能力，必须直接告诉用户「无法查看画面」，
不得根据文件名或元数据臆测内容。`atb_video_guide` 可随时查询完整预算指南。

### 视频分镜（Storyboard）

把整段视频压成**一张可寻址的宫格图**：每格带编号与时间码，格位按剪辑密度分配
（快切区格子更短、更密），格内从 3 个候选帧里按 Laplacian 方差挑最清晰的一张，
底部再叠加与画面同时间轴的音频包络。

```bat
:: 默认 9-16 格自动分格，一张图
python main.py storyboard "D:\videos\demo.mp4"

:: 指定格数 / 分两张图 / 单张像素预算
python main.py storyboard "D:\videos\demo.mp4" --cells 12 --sheets 2 --budget 1200000

:: 只看某一段
python main.py storyboard "D:\videos\demo.mp4" --start 60 --end 180

:: 对齐台词（省略时自动查找视频同名 .srt/.vtt）
python main.py storyboard "D:\videos\demo.mp4" --subs "D:\videos\demo.srt"
```

MCP 工具 `atb_video_storyboard` 会把宫格图作为 image content 直接回传。实测对比
（1080p 样片）：

| 方案 | 覆盖范围 | 图片 | 预计 tokens |
| --- | --- | --- | --- |
| 逐帧 `atb_read_video`（12 帧） | 12 个瞬间 | 12 张 | ≈ 5,300 |
| 分镜 `atb_video_storyboard`（9 格） | 全片 | 1 张 | ≈ 2,300 |

处理耗时（1080p，同机实测）：

| 视频 | 总耗时 | 切点检测 / 取帧 | 分格 |
| --- | --- | --- | --- |
| SixDigits（60s） | 1.8s | 0.6s / 0.9s | 7 格 |
| OneTimeIdentity（138s） | 3.7s | 1.3s / 2.0s | 11 格 |
| InterfaceWar（332s） | 8.0s | 2.8s / 4.8s | 12 格 |

切点扫描只解码参考帧（`skip_frame=NONREF`），比全帧解码快约一倍，切点数量实测不变；
候选帧缩放/锐度计算走线程池，音频包络与切点扫描并行，多图渲染并行。
`storyboard.timings` 会返回各阶段耗时（cuts / grab / audio / render / total）与线程数。

算法思路参考开源项目 [SAOS-3624/dsh-video-storyboard](https://github.com/SAOS-3624/dsh-video-storyboard)
（Apache-2.0），本项目为基于 PyAV + Pillow 的独立 Python 实现，未复制其源码。
与上游的差异：不依赖 ffmpeg 可执行文件、**不含 ASR（但支持外挂 srt/vtt 字幕对齐台词）**、不支持 URL 输入。

推荐工作流：先用分镜图建立全片概览，再用 `atb_read_video --start/--end` 对关键段细看，
对看不清的小字/图表用 `atb_video_zoom` 放大该时间点的局部。

### 视频局部放大（Zoom）

分镜图里某格看不清时，按时间点取**全分辨率原帧**，可按归一化区域裁剪放大：

```bat
:: 120 秒处的整帧（1600px 宽）
python main.py zoom "D:\videos\demo.mp4" --at 120

:: 只看左上角区域（x,y,w,h 均为 0-1）
python main.py zoom "D:\videos\demo.mp4" --at 120 --box 0.1,0.1,0.4,0.4 --width 1920
```

MCP 工具 `atb_video_zoom` 返回一张 image content，用于读代码、看接口文档、核对表格数字。

### 查询 API 额度（可选）

不配置也能用，未配置时只提示如何配置，不会报错。配置优先级：环境变量 > 配置文件。

```bat
:: 生成模板（~/.atb/config.json）
python main.py quota --init

:: 直接写入密钥（自动脱敏显示）
python main.py quota --set deepseek=sk-xxxx

:: 查询全部 / 单个提供商
python main.py quota
python main.py quota --provider moonshot --json

:: 查看配置来源（不显示明文）
python main.py quota --show
```

| 提供商 | 环境变量 | 接口 |
|---|---|---|
| DeepSeek | `DEEPSEEK_API_KEY` | 余额 |
| Moonshot | `MOONSHOT_API_KEY` | 余额 |
| SiliconFlow | `SILICONFLOW_API_KEY` | 账户信息 |
| OpenRouter | `OPENROUTER_API_KEY` | Credits |

MCP 工具 `atb_query_quota` 可直接查询；这属于唯一会主动联网的功能。

### 历史对话压缩（Context）

上下文将满或要把任务交接给另一个 Agent 时，把对话存档压成可续接的结构化摘要
（**确定性抽取，不调用模型**）：

```bat
python main.py ctx "D:\logs\session.jsonl" --target-tokens 6000 --keep-recent 8
python main.py ctx "D:\logs\chat.md" --out "D:\logs\handoff.md"
```

支持的输入：`json`（`messages` 数组）、`jsonl`（每行一条）、`markdown` / 纯文本
（`用户：` / `User:` 形式）。产物包含：目标与决策、关键文件/命令/错误码、
早期对话单行摘要、最近若干轮原文、续接提示；预算超出时会自动继续裁剪。
MCP 工具：`atb_compress_history`。

### UI 精准编辑（实验性 · 仅 Windows）

> ⚠ 实验性：仅支持 Windows，且需要可选依赖 `uiautomation`；核心文件读取不受影响。

**为什么只保留「精准编辑」**：桌面级的坐标点击、拖拽、滚动、键鼠注入和启动应用难以审计，
目标窗口位置一变就可能误操作。这里只保留基于 UI Automation 的语义化操作——
按元素读取、按文本定位、设置值、选择文本、执行语义动作，**不向系统注入任何键鼠事件**。

```bat
python main.py ui available                                      :: 能力检测
python main.py ui state --app 记事本                              :: 读取元素树
python main.py ui ground --app 记事本 --text "保存"                :: 按文本定位
python main.py ui set_value --app 记事本 --element-id 0.1.2 --value "新内容"
python main.py ui select --app 记事本 --element-id 0.1.3
python main.py ui action --app 记事本 --element-id 0.1.4
```

| 动作 | 说明 |
|---|---|
| `state` | 读取 UI 元素树（element_id / 类型 / 名称 / 区域） |
| `ground` | 按可见文本定位元素，返回最小匹配区域 |
| `set_value` | 通过 ValuePattern 精确设置可编辑控件的值 |
| `select` | 通过 TextPattern 选择控件内文本 |
| `action` | 执行 Invoke / 默认动作 |

已移除：`list` `launch` `click` `scroll` `drag` `type` `key` 等桌面自动化。
MCP 工具：`atb_ui_edit`。

### 报告目录与 TTL 清理

抽帧、分镜、局部放大会写入 `reports/`。默认保留 **7 天**，每次启动时静默清理过期文件：

```bat
:: 查看将清理什么（不删除）
python main.py reports --days 7 --dry-run

:: 立即清理 7 天前的产物
python main.py reports --days 7

:: 清空全部自动产物
python main.py reports --days 0
```

- 保留天数可用环境变量调整：`ATB_REPORT_TTL_DAYS=14`；设为 `0` 关闭自动清理。
- 只清理 `frames/` `storyboards/` `zoom/` `computer/` 四个目录（`computer/` 为旧版截图兼容），
  不影响 `atb_error_log.json` 和其他文件；清理后自动删除变空的目录。
- 常驻的 `atb mcp` 启动时**不会**自动清理（避免后台服务无人值守时删文件），
  请手动执行 `python main.py reports` 或用系统计划任务定期清理。

不带参数运行进入**交互菜单**：

```bat
python main.py
```

```
┌──────────────────────────────────────────────────────────────────────────┐
│ ATB (All Tool Box)  v2.1.0                                               │
│ 面向 AI Agent 的全格式文件读取工具箱                                      │
└──────────────────────────────────────────────────────────────────────────┘

  [1] 读取文件（自动识别格式）
  [2] 提取纯文本
  [3] 查看文件信息（轻量探测）
  [4] 扫描目录并统计格式
  [5] 查看支持的格式
  [6] 环境自检 doctor
  [7] 启动 MCP Server（stdio）
  [8] 错误码速查
  [9] 视频抽帧（供视觉模型理解）
  [10] 视频分镜图（一张图看全片）
  [11] 查询 API 额度（可选）
  [12] 压缩历史对话（上下文续接）
  [13] UI 精准编辑（实验性 · 仅 Windows）
  [0] 退出
```

---

## Python API

```python
import atb
from atb.models import ReadOptions

doc = atb.read_file(r"D:\docs\报告.pdf", ReadOptions(max_chars=50_000))
print(doc.format)        # "pdf"
print(doc.handler)       # "pdf.pymupdf"
print(doc.metadata)      # {"pages": 12, "title": "...", ...}
print(doc.text())        # 拼接后的纯文本
print(doc.to_dict())     # 可直接 json.dumps

# 只取文本
text = atb.extract_text(r"D:\docs\合同.docx")

# 只探测不解析
info = atb.file_info(r"D:\downloads\unknown.bin")

# 容错模式：不抛异常，返回 ok=False + error
doc = atb.read_file(r"D:\nope.pdf", safe=True)
print(doc.error["code"])  # ATB-E01001
```

---

## MCP Server 接入

ATB 内置的 MCP Server 使用 **stdio + JSON-RPC 2.0**，不依赖任何 MCP SDK 或第三方包。

### 配置示例（Claude Desktop / Trae / Cursor 通用）

```json
{
  "mcpServers": {
    "atb": {
      "command": "D:\\ATB\\.venv\\Scripts\\python.exe",
      "args": ["D:\\ATB\\main.py", "mcp"]
    }
  }
}
```

打包成 exe 后更简单：

```json
{
  "mcpServers": {
    "atb": {
      "command": "D:\\ATB\\dist\\ATB.exe",
      "args": ["mcp"]
    }
  }
}
```

仓库内的 [mcp.example.json](mcp.example.json) 可直接复制修改。

### 提供的工具

| 工具 | 作用 |
|---|---|
| `atb_read_file` | 读取任意文件，返回完整 Document（元数据 + 块 + 文本） |
| `atb_read_video` | 抽帧并回传 **image content**，让视觉模型直接看画面；带时间轴与预算提示 |
| `atb_video_storyboard` | 整段视频 → 一张宫格分镜图（编号/时间码/音频包络/台词），token 更省 |
| `atb_video_zoom` | 按时间点取全分辨率画面，可按区域裁剪放大，用于看细节 |
| `atb_video_guide` | 视频预算指南：MB 建议、token 公式、不同上下文窗口的帧数上限 |
| `atb_query_quota` | 查询 AI API 余额（可选，未配置时返回配置指引） |
| `atb_compress_history` | 把长对话压成可续接摘要（确定性抽取，不调用模型） |
| `atb_ui_edit` | **实验性**：Windows UI 精准编辑（元素树/定位/设值/选择/语义动作），不做键鼠注入 |
| `atb_extract_text` | 只返回纯文本，适合直接进上下文 |
| `atb_file_info` | 轻量探测：格式/MIME/大小/SHA256 |
| `atb_scan_directory` | 扫描目录，统计格式分布 |
| `atb_search_text` | 在任意格式文件中搜索关键词并返回上下文 |
| `atb_read_batch` | 批量读取多个文件 |
| `atb_list_formats` | 查询支持的格式矩阵 |

工具出错时返回 `isError: true` 与完整错误码/解决方案，Agent 可据此重试。

### Agent 协作约定（已写入 initialize.instructions）

所有通过 MCP 接入的 Agent 都会收到以下行为约束：

1. **禁止闷头干**：动手前先说明要做什么；不确定时先向用户提问，不要臆测缺失信息。
2. **小步总结**：每完成一个小步骤，用**一句话**给出结论（改了什么、结果如何）。
3. **大步总结**：每完成一个大阶段，用**一段话**总结结果、遗留问题与下一步。
4. **能力声明**：不具备图像/音频输入能力时，必须如实说明，不得根据文件名或元数据编造内容。
5. **实验性边界**：`atb_ui_edit` 仅 Windows、需要 uiautomation；写入值或执行动作前先征得用户同意，失败不要盲试。
6. **上下文管理**：上下文将满或需要交接时，用 `atb_compress_history` 生成续接摘要。

---

## 统一输出 Schema

```json
{
  "ok": true,
  "path": "D:\\docs\\报告.pdf",
  "format": "pdf",
  "handler": "pdf.pymupdf",
  "mime": "application/pdf",
  "size": 123456,
  "size_human": "120.6 KB",
  "mtime": "2026-10-31 10:00:00",
  "sha256": "…",
  "metadata": { "pages": 12, "title": "季度报告", "author": "…" },
  "stats": { "blocks": 48, "words": 3200, "chars": 21000 },
  "truncated": false,
  "warnings": [],
  "blocks": [
    { "type": "heading", "text": "第 1 页", "level": 3, "page": 1 },
    { "type": "paragraph", "text": "正文……", "page": 1 },
    { "type": "table", "meta": { "rows": [["列1", "列2"], ["a", "b"]] } }
  ],
  "text": "全文……"
}
```

`blocks[].type` 取值：`heading` `paragraph` `list` `code` `table` `image` `kv` `raw`。
定位信息：`page`（PDF/PPT）、`sheet`（Excel/SQLite）、`level`（标题层级）。

---

## 错误码

编号格式 `ATB-E<2 位类别><3 位流水>`：

| 类别 | 覆盖范围 |
|---|---|
| `E00xxx` | 通用：未捕获异常、用户中断、参数无效、文件过大 |
| `E01xxx` | 文件访问：不存在、权限、占用、目标是目录 |
| `E02xxx` | 格式识别：无法识别（含 `--format` 无效） |
| `E03xxx` | 文本编码：解码失败、疑似二进制 |
| `E04xxx` | 办公文档：解析失败（损坏 / 加密） |
| `E05xxx` | PDF：解析失败 |
| `E06xxx` | 图片音视频：解析失败、元数据不可读 |
| `E07xxx` | 压缩包：损坏、加密 |
| `E08xxx` | 结构化数据：语法错误、SQLite 不可读 |
| `E09xxx` | 输出写入 |
| `E10xxx` | MCP 工具参数 |
| `E11xxx` | 依赖缺失 |
| `E13xxx` | UI 精准编辑：平台不支持、窗口/元素定位失败 |
| `E14xxx` | 上下文压缩：对话存档无法解析 |

查询：

```bat
python main.py err                :: 分类总览 + 用法
python main.py err 01001          :: 单条详情（完整解决方案，自动换行）
python main.py err 01             :: 按类别列出（01 / 文件访问 / PDF 都行）
python main.py err pdf            :: 关键词搜索
python main.py err --all          :: 展开全部 27 条
python main.py err --json         :: 结构化输出，便于程序消费
```

编号规则：`ATB-E<2 位类别><3 位流水>`，例如 `ATB-E01001`。输入时可以简写为 `1001`、`01001` 或 `E01001`。
最近 50 条错误会写入 `reports/atb_error_log.json`，便于复盘。

---

## 打包（PyInstaller，单文件）

CI 只生成源码包，不构建 exe；需要单文件 exe 时在本地执行：

```bat
build.bat
```

`build.bat` 会：

1. 优先使用 `.venv\Scripts\python.exe`（不存在则用系统 Python）；
2. 缺少 `atb.ico` 时自动运行 `make_icon.py` 生成图标；
3. 检查 PyInstaller，缺失时给出安装命令；
4. 执行 `pyinstaller ATB.spec --noconfirm --clean`；
5. 报告产物路径与体积。

产物：`dist\ATB.exe`（单文件、控制台程序，带专属图标与 Windows 版本资源）。参数与源码运行完全一致：

```bat
dist\ATB.exe read "D:\docs\报告.pdf" --md
dist\ATB.exe mcp
```

设计要点（详见 [ATB.spec](ATB.spec) 头部注释）：

- `onefile` + `console=True`：保留 CLI 与 MCP stdio；
- `icon` + `version`：写入 `atb.ico` 与产品名/版本/版权等文件属性；
- 解析库按需收集，`tkinter/matplotlib/pandas/scipy` 显式排除，控制体积；
- `optimize=0`：保留模块 docstring（`--help` 文本）；
- `upx=False`：降低杀软误报，构建更稳定；
- 外部工具（ffprobe/tesseract）不内置，运行时从 `PATH` 查找。

图标由 [make_icon.py](make_icon.py) 用 Pillow 程序化绘制（深色圆角底 + 青蓝渐变工具箱 + ATB 字样），
输出含 256/128/64/48/32/16 六种尺寸的 `atb.ico`，可随时改配色后重新生成：

```bat
python make_icon.py
```

> 若只需核心能力，可先卸载 `pyarrow` 再打包，产物会小很多；Parquet 将自动降级并提示。

---

## 目录结构

```
ATB/
├─ main.py                入口：CLI 子命令 / 交互菜单 / 错误渲染
├─ config.py              应用元信息与全局默认值
├─ atb/
│  ├─ __init__.py         对外 API：read_file / extract_text / file_info / scan_directory
│  ├─ detect.py           扩展名映射 + 魔术字节探测 + ZIP 家族细分
│  ├─ dispatch.py         解析调度与容错
│  ├─ models.py           Document / Block / ReadOptions 数据模型
│  ├─ output.py           text / markdown / json 渲染
│  ├─ scanner.py          目录扫描与格式统计
│  ├─ mcp.py              stdio MCP Server（JSON-RPC 2.0）
│  ├─ ui.py               ANSI 颜色、横幅、等宽表格
│  ├─ progress.py         进度条 / spinner / ETA（stderr，TTY 自动启用）
│  ├─ storyboard.py       视频分镜：切点检测 / 分格 / 宫格图 / 字幕对齐
│  ├─ quota.py            可选额度查询（环境变量 + ~/.atb/config.json）
│  ├─ history.py          历史对话压缩（json/jsonl/md/纯文本 → 续接摘要）
│  ├─ reports.py          reports 目录 TTL 清理（旧产物与空目录回收）
│  ├─ errors.py           错误码体系与错误日志
│  ├─ readers/
│  │  ├─ base.py          基类、编码探测、页码解析、Document 构造
│  │  ├─ text.py          纯文本 / 源码 / Markdown
│  │  ├─ office.py        DOCX / XLSX / XLS / PPTX / ODF / RTF / 旧版 OLE
│  │  ├─ pdf.py           PDF（PyMuPDF + 内置降级）
│  │  ├─ web.py           HTML / XML / EPUB / FB2 / MOBI
│  │  ├─ data.py          JSON / JSONL / YAML / TOML / CSV / SQLite / Parquet / ipynb
│  │  ├─ media.py         图片 / 音频 / 字体 / PE
│  │  ├─ video.py         视频抽帧 / 时间轴 / 预算估算（PyAV）
│  │  ├─ archive.py       ZIP / TAR / 7Z / RAR / ISO9660 / GZ / BZ2 / XZ
│  │  └─ misc.py          字幕 / 邮件 / 日历 / 未知二进制
│  └─ experimental/
│     └─ computer.py      【实验性】UI 精准编辑：元素树/文本定位/设值/选择/语义动作
├─ tests/                 单元测试（unittest，GitHub Actions 跨平台运行）
├─ reports/               运行期产物：帧/分镜/放大/错误日志（默认 7 天 TTL）
├─ requirements.txt
├─ LICENSE                MIT 许可证
├─ atb.ico                exe 图标（由 make_icon.py 生成）
├─ atb_icon_preview.png   图标预览（README 展示用）
├─ make_icon.py           程序化生成多尺寸图标
├─ ATB.spec               PyInstaller 配置（图标 + 版本资源）
├─ build.bat              一键打包
├─ atb.bat                便捷启动器（自动使用 .venv）
└─ mcp.example.json       MCP 配置示例
```

---

## 测试

```bat
python -m unittest discover -s tests -v
```

覆盖：格式探测（魔术字节、ZIP 细分、强制格式）、读取链路（文本/Markdown/GBK/CSV/JSON/JSONL/压缩包/成员读取）、
错误处理（缺失文件、目录、safe 模式）、错误码归一化、目录扫描、MCP 协议（initialize / tools/list / tools/call /
错误返回 / 未知方法 / Content-Length 分帧）、视频抽帧（现场编码小视频后读取、时间窗、帧差异、关键帧采样、
MCP image content 回传）、视频分镜（切点检测、多图分格、时间窗、字幕对齐、局部放大、音频包络与导出、
MCP 宫格图回传）、额度查询（配置读写、环境变量、脱敏、解析器）、历史对话压缩（json/jsonl/纯文本解析、
去重、预算裁剪、MCP 回传）、UI 精准编辑（动作收窄、窗口解析、错误码；不注入键鼠）、
MCP 搜索（全文命中、空 query 拒绝、范围提示）、
reports TTL 清理（过期文件、dry-run、空目录回收、白名单外文件不动、MCP 不自动清理）、
补充格式（mbox 逐封、HEIC、WOFF/WOFF2 name 表、ISO9660 目录与 `--member`、tar 成员、gzip 预览）、
进度组件（进度/ETA、spinner、禁用态）。

---

## 安全说明

- **只读**：ATB 不对源文件做任何写操作（`--out` 除外，且只写你指定的路径）。
- **不解压**：压缩包默认只列目录；读取内部条目时仅在内存中解压，不落盘，避免 Zip Slip。
- **默认不联网**：核心能力零网络请求；仅 `atb quota` / `atb_query_quota` 会请求你配置的额度接口。
- **UI 精准编辑不注入键鼠**：只有 `atb ui` / `atb_ui_edit` 会读取元素并可能写入值或执行动作；不产生坐标点击或键盘输入。
- **报告自动过期**：`reports/` 下的帧/分镜/放大/截图默认 7 天清理，可用 `ATB_REPORT_TTL_DAYS` 调整或设为 0 关闭。
- **隐私**：文件内容只在本机处理；MCP 模式下内容由客户端决定是否发送给模型。

---

## 参考与致谢

- 视频分镜的算法思路参考 [SAOS-3624/dsh-video-storyboard](https://github.com/SAOS-3624/dsh-video-storyboard)
  （Apache-2.0）：HSV 三通道切点检测、按局部剪辑密度分配格位、Laplacian 方差选帧、音频包络同轴绘制。
  本项目为基于 PyAV + Pillow 的独立 Python 实现，**未复制其源码**；差异见「视频分镜」。
- 局部放大、分镜定位与配置集中化的思路参考 [SAOS-3624/dsh-watch-together](https://github.com/SAOS-3624/dsh-watch-together)；
  额度查询、历史对话压缩、UI 精准编辑为 ATB 自有实现。
- UI 精准编辑对标 Trae CN Computer Use 的语义化部分（get_app_state / grounding / set_value）；
  坐标点击、键入等桌面自动化已移除，未使用其源码。
- PDF / Office / 压缩包 / 视频解码等能力来自 PyMuPDF、python-docx、openpyxl、python-pptx、py7zr、PyAV 等开源项目，详见 [requirements.txt](requirements.txt)。

---

## 许可

本项目基于 [MIT License](LICENSE) 授权，© 2026 LFTAniyra。
