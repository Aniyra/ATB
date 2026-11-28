# ATB 格式矩阵

自动生成，禁止手改。数据来源：`docs/matrix.full.json` / `docs/matrix.minimal.json`。

- 分母：107 declared + 67 undeclared = 174
- resolver 变体：`mpegts`（不计入分母）
- matrix_digest: `e9e57211bffc76cf525441720ce776d88915d56b4025f81cebd67e1c9f997525`

## 口径说明

- `full` / `minimal` 列是实跑状态，`untested` 显式保留，不隐藏。
- 音频/图片的 L3 由 `heading` / `kv` / `image` 块满足；这与文档类 L3（结构 + 正文）语义不同，不要按文档结构理解。
- `mp3` / `mp4` / `png` / `jpg` 的 fixture 字节依赖 PyAV / Pillow 版本；生成器与版本见 `tests/fixtures/_make/README.md`。

## 已声明（107）

| format_id | family | declared_level | full | minimal | fixture |
|---|---|---|---|---|---|
| `pdf` | pdf | L3 | pass | degraded | tests/fixtures/pdf/sample_01.pdf |
| `docx` | office | L3 | pass | degraded | tests/fixtures/docx/sample_01.docx |
| `docm` | office | L2 | untested | untested | — |
| `xlsx` | office | L3 | pass | degraded | tests/fixtures/xlsx/sample_01.xlsx |
| `xlsm` | office | L2 | untested | untested | — |
| `pptx` | office | L3 | pass | degraded | tests/fixtures/pptx/sample_01.pptx |
| `pptm` | office | L2 | untested | untested | — |
| `odt` | office | L2 | untested | untested | — |
| `ods` | office | L2 | untested | untested | — |
| `odp` | office | L2 | untested | untested | — |
| `doc` | office | L2 | untested | untested | — |
| `xls` | office | L2 | untested | untested | — |
| `ppt` | office | L2 | untested | untested | — |
| `wps` | office | L2 | untested | untested | — |
| `et` | office | L2 | untested | untested | — |
| `dps` | office | L2 | untested | untested | — |
| `txt` | text | L3 | pass | pass | tests/fixtures/txt/sample_01.txt |
| `md` | text | L3 | pass | pass | tests/fixtures/md/sample_01.md |
| `rst` | text | L2 | untested | untested | — |
| `log` | text | L2 | untested | untested | — |
| `ini` | text | L2 | untested | untested | — |
| `cfg` | text | L2 | untested | untested | — |
| `properties` | text | L2 | untested | untested | — |
| `py` | code | L2 | untested | untested | — |
| `js` | code | L2 | untested | untested | — |
| `typescript` | code | L2 | untested | untested | — |
| `java` | code | L2 | untested | untested | — |
| `go` | code | L2 | untested | untested | — |
| `rs` | code | L2 | untested | untested | — |
| `c` | code | L2 | untested | untested | — |
| `cpp` | code | L2 | untested | untested | — |
| `cs` | code | L2 | untested | untested | — |
| `sql` | code | L2 | untested | untested | — |
| `sh` | code | L2 | untested | untested | — |
| `ps1` | code | L2 | untested | untested | — |
| `html` | html | L3 | pass | pass | tests/fixtures/html/sample_01.html |
| `htm` | html | L2 | untested | untested | — |
| `xml` | html | L2 | untested | untested | — |
| `svg` | html | L2 | untested | untested | — |
| `rss` | html | L2 | untested | untested | — |
| `atom` | html | L2 | untested | untested | — |
| `json` | data | L3 | pass | pass | tests/fixtures/json/sample_01.json |
| `jsonl` | data | L3 | pass | pass | tests/fixtures/jsonl/sample_01.jsonl |
| `yaml` | data | L2 | pass | pass | tests/fixtures/yaml/sample_01.yaml |
| `toml` | data | L2 | untested | untested | — |
| `csv` | data | L3 | pass | pass | tests/fixtures/csv/sample_01.csv |
| `tsv` | data | L2 | untested | untested | — |
| `sqlite` | data | L3 | pass | pass | tests/fixtures/sqlite/sample_01.sqlite |
| `db` | data | L3 | untested | untested | — |
| `parquet` | data | L2 | untested | untested | — |
| `arrow` | data | L2 | untested | untested | — |
| `feather` | data | L2 | untested | untested | — |
| `epub` | ebook | L3 | untested | untested | — |
| `mobi` | ebook | L2 | untested | untested | — |
| `azw3` | ebook | L2 | untested | untested | — |
| `fb2` | ebook | L2 | untested | untested | — |
| `cbz` | ebook | L2 | untested | untested | — |
| `cbr` | ebook | L2 | untested | untested | — |
| `png` | image | L3 | pass | pass | tests/fixtures/png/sample_01.png |
| `jpg` | image | L2 | pass | pass | tests/fixtures/jpg/sample_01.jpg |
| `webp` | image | L2 | untested | untested | — |
| `gif` | image | L2 | untested | untested | — |
| `tiff` | image | L2 | untested | untested | — |
| `bmp` | image | L2 | untested | untested | — |
| `heic` | image | L3 | untested | untested | — |
| `avif` | image | L2 | untested | untested | — |
| `psd` | image | L2 | untested | untested | — |
| `ico` | image | L2 | untested | untested | — |
| `mp3` | audio | L2 | pass | degraded | tests/fixtures/mp3/sample_01.mp3 |
| `flac` | audio | L2 | untested | untested | — |
| `wav` | audio | L2 | pass | degraded | tests/fixtures/wav/sample_01.wav |
| `m4a` | audio | L2 | untested | untested | — |
| `ogg` | audio | L2 | untested | untested | — |
| `opus` | audio | L2 | untested | untested | — |
| `mp4` | video | L3 | pass | degraded | tests/fixtures/mp4/sample_01.mp4 |
| `mkv` | video | L3 | untested | untested | — |
| `avi` | video | L2 | untested | untested | — |
| `mov` | video | L2 | untested | untested | — |
| `webm` | video | L2 | untested | untested | — |
| `zip` | archive | L3 | pass | pass | tests/fixtures/zip/sample_01.zip |
| `7z` | archive | L3 | untested | untested | — |
| `rar` | archive | L2 | untested | untested | — |
| `tar` | archive | L3 | untested | untested | — |
| `gz` | archive | L3 | untested | untested | — |
| `bz2` | archive | L2 | untested | untested | — |
| `xz` | archive | L2 | untested | untested | — |
| `jar` | archive | L2 | untested | untested | — |
| `apk` | archive | L2 | untested | untested | — |
| `whl` | archive | L2 | untested | untested | — |
| `iso` | archive | L3 | untested | untested | — |
| `srt` | subtitle | L3 | pass | pass | tests/fixtures/srt/sample_01.srt |
| `vtt` | subtitle | L2 | untested | untested | — |
| `ass` | subtitle | L2 | untested | untested | — |
| `ssa` | subtitle | L2 | untested | untested | — |
| `lrc` | subtitle | L2 | untested | untested | — |
| `eml` | email | L2 | pass | pass | tests/fixtures/eml/sample_01.eml |
| `msg` | email | L2 | untested | untested | — |
| `mbox` | email | L3 | untested | untested | — |
| `ics` | calendar | L2 | untested | untested | — |
| `vcf` | calendar | L2 | untested | untested | — |
| `ttf` | font | L2 | untested | untested | — |
| `otf` | font | L2 | untested | untested | — |
| `woff` | font | L3 | untested | untested | — |
| `woff2` | font | L3 | untested | untested | — |
| `exe` | pe | L2 | untested | untested | — |
| `dll` | pe | L2 | untested | untested | — |
| `sys` | pe | L2 | untested | untested | — |

## 未声明（67）

| format_id | family | declared_level | full | minimal | fixture |
|---|---|---|---|---|---|
| `3g2` | video | — | untested | untested | — |
| `3gp` | video | — | untested | untested | — |
| `aab` | archive | — | untested | untested | — |
| `aac` | audio | — | untested | untested | — |
| `aif` | audio | — | untested | untested | — |
| `aiff` | audio | — | untested | untested | — |
| `amr` | audio | — | untested | untested | — |
| `ape` | audio | — | untested | untested | — |
| `arj` | archive | — | untested | untested | — |
| `azw` | ebook | — | untested | untested | — |
| `cab` | archive | — | untested | untested | — |
| `cpl` | pe | — | untested | untested | — |
| `db3` | data | — | untested | untested | — |
| `djvu` | ebook | — | untested | untested | — |
| `dotx` | office | — | untested | untested | — |
| `ear` | archive | — | untested | untested | — |
| `egg` | archive | — | untested | untested | — |
| `eot` | font | — | untested | untested | — |
| `flv` | video | — | untested | untested | — |
| `geojson` | data | — | untested | untested | — |
| `heif` | image | — | untested | untested | — |
| `icns` | image | — | untested | untested | — |
| `ipynb` | data | — | untested | untested | — |
| `jfif` | image | — | untested | untested | — |
| `jpe` | image | — | untested | untested | — |
| `jpeg` | image | — | untested | untested | — |
| `json5` | data | — | untested | untested | — |
| `jxl` | image | — | untested | untested | — |
| `lzh` | archive | — | untested | untested | — |
| `m2ts` | video | — | untested | untested | — |
| `m4v` | video | — | untested | untested | — |
| `mid` | audio | — | untested | untested | — |
| `midi` | audio | — | untested | untested | — |
| `mpeg` | video | — | untested | untested | — |
| `mpg` | video | — | untested | untested | — |
| `msi` | pe | — | untested | untested | — |
| `ndjson` | data | — | untested | untested | — |
| `nupkg` | archive | — | untested | untested | — |
| `ocx` | pe | — | untested | untested | — |
| `oga` | audio | — | untested | untested | — |
| `ogv` | video | — | untested | untested | — |
| `plist` | html | — | untested | untested | — |
| `potx` | office | — | untested | untested | — |
| `psv` | data | — | untested | untested | — |
| `rm` | video | — | untested | untested | — |
| `rmvb` | video | — | untested | untested | — |
| `rtf` | office | — | untested | untested | — |
| `scr` | pe | — | untested | untested | — |
| `shtml` | html | — | untested | untested | — |
| `sqlite3` | data | — | untested | untested | — |
| `sub` | subtitle | — | untested | untested | — |
| `tbz2` | archive | — | untested | untested | — |
| `tgz` | archive | — | untested | untested | — |
| `tif` | image | — | untested | untested | — |
| `txz` | archive | — | untested | untested | — |
| `vob` | video | — | untested | untested | — |
| `vsix` | archive | — | untested | untested | — |
| `war` | archive | — | untested | untested | — |
| `wma` | audio | — | untested | untested | — |
| `wmv` | video | — | untested | untested | — |
| `wv` | audio | — | untested | untested | — |
| `xhtml` | html | — | untested | untested | — |
| `xltm` | office | — | untested | untested | — |
| `xltx` | office | — | untested | untested | — |
| `xsl` | html | — | untested | untested | — |
| `xslt` | html | — | untested | untested | — |
| `yml` | data | — | untested | untested | — |
