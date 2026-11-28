# ATB 格式支持审计（S1）

- 审计日期：2026-11-22
- 审计对象：`README.md`「支持的格式」表 vs 代码实现 vs 测试 vs fixture
- 审计性质：**只读**。本阶段未修改任何运行期代码。
- 审计环境：`d:\ATB`；完整依赖环境为 `.venv`（Python 3.14.4），最小环境为系统 `python`（仅 Pillow / PyYAML）

## 1. 一句话结论

README 显式声明了 **107** 个具体扩展名，但 `formats --json` 只输出 **17** 个粗粒度 reader、**250** 个扩展名；其中只有 **26** 个扩展名存在读取级断言，**0** 个格式有 fixture。当前「支持某格式」无法被机械验证。

## 2. 复现命令（审计口径）

```bat
:: 1) README 显式声明的扩展名数 = 107（95 个反引号扩展名 + 源码行 12 个斜杠扩展名）
python -c "import re;t=open('README.md',encoding='utf-8').read();s=t.split('## 支持的格式')[1].split('## 环境要求')[0];b=chr(96);cells=[l.strip().strip('|').split('|')[1] for l in s.splitlines() if l.strip().startswith('|')][2:];n=set(x for c in cells for x in re.findall(b+'([a-z0-9]+)'+b,c));print(len(n)+12)"

:: 2) 当前 formats 输出的粗粒度格式数 = 17
python main.py formats --json | python -c "import json,sys;d=json.load(sys.stdin);print(len(d['formats']))"

:: 3) 扩展名映射总数 = 250
python -c "import sys;sys.path.insert(0,'.');from atb.detect import EXT_MAP;print(len(EXT_MAP))"

:: 4) 所有映射格式都有 reader（粗粒度） = True
python -c "import sys;sys.path.insert(0,'.');from atb.detect import EXT_MAP;from atb.readers import READER_BY_FORMAT;print(all(v in READER_BY_FORMAT for v in EXT_MAP.values()))"

:: 5) fixture 目录是否存在 = False
python -c "import os;print(os.path.isdir('tests/fixtures'))"

:: 6) 完整依赖环境基线 = 107 tests OK
.venv\Scripts\python.exe -m unittest discover -s tests

:: 7) 最小依赖环境基线 = 1 failure + 2 errors + 19 skipped
python -m unittest discover -s tests

:: 8) 本审计文档逐格式表：107 行，其中「读取级断言」非空 26 行
python -c "b=chr(96);ls=[l for l in open('docs/FORMAT_AUDIT.md',encoding='utf-8') if l.startswith('| '+b) and l.count('|')==6];print(len(ls), sum(1 for l in ls if l.split('|')[4].strip()!='无'))"

:: 9) 「源码」类扩展名实际数量 = 63
python main.py formats --json | python -c "import json,sys;d=json.load(sys.stdin);print(len(d['formats']['code']['extensions']))"
```

> 口径说明（第 1 条）：README 表格里有 95 个用反引号标注的扩展名，另有「源码」行的 12 个斜杠分隔扩展名（py/js/ts/java/go/rs/c/cpp/cs/sql/sh/ps1），合计 107。「等」「…」「60+」「任意」不折算成具体格式。

## 3. README 声称清单（逐行解析，不凭印象）

| README 行 | 类别 | 显式声明 | 声明是否可穷举 |
|---|---|---|---|
| 102 | 文档 | `pdf` | 是 |
| 103 | Office | `docx`、`docm`、`xlsx`、`xlsm`、`pptx`、`pptm` | 是 |
| 104 | OpenDocument | `odt`、`ods`、`odp` | 是 |
| 105 | 旧版 Office | `doc`、`xls`、`ppt`、`wps`、`et`、`dps` | 是 |
| 106 | 文本 | `txt`、`md`、`rst`、`log`、`ini`、`cfg`、`properties` | 否（等/…/60+/任意） |
| 107 | 源码 | `py`、`js`、`ts`、`java`、`go`、`rs`、`c`、`cpp`、`cs`、`sql`、`sh`、`ps1` | 否（等/…/60+/任意） |
| 108 | 网页 | `html`、`htm`、`xml`、`svg`、`rss`、`atom` | 是 |
| 109 | 结构化数据 | `json`、`jsonl`、`yaml`、`toml`、`csv`、`tsv` | 是 |
| 110 | 数据库 | `sqlite`、`db` | 是 |
| 111 | 列式数据 | `parquet`、`arrow`、`feather` | 是 |
| 112 | 表格 | `xlsx`、`xls`、`csv` | 是 |
| 113 | 电子书 | `epub`、`mobi`、`azw3`、`fb2`、`cbz`、`cbr` | 是 |
| 114 | 图片 | `png`、`jpg`、`webp`、`gif`、`tiff`、`bmp`、`heic`、`avif`、`psd`、`ico` | 是 |
| 115 | 音视频 | `mp3`、`flac`、`wav`、`m4a`、`ogg`、`opus`、`mp4`、`mkv`、`avi`、`mov`、`webm` | 是 |
| 116 | 视频理解 | `mp4`、`mkv`、`avi`、`mov`、`webm` | 是 |
| 117 | 视频分镜 | `mp4`、`mkv`、`avi`、`mov`、`webm` | 是 |
| 118 | 压缩包 | `zip`、`7z`、`rar`、`tar`、`gz`、`bz2`、`xz`、`jar`、`apk`、`whl`、`iso` | 是 |
| 119 | 字幕 | `srt`、`vtt`、`ass`、`ssa`、`lrc` | 是 |
| 120 | 邮件 | `eml`、`msg`、`mbox` | 是 |
| 121 | 日历联系人 | `ics`、`vcf` | 是 |
| 122 | 字体 | `ttf`、`otf`、`woff`、`woff2` | 是 |
| 123 | 可执行 | `exe`、`dll`、`sys` | 是 |
| 124 | 未知二进制 | （无显式扩展名） | 否（等/…/60+/任意） |

> 声明不完整的 3 行：文本行含「等」、源码行含「60+ 扩展名…」、未知二进制行写「任意」。这三行无法从 README 得到可穷举的声称集合，是本次审计的第一个结构性缺口。

## 4. 差异：README 声称 vs `formats --json`

| 维度 | 数量 | 证据 |
|---|---|---|
| README 显式扩展名 | 107 | 第 2 节命令 1 |
| `formats --json` 粗粒度格式 | 17 | 第 2 节命令 2 |
| `EXT_MAP` 扩展名总数 | 250 | 第 2 节命令 3 |
| README 声称且不在 `EXT_MAP` | 0 | 第 2 节命令 3 + 第 3 节表 |
| `EXT_MAP` 有映射但 README 未声称 | 143 | 对照第 3 节表 |
| README 声称且有实现分支 | 107 | 第 5 节表「实现分支」列 |
| README 声称且有读取级断言 | 26 | 第 5 节表「读取级断言」列 |
| 有 fixture 的格式 | 0 | 第 2 节命令 5 |

**核心差异**：README 用「具体扩展名」计数（107），代码用「粗粒度 reader」计数（17）。两套口径之间没有映射文件，`formats` 输出无法回答「docx 到底支持到什么程度」。另有 **143** 个扩展名被 `EXT_MAP` 静默接受但 README 从未声明（反向漂移）。

## 5. 逐格式审计表

判定口径（本阶段只记录事实，不做等级认定）：
- **实现分支**：`readers/*.py` 中存在按该扩展名分派的代码路径；
- **读取级断言**：`tests/*.py` 中真实调用 `read_file()` 并断言格式/元数据/正文；
- **仅探测级**：只断言 `detect()` 的格式/MIME，未验证解析；
- **fixture**：`tests/fixtures/<format>/sample_01.<ext>` 是否存在。

| 格式 | README 类别 | 实现分支 | 读取级断言 | fixture |
|---|---|---|---|---|
| `pdf` | 文档 | readers/pdf.py | test_matrix.PdfTest | — |
| `docm` | Office | readers/office.py:31 _docx | 无 | — |
| `docx` | Office | readers/office.py:31 _docx | test_matrix.DocxTest | — |
| `pptm` | Office | readers/office.py:37 _pptx | 无 | — |
| `pptx` | Office | readers/office.py:37 _pptx | test_matrix.PptxTest | — |
| `xlsm` | Office | readers/office.py:33 _xlsx | 无 | — |
| `xlsx` | Office | readers/office.py:33 _xlsx | test_matrix.XlsxTest | — |
| `odp` | OpenDocument | readers/office.py:39 _odf | 无 | — |
| `ods` | OpenDocument | readers/office.py:39 _odf | 无 | — |
| `odt` | OpenDocument | readers/office.py:39 _odf | 无 | — |
| `doc` | 旧版 Office | readers/office.py:43 _legacy_ole | 无 | — |
| `dps` | 旧版 Office | readers/office.py:43 _legacy_ole | 无 | — |
| `et` | 旧版 Office | readers/office.py:43 _legacy_ole | 无 | — |
| `ppt` | 旧版 Office | readers/office.py:43 _legacy_ole | 无 | — |
| `wps` | 旧版 Office | readers/office.py:43 _legacy_ole | 无 | — |
| `xls` | 旧版 Office | readers/office.py:35 _xls | 无 | — |
| `cfg` | 文本 | readers/text.py | 无 | — |
| `ini` | 文本 | readers/text.py | 无 | — |
| `log` | 文本 | readers/text.py | 无 | — |
| `md` | 文本 | readers/text.py | test_read.test_markdown_structure | — |
| `properties` | 文本 | readers/text.py | 无 | — |
| `rst` | 文本 | readers/text.py | 无 | — |
| `txt` | 文本 | readers/text.py | test_read.ReadTest | — |
| `c` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `cpp` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `cs` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `go` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `java` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `js` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `ps1` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `py` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `rs` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `sh` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `sql` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `ts` | 源码 | readers/text.py TextReader(formats=code) | 无 | — |
| `atom` | 网页 | readers/web.py:102 _xml | 无 | — |
| `htm` | 网页 | readers/web.py:40 _html | 无 | — |
| `html` | 网页 | readers/web.py:40 _html | test_matrix.HtmlTest | — |
| `rss` | 网页 | readers/web.py:102 _xml | 无 | — |
| `svg` | 网页 | readers/web.py:40 _html（按 HTML 解析） | 无 | — |
| `xml` | 网页 | readers/web.py:102 _xml | 无 | — |
| `csv` | 结构化数据 | readers/data.py:35 _csv | test_read.test_csv_table | — |
| `json` | 结构化数据 | readers/data.py:53 _json | test_read.test_json_shape + test_matrix | — |
| `jsonl` | 结构化数据 | readers/data.py:75 _jsonl | test_read.test_jsonl | — |
| `toml` | 结构化数据 | readers/data.py:33 _toml | 无 | — |
| `tsv` | 结构化数据 | readers/data.py:35 _csv | 无 | — |
| `yaml` | 结构化数据 | readers/data.py:101 _yaml | 无 | — |
| `db` | 数据库 | readers/data.py:37 _sqlite | test_matrix.SqliteTest + test_errors_repro | — |
| `sqlite` | 数据库 | readers/data.py:37 _sqlite | test_matrix.SqliteTest | — |
| `arrow` | 列式数据 | readers/data.py:39 _parquet | 无 | — |
| `feather` | 列式数据 | readers/data.py:39 _parquet | 无 | — |
| `parquet` | 列式数据 | readers/data.py:39 _parquet | 无 | — |
| `azw3` | 电子书 | readers/web.py:205 _mobi（仅头元数据） | 无 | — |
| `cbr` | 电子书 | readers/archive.py:39 _rar（漫画=RAR） | 无 | — |
| `cbz` | 电子书 | readers/archive.py:33 _zip（漫画=ZIP） | 无 | — |
| `epub` | 电子书 | readers/web.py:129 _epub | test_matrix.EpubTest | — |
| `fb2` | 电子书 | readers/web.py:183 _fb2 | 无 | — |
| `mobi` | 电子书 | readers/web.py:205 _mobi（仅头元数据） | 无 | — |
| `avif` | 图片 | readers/media.py ImageReader(PIL，取决于 Pillow 是否带 AVIF) | 无 | — |
| `bmp` | 图片 | readers/media.py ImageReader(PIL) | 无 | — |
| `gif` | 图片 | readers/media.py ImageReader(PIL) | 无 | — |
| `heic` | 图片 | readers/media.py ImageReader(PIL+pillow_heif) | test_extra_formats.test_heic_image | — |
| `ico` | 图片 | readers/media.py ImageReader(PIL IcoImagePlugin) | 无 | — |
| `jpg` | 图片 | readers/media.py ImageReader(PIL) | 无 | — |
| `png` | 图片 | readers/media.py ImageReader(PIL) | test_matrix.ImageTest | — |
| `psd` | 图片 | readers/media.py ImageReader(PIL PsdImagePlugin) | 无 | — |
| `tiff` | 图片 | readers/media.py ImageReader(PIL) | 无 | — |
| `webp` | 图片 | readers/media.py ImageReader(PIL) | 无 | — |
| `avi` | 音视频 | readers/video.py VideoReader(PyAV) | 无 | — |
| `flac` | 音视频 | readers/media.py MediaReader(mutagen) | 无 | — |
| `m4a` | 音视频 | readers/media.py MediaReader(mutagen) | 无 | — |
| `mkv` | 音视频 | readers/video.py VideoReader(PyAV) | test_storyboard.test_audio_envelope_and_export(av.mkv) | — |
| `mov` | 音视频 | readers/video.py VideoReader(PyAV) | 无 | — |
| `mp3` | 音视频 | readers/media.py MediaReader(mutagen) | 无 | — |
| `mp4` | 音视频 | readers/video.py VideoReader(PyAV) | test_video + test_storyboard | — |
| `ogg` | 音视频 | readers/media.py MediaReader(mutagen) | 无 | — |
| `opus` | 音视频 | readers/media.py MediaReader(mutagen) | 无 | — |
| `wav` | 音视频 | readers/media.py MediaReader(mutagen) | 无 | — |
| `webm` | 音视频 | readers/video.py VideoReader(PyAV) | 无 | — |
| `7z` | 压缩包 | readers/archive.py:111 _7z | test_errors_repro.test_encrypted_7z_requires_password | — |
| `apk` | 压缩包 | readers/archive.py:33 _zip | 无 | — |
| `bz2` | 压缩包 | readers/archive.py:288 _compressed_stream | 无 | — |
| `gz` | 压缩包 | readers/archive.py:288 _compressed_stream | test_extra_formats.test_gzip_stream_preview | — |
| `iso` | 压缩包 | readers/archive.py:190 _iso | test_extra_formats.test_iso9660_listing_and_member | — |
| `jar` | 压缩包 | readers/archive.py:33 _zip | 无 | — |
| `rar` | 压缩包 | readers/archive.py:158 _rar | 无 | — |
| `tar` | 压缩包 | readers/archive.py:86 _tar | test_extra_formats.test_tar_member_content | — |
| `whl` | 压缩包 | readers/archive.py:33 _zip | 无 | — |
| `xz` | 压缩包 | readers/archive.py:288 _compressed_stream | 无 | — |
| `zip` | 压缩包 | readers/archive.py:49 _zip | test_read.test_zip_listing_and_member | — |
| `ass` | 字幕 | readers/misc.py SubtitleReader | 无 | — |
| `lrc` | 字幕 | readers/misc.py SubtitleReader | 无 | — |
| `srt` | 字幕 | readers/misc.py SubtitleReader | test_storyboard.test_subtitles_align_to_cells（间接） | — |
| `ssa` | 字幕 | readers/misc.py SubtitleReader | 无 | — |
| `vtt` | 字幕 | readers/misc.py SubtitleReader | 无 | — |
| `eml` | 邮件 | readers/misc.py EmailReader | 无 | — |
| `mbox` | 邮件 | readers/misc.py EmailReader._mbox | test_extra_formats.test_mbox_parses_all_messages | — |
| `msg` | 邮件 | readers/misc.py EmailReader._msg | 无 | — |
| `ics` | 日历联系人 | readers/misc.py CalendarReader | 无 | — |
| `vcf` | 日历联系人 | readers/misc.py CalendarReader | 无 | — |
| `otf` | 字体 | readers/media.py FontReader | 无 | — |
| `ttf` | 字体 | readers/media.py FontReader | 无 | — |
| `woff` | 字体 | readers/media.py FontReader | test_extra_formats.test_woff1_name_table | — |
| `woff2` | 字体 | readers/media.py FontReader | test_extra_formats.test_woff2_name_table | — |
| `dll` | 可执行 | readers/media.py PeReader | 无 | — |
| `exe` | 可执行 | readers/media.py PeReader | 无 | — |
| `sys` | 可执行 | readers/media.py PeReader | 无 | — |

## 6. 明显缺口

### 6.1 无任何读取级断言的扩展名（81 个）

- **Office**：`docm`、`pptm`、`xlsm`
- **OpenDocument**：`odp`、`ods`、`odt`
- **旧版 Office**：`doc`、`dps`、`et`、`ppt`、`wps`、`xls`
- **文本**：`cfg`、`ini`、`log`、`properties`、`rst`
- **源码**：`c`、`cpp`、`cs`、`go`、`java`、`js`、`ps1`、`py`、`rs`、`sh`、`sql`、`ts`
- **网页**：`atom`、`htm`、`rss`、`svg`、`xml`
- **结构化数据**：`toml`、`tsv`、`yaml`
- **列式数据**：`arrow`、`feather`、`parquet`
- **电子书**：`azw3`、`cbr`、`cbz`、`fb2`、`mobi`
- **图片**：`avif`、`bmp`、`gif`、`ico`、`jpg`、`psd`、`tiff`、`webp`
- **音视频**：`avi`、`flac`、`m4a`、`mov`、`mp3`、`ogg`、`opus`、`wav`、`webm`
- **压缩包**：`apk`、`bz2`、`jar`、`rar`、`whl`、`xz`
- **字幕**：`ass`、`lrc`、`ssa`、`vtt`
- **邮件**：`eml`、`msg`
- **日历联系人**：`ics`、`vcf`
- **字体**：`otf`、`ttf`
- **可执行**：`dll`、`exe`、`sys`

### 6.2 其他结构性缺口

1. **零 fixture**：`tests/fixtures/` 不存在。现有读取测试全部在 `tempfile` 中现场构造样本，无法复用于矩阵生成器，也无法追溯「这个格式最后一次验证是什么时候」。
2. **粗粒度分类吞掉了具体格式**：`docx`/`xlsx`/`pptx`/`odt` 全都返回 `format="office"`；`mp3`/`flac`/`wav` 全都返回 `format="audio"`。L1 断言里的「`format` 等于声明值」按现状无法成立，必须先在注册表里定义具体格式 id。
3. **降级分支在开发机上不可达**：完整依赖环境 107 个测试全绿；最小依赖环境出现 1 failure + 2 errors（见第 7 节），说明降级路径并未被现有 CI 覆盖。
4. **README 声称 60+ 源码扩展名，`EXT_MAP` 实际有 63 个**（第 2 节命令 9）；但其中大量扩展名（如 `dockerfile`、`makefile`）是无点文件名，无法用 `<ext>` 规则生成 fixture，需在注册表里单独定义识别方式。

## 7. 降级环境实测（最小依赖）

```bat
python -c "import importlib.util as u;print([m for m in ['bs4','py7zr','docx','openpyxl','pptx','pymupdf','mutagen','av','pyarrow'] if not u.find_spec(m)])"
:: -> ['bs4','py7zr','docx','openpyxl','pptx','pymupdf','mutagen','av','pyarrow']

python -m unittest discover -s tests
:: -> Ran 107 tests, FAILED (failures=1, errors=2, skipped=19)
```

三个失败点（均为「缺依赖时行为与完整环境不一致」）：

| 失败用例 | 现象 | 根因（代码位置） |
|---|---|---|
| `test_errors_repro.test_encrypted_7z_requires_password` | `ModuleNotFoundError: py7zr` | 测试未做依赖跳过，缺依赖时直接 ERROR |
| `test_matrix.HtmlTest.test_html_extract` | `KeyError: 'title'` | [web.py](file:///D:/ATB/atb/readers/web.py#L49-L55) 无 bs4 的降级分支不写 `metadata["title"]` |
| `test_errors_repro.test_damaged_docx_is_e04001` | `AtbError not raised` | [office.py](file:///D:/ATB/atb/readers/office.py#L109-L119) 降级路径用正则提取，不校验 XML 合法性，吞掉了损坏文档 |

> 这解释了任务背景里的第 2 条：在装好依赖的开发机上，降级分支永远不执行，属于事实上的死代码。S4 的 minimal CI 会把它变成可执行断言。

## 8. 无法离线生成样本、S3 将标 `untested` 的格式

按任务约定，以下格式不伪造样本，S3 在矩阵中显式标 `untested` 并逐条写理由：

| 格式 | 原因 |
|---|---|
| `mobi` `azw3` | 需完整 PalmDOC/MOBI 二进制结构；手工拼头部属于伪造样本 |
| `rar` `cbr` | RAR 为专有格式，标准库与现有依赖均不能写出 |
| `msg` | OLE 复合文档，现有依赖只有读取能力（olefile），无写入能力 |
| `wps` `et` `dps` | 金山专有 OLE 格式，无离线生成器 |
| `doc` `xls` `ppt` | 旧版 OLE 二进制，现有依赖无写入能力（xlrd 只读） |
| `exe` `dll` `sys` | 需真实 PE 编译产物，不能手搓字节 |
| `ttf` `otf` `woff2` | 需 fontTools 等额外依赖，不在 `requirements.txt` 中 |
| `ico` | 仓库硬规则禁止读取/修改 `*.ico` |

三个需要在 S3 前确认的边界（见最终提问）：

- `heic` / `avif`：任务清单把它们列入「无法离线生成」，但本机实测可写出合法样本
  （`python -c "from PIL import features;print(features.check('avif'))"` → `True`；
  `pillow_heif` 已安装）。
- `cbz`：本质是 ZIP + 图片，可由标准库生成；任务清单列为不可生成。
- `iso`：`tests/test_extra_formats.py` 已用合法 ISO9660 结构构造过样本（不是改扩展名），可迁移为 fixture。

## 9. S2 开始前的结论

1. 单点真相必须按**具体格式**建模，而不是复用现有 17 个 `BaseReader.formats`；否则无法表达 `docx` 与 `xlsx` 都是 `office` 但元数据字段不同。
2. 注册表的 `reader(path, func)` 需要保留粗粒度 `format`（兼容现有 Document）并新增具体 `id`；`detect()`、`dispatch`、`formats` 输出、README 矩阵、测试全部从注册表派生。
3. 现有 26 个读取级断言可作为 S3 的起点，但样本需迁移到 `tests/fixtures/` 并固定种子/时间戳。
4. 最小依赖环境的 3 个失败必须在 S4 之前修掉（或写成明确的降级断言），否则 `requirements-minimal.txt` 的 CI 作业无法全绿。

## 10. S1.5 修复记录（2026-11-22）

S1.5 只修第 7 节的 3 个降级问题，不新增格式、不改 MCP/API：

| 文件 | 修改 | 行为变更 |
|---|---|---|
| [tests/test_errors_repro.py](file:///D:/ATB/tests/test_errors_repro.py) | 新增「缺 py7zr → `ATB-E11001`」断言；加密 7z 用例在缺依赖时明确 skip | 无（仅测试） |
| [web.py](file:///D:/ATB/atb/readers/web.py) | 无 bs4 时改用标准库 `html.parser`，补齐 title / 标题 / 段落 / 表格 / 链接与图片计数 | 有：降级路径新增 `metadata.title/links/images/tables` 与 table blocks |
| [office.py](file:///D:/ATB/atb/readers/office.py) | 降级路径校验 `word/document.xml`，损坏时抛 `ATB-E04001` | 有：损坏 docx 在无 python-docx 时由“静默返回”变为明确错误 |

修复后基线：

```bat
:: 最小依赖环境
python -m unittest discover -s tests
:: -> Ran 108 tests, OK (skipped=20)

:: 完整依赖环境
.venv\Scripts\python.exe -m unittest discover -s tests
:: -> Ran 108 tests, OK
```

> 143 的拆分（S2 会冻结进 `docs/claims_baseline.json`）：76 个属于「等 / 60+ / 任意」行的族内扩展名
> （text 9 + code 52 + binary 15），67 个是真正超出 README 声明的漂移（video 12、archive 12、audio 10、
> data 8、image 7、office 5、html 5、pe 4、ebook 2、font 1、subtitle 1）。
> 另发现 `ts` 在 README 中声称为源码，但 `EXT_MAP` 把它映射到 `video`，靠 `.ts` 内容嗅探特判回源码。

## 11. S2b：声明与结果分离

S2b 起，注册表只放声明，实跑结果只放生成物：

| 文件 | 只放 | 生成方式 |
|---|---|---|
| `atb/formats_registry.py` | `declared`、`declared_level`、`fixtures`、`external_deps`、`min_metadata_keys` | 人工维护 |
| `docs/claims_baseline.json` | 107 声明名、67 undeclared、76 族内别名、格式表块哈希、250 扩展名快照 | `python tools/freeze_baseline.py --write --note "原因"` |
| `docs/matrix.full.json` / `docs/matrix.minimal.json` | `status`、`actual_level`、`evidence`、`checked_at`、`commit`、`tool_version`、`self_sha256` | `python main.py formats --matrix --env full\|minimal` |

`status` 不再出现在注册表源码中（`Select-String -Path atb/formats_registry.py -Pattern status` 无命中）。
没有 fixture 的格式由 `fixtures == ()` 机械推导为 `untested`。

### format_id 语义

- `Document.format` 仍是粗粒度族名（`office` / `text` / `audio` …），兼容现有调用方。
- `Document.format_id` 是具体格式 id（`docx` / `txt` / `mp3` …）。
- **`format_id == ""` 不等于解析失败**：它表示该扩展名只被宽口径声明覆盖
  （「文本 等」/「源码 60+」/「未知二进制 任意」），注册表中没有具体格式条目。
  此时 `warnings` 会包含：`仅粗粒度声明（<分组>），无具体格式条目`。
  解析失败看 `ok=False` 与 `error`。
- 示例：`app.conf` → `format="text"`、`format_id=""`、
  `warnings=["仅粗粒度声明（文本 等），无具体格式条目"]`。

### L3 白名单（26 条）

只有已存在读取级断言的格式允许声明 L3，其余 81 条一律 L2：

`7z` `csv` `db` `docx` `epub` `gz` `heic` `html` `iso` `json` `jsonl` `mbox`
`md` `mkv` `mp4` `pdf` `png` `pptx` `sqlite` `srt` `tar` `txt` `woff` `woff2`
`xlsx` `zip`

### 校验命令

```bat
python tools/freeze_baseline.py --check
python main.py formats --matrix --check
:: --check 省略 --env 时自动检测当前环境（full / minimal），并打印检测结果
:: --env 只用于写入：python main.py formats --matrix --env full|minimal
```
