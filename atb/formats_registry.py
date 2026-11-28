# -*- coding: utf-8 -*-
"""格式注册表：ATB 的单一事实来源（S2b）。

主键是 ``format_id``；本文件只放声明，不放实跑结果：
  - ``declared``      ：是否在 README「支持的格式」中显式声明（冻结于 docs/claims_baseline.json）
  - ``declared_level``：L1 / L2 / L3；L3 只允许出现在 L3_ALLOWED 白名单内
  - ``fixtures``      ：为空即表示该格式没有任何可执行样本

实跑结果（pass / degraded / fail / untested）由 ``atb/matrix.py`` 生成到
``docs/matrix.full.json`` 与 ``docs/matrix.minimal.json``，不得写回本文件。

``family`` 是兼容层：现有 Document.format / detect() / readers 仍使用粗粒度族名
（pdf / office / html / data / text / code / image / audio / video / archive ...）。
`format_id` 只增不改，用于 L1 断言与矩阵。

扩展名 ``.ts`` 是 1:N：文本内容 -> typescript（code），否则 -> mpegts（video）。
``mpegts`` 是 resolver 变体，不进入 107+67 矩阵分母。
"""

from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Tuple


@dataclass(frozen=True)
class FormatSpec:
    id: str
    extensions: Tuple[str, ...]
    family: str
    reader: str
    declared: bool
    declared_level: Optional[str]  # L1 / L2 / L3 / None（undeclared）
    error_category: str            # E0x
    external_deps: Tuple[str, ...]
    degradation_note: str
    fixtures: Tuple[str, ...]
    min_metadata_keys: Tuple[str, ...]
    magic: Tuple[str, ...] = ()
    note: str = ""


# 只有在 tests/ 中已有读取级断言的格式才允许声明 L3；其余一律 L2。
L3_ALLOWED = frozenset({
    "7z", "csv", "db", "docx", "epub", "gz", "heic", "html", "iso", "json",
    "jsonl", "mbox", "md", "mkv", "mp4", "pdf", "png", "pptx", "sqlite", "srt",
    "tar", "txt", "woff", "woff2", "xlsx", "zip",
})

# 包名 -> import 名。依赖可用性判断只在本文件声明，matrix.py 不承载 import 知识。
DEP_MODULES = {
    "python-docx": "docx",
    "python-pptx": "pptx",
    "pillow": "PIL",
    "pillow-heif": "pillow_heif",
    "beautifulsoup4": "bs4",
    "pyyaml": "yaml",
    "pymupdf": "pymupdf",
    "py7zr": "py7zr",
    "rarfile": "rarfile",
    "mutagen": "mutagen",
    "av": "av",
    "pyarrow": "pyarrow",
    "odfpy": "odf",
    "olefile": "olefile",
    "xlrd": "xlrd",
    "striprtf": "striprtf",
    "brotli": "brotli",
}

# 已登记 fixture 的格式；S3 分批追加。路径相对仓库根目录。
FIXTURES = {
    "pdf": ("tests/fixtures/pdf/sample_01.pdf",),
    "docx": ("tests/fixtures/docx/sample_01.docx",),
    "xlsx": ("tests/fixtures/xlsx/sample_01.xlsx",),
    "pptx": ("tests/fixtures/pptx/sample_01.pptx",),
    "zip": ("tests/fixtures/zip/sample_01.zip",),
    "txt": ("tests/fixtures/txt/sample_01.txt",),
    "md": ("tests/fixtures/md/sample_01.md",),
    "csv": ("tests/fixtures/csv/sample_01.csv",),
    "json": ("tests/fixtures/json/sample_01.json",),
    "jsonl": ("tests/fixtures/jsonl/sample_01.jsonl",),
    "yaml": ("tests/fixtures/yaml/sample_01.yaml",),
    "html": ("tests/fixtures/html/sample_01.html",),
    "png": ("tests/fixtures/png/sample_01.png",),
    "jpg": ("tests/fixtures/jpg/sample_01.jpg",),
    "mp3": ("tests/fixtures/mp3/sample_01.mp3",),
    "mp4": ("tests/fixtures/mp4/sample_01.mp4",),
    "wav": ("tests/fixtures/wav/sample_01.wav",),
    "sqlite": ("tests/fixtures/sqlite/sample_01.sqlite",),
    "eml": ("tests/fixtures/eml/sample_01.eml",),
    "srt": ("tests/fixtures/srt/sample_01.srt",),
}


# id, extensions, family, reader, error, deps, min_keys, degradation_note
_DECLARED = (
    ('pdf', ('pdf',), 'pdf', 'pdf.pymupdf', 'E05', ('pymupdf',), ('pages',), ''),
    ('docx', ('docx',), 'office', 'office.docx', 'E04', ('python-docx',), ('paragraphs',), '缺 python-docx 时仅提取段落文本，表格/样式丢失'),
    ('docm', ('docm',), 'office', 'office.docx', 'E04', ('python-docx',), ('paragraphs',), '同 docx；宏不执行'),
    ('xlsx', ('xlsx',), 'office', 'office.xlsx', 'E04', ('openpyxl',), ('sheets',), ''),
    ('xlsm', ('xlsm',), 'office', 'office.xlsx', 'E04', ('openpyxl',), ('sheets',), '同 xlsx；宏不执行'),
    ('pptx', ('pptx',), 'office', 'office.pptx', 'E04', ('python-pptx',), ('slides',), ''),
    ('pptm', ('pptm',), 'office', 'office.pptx', 'E04', ('python-pptx',), ('slides',), '同 pptx；宏不执行'),
    ('odt', ('odt',), 'office', 'office.odf', 'E04', ('odfpy',), (), ''),
    ('ods', ('ods',), 'office', 'office.odf', 'E04', ('odfpy',), (), ''),
    ('odp', ('odp',), 'office', 'office.odf', 'E04', ('odfpy',), (), ''),
    ('doc', ('doc',), 'office', 'office.ole', 'E04', ('olefile',), (), '旧版 OLE，仅字符串提取；建议先转 docx'),
    ('xls', ('xls',), 'office', 'office.xls', 'E04', ('xlrd',), (), '旧版 XLS；建议先转 xlsx'),
    ('ppt', ('ppt',), 'office', 'office.ole', 'E04', ('olefile',), (), '旧版 OLE，仅字符串提取'),
    ('wps', ('wps',), 'office', 'office.ole', 'E04', ('olefile',), (), '金山专有 OLE，仅字符串提取'),
    ('et', ('et',), 'office', 'office.ole', 'E04', ('olefile',), (), '金山专有 OLE，仅字符串提取'),
    ('dps', ('dps',), 'office', 'office.ole', 'E04', ('olefile',), (), '金山专有 OLE，仅字符串提取'),
    ('txt', ('txt',), 'text', 'text.plain', 'E03', (), ('encoding',), ''),
    ('md', ('md',), 'text', 'text.plain', 'E03', (), ('encoding',), 'Markdown 结构还原'),
    ('rst', ('rst',), 'text', 'text.plain', 'E03', (), ('encoding',), ''),
    ('log', ('log',), 'text', 'text.plain', 'E03', (), ('encoding',), ''),
    ('ini', ('ini',), 'text', 'text.plain', 'E03', (), ('encoding',), ''),
    ('cfg', ('cfg',), 'text', 'text.plain', 'E03', (), ('encoding',), ''),
    ('properties', ('properties',), 'text', 'text.plain', 'E03', (), ('encoding',), ''),
    ('py', ('py',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('js', ('js',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('typescript', ('ts',), 'code', 'text.plain', 'E03', (), ('encoding',), '.ts 内容为文本时按 TypeScript；否则按 MPEG-TS'),
    ('java', ('java',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('go', ('go',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('rs', ('rs',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('c', ('c',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('cpp', ('cpp',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('cs', ('cs',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('sql', ('sql',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('sh', ('sh',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('ps1', ('ps1',), 'code', 'text.plain', 'E03', (), ('encoding',), ''),
    ('html', ('html',), 'html', 'web.html', 'E03', ('beautifulsoup4', 'lxml'), ('title',), '缺 beautifulsoup4 时使用标准库结构化降级'),
    ('htm', ('htm',), 'html', 'web.html', 'E03', ('beautifulsoup4', 'lxml'), ('title',), '缺 beautifulsoup4 时使用标准库结构化降级'),
    ('xml', ('xml',), 'html', 'web.xml', 'E03', ('beautifulsoup4', 'lxml'), ('root',), ''),
    ('svg', ('svg',), 'html', 'web.html', 'E03', ('beautifulsoup4', 'lxml'), ('title',), 'SVG 按 HTML/XML 文本抽取'),
    ('rss', ('rss',), 'html', 'web.xml', 'E03', ('beautifulsoup4', 'lxml'), ('root',), ''),
    ('atom', ('atom',), 'html', 'web.xml', 'E03', ('beautifulsoup4', 'lxml'), ('root',), ''),
    ('json', ('json',), 'data', 'data.json', 'E08', (), ('type',), ''),
    ('jsonl', ('jsonl',), 'data', 'data.jsonl', 'E08', (), ('records',), ''),
    ('yaml', ('yaml',), 'data', 'data.yaml', 'E08', ('pyyaml',), ('type',), ''),
    ('toml', ('toml',), 'data', 'data.toml', 'E08', (), ('type',), ''),
    ('csv', ('csv',), 'data', 'data.csv', 'E08', (), ('rows', 'columns'), ''),
    ('tsv', ('tsv',), 'data', 'data.csv', 'E08', (), ('rows', 'columns'), ''),
    ('sqlite', ('sqlite',), 'data', 'data.sqlite', 'E08', (), ('tables',), ''),
    ('db', ('db',), 'data', 'data.sqlite', 'E08', (), ('tables',), ''),
    ('parquet', ('parquet',), 'data', 'data.parquet', 'E08', ('pyarrow',), ('rows',), '缺 pyarrow 时抛 ATB-E11001'),
    ('arrow', ('arrow',), 'data', 'data.parquet', 'E08', ('pyarrow',), ('rows',), '缺 pyarrow 时抛 ATB-E11001'),
    ('feather', ('feather',), 'data', 'data.parquet', 'E08', ('pyarrow',), ('rows',), '缺 pyarrow 时抛 ATB-E11001'),
    ('epub', ('epub',), 'ebook', 'web.epub', 'E04', ('beautifulsoup4',), ('chapters',), ''),
    ('mobi', ('mobi',), 'ebook', 'web.mobi', 'E04', ('beautifulsoup4',), (), '仅头部元数据，正文需 Calibre 转换为 EPUB/TXT'),
    ('azw3', ('azw3',), 'ebook', 'web.mobi', 'E04', ('beautifulsoup4',), (), '仅头部元数据，正文需 Calibre 转换为 EPUB/TXT'),
    ('fb2', ('fb2',), 'ebook', 'web.fb2', 'E04', ('beautifulsoup4',), ('title',), ''),
    ('cbz', ('cbz',), 'ebook', 'archive.zip', 'E04', ('beautifulsoup4',), ('entries',), '漫画容器，按 ZIP 列目录'),
    ('cbr', ('cbr',), 'ebook', 'archive.rar', 'E04', ('rarfile',), ('entries',), '漫画容器，列目录不需 unrar'),
    ('png', ('png',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), ''),
    ('jpg', ('jpg',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), ''),
    ('webp', ('webp',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), ''),
    ('gif', ('gif',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), ''),
    ('tiff', ('tiff',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), ''),
    ('bmp', ('bmp',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), ''),
    ('heic', ('heic',), 'image', 'media.image', 'E06', ('pillow', 'pillow-heif'), ('width', 'height'), '需要 pillow-heif'),
    ('avif', ('avif',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), '取决于 Pillow 是否编译 AVIF'),
    ('psd', ('psd',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), 'Pillow PsdImagePlugin'),
    ('ico', ('ico',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), 'Pillow IcoImagePlugin'),
    ('mp3', ('mp3',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), ''),
    ('flac', ('flac',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), ''),
    ('wav', ('wav',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), ''),
    ('m4a', ('m4a',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), ''),
    ('ogg', ('ogg',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), ''),
    ('opus', ('opus',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'Ogg Opus'),
    ('mp4', ('mp4',), 'video', 'video.frames', 'E06', ('av',), ('duration',), ''),
    ('mkv', ('mkv',), 'video', 'video.frames', 'E06', ('av',), ('duration',), ''),
    ('avi', ('avi',), 'video', 'video.frames', 'E06', ('av',), ('duration',), ''),
    ('mov', ('mov',), 'video', 'video.frames', 'E06', ('av',), ('duration',), ''),
    ('webm', ('webm',), 'video', 'video.frames', 'E06', ('av',), ('duration',), ''),
    ('zip', ('zip',), 'archive', 'archive.zip', 'E07', (), ('entries',), ''),
    ('7z', ('7z',), 'archive', 'archive.7z', 'E07', ('py7zr',), ('entries',), '缺 py7zr 时抛 ATB-E11001'),
    ('rar', ('rar',), 'archive', 'archive.rar', 'E07', ('rarfile',), ('entries',), '列目录不需 unrar'),
    ('tar', ('tar',), 'archive', 'archive.tar', 'E07', (), ('entries',), ''),
    ('gz', ('gz',), 'archive', 'archive.stream', 'E07', (), ('uncompressed_size',), ''),
    ('bz2', ('bz2',), 'archive', 'archive.stream', 'E07', (), ('uncompressed_size',), ''),
    ('xz', ('xz',), 'archive', 'archive.stream', 'E07', (), ('uncompressed_size',), ''),
    ('jar', ('jar',), 'archive', 'archive.zip', 'E07', (), ('entries',), 'ZIP 容器'),
    ('apk', ('apk',), 'archive', 'archive.zip', 'E07', (), ('entries',), 'ZIP 容器'),
    ('whl', ('whl',), 'archive', 'archive.zip', 'E07', (), ('entries',), 'ZIP 容器'),
    ('iso', ('iso',), 'archive', 'archive.iso', 'E07', (), ('filesystem',), '只读 ISO9660 目录'),
    ('srt', ('srt',), 'subtitle', 'misc.subtitle', 'E03', (), ('cues',), ''),
    ('vtt', ('vtt',), 'subtitle', 'misc.subtitle', 'E03', (), ('cues',), ''),
    ('ass', ('ass',), 'subtitle', 'misc.subtitle', 'E03', (), ('cues',), ''),
    ('ssa', ('ssa',), 'subtitle', 'misc.subtitle', 'E03', (), ('cues',), ''),
    ('lrc', ('lrc',), 'subtitle', 'misc.subtitle', 'E03', (), ('cues',), ''),
    ('eml', ('eml',), 'email', 'misc.email', 'E04', (), ('subject',), ''),
    ('msg', ('msg',), 'email', 'misc.email', 'E04', ('olefile',), (), 'OLE 邮件，元数据提取'),
    ('mbox', ('mbox',), 'email', 'misc.email', 'E04', (), ('messages',), ''),
    ('ics', ('ics',), 'calendar', 'misc.calendar', 'E03', (), ('events',), ''),
    ('vcf', ('vcf',), 'calendar', 'misc.calendar', 'E03', (), ('name',), ''),
    ('ttf', ('ttf',), 'font', 'media.font', 'E06', (), ('container',), ''),
    ('otf', ('otf',), 'font', 'media.font', 'E06', (), ('container',), ''),
    ('woff', ('woff',), 'font', 'media.font', 'E06', (), ('container',), ''),
    ('woff2', ('woff2',), 'font', 'media.font', 'E06', ('brotli',), ('container',), 'name 表需要 brotli'),
    ('exe', ('exe',), 'pe', 'media.pe', 'E06', (), ('machine',), ''),
    ('dll', ('dll',), 'pe', 'media.pe', 'E06', (), ('machine',), ''),
    ('sys', ('sys',), 'pe', 'media.pe', 'E06', (), ('machine',), ''),
)

# README 未声明、但 EXT_MAP 已接受的扩展名（67 条，单列）
_UNDECLARED = (
    ('3g2', ('3g2',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('3gp', ('3gp',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('aab', ('aab',), 'archive', 'archive.zip', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('aac', ('aac',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('aif', ('aif',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('aiff', ('aiff',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('amr', ('amr',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('ape', ('ape',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('arj', ('arj',), 'archive', 'misc.binary', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('azw', ('azw',), 'ebook', 'web.mobi', 'E04', ('beautifulsoup4',), (), 'README 未声明；EXT_MAP 已接受'),
    ('cab', ('cab',), 'archive', 'misc.binary', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('cpl', ('cpl',), 'pe', 'media.pe', 'E06', (), ('machine',), 'README 未声明；EXT_MAP 已接受'),
    ('db3', ('db3',), 'data', 'data.sqlite', 'E08', (), ('tables',), 'README 未声明；EXT_MAP 已接受'),
    ('djvu', ('djvu',), 'ebook', 'web.mobi', 'E04', ('beautifulsoup4',), (), 'README 未声明；EXT_MAP 已接受'),
    ('dotx', ('dotx',), 'office', 'office.docx', 'E04', ('python-docx',), (), 'README 未声明；EXT_MAP 已接受'),
    ('ear', ('ear',), 'archive', 'archive.zip', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('egg', ('egg',), 'archive', 'archive.zip', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('eot', ('eot',), 'font', 'media.font', 'E06', (), ('container',), 'README 未声明；EXT_MAP 已接受'),
    ('flv', ('flv',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('geojson', ('geojson',), 'data', 'data.json', 'E08', (), ('type',), 'README 未声明；EXT_MAP 已接受'),
    ('heif', ('heif',), 'image', 'media.image', 'E06', ('pillow', 'pillow-heif'), ('width', 'height'), 'README 未声明；EXT_MAP 已接受'),
    ('icns', ('icns',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), 'README 未声明；EXT_MAP 已接受'),
    ('ipynb', ('ipynb',), 'data', 'data.ipynb', 'E08', (), (), 'README 未声明；EXT_MAP 已接受'),
    ('jfif', ('jfif',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), 'README 未声明；EXT_MAP 已接受'),
    ('jpe', ('jpe',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), 'README 未声明；EXT_MAP 已接受'),
    ('jpeg', ('jpeg',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), 'README 未声明；EXT_MAP 已接受'),
    ('json5', ('json5',), 'data', 'data.json', 'E08', (), ('type',), 'README 未声明；EXT_MAP 已接受'),
    ('jxl', ('jxl',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), 'Pillow 对 JPEG XL 支持取决于编译选项'),
    ('lzh', ('lzh',), 'archive', 'misc.binary', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('m2ts', ('m2ts',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('m4v', ('m4v',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('mid', ('mid',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('midi', ('midi',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('mpeg', ('mpeg',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('mpg', ('mpg',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('msi', ('msi',), 'pe', 'media.pe', 'E06', (), ('machine',), 'README 未声明；EXT_MAP 已接受'),
    ('ndjson', ('ndjson',), 'data', 'data.jsonl', 'E08', (), ('records',), 'README 未声明；EXT_MAP 已接受'),
    ('nupkg', ('nupkg',), 'archive', 'archive.zip', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('ocx', ('ocx',), 'pe', 'media.pe', 'E06', (), ('machine',), 'README 未声明；EXT_MAP 已接受'),
    ('oga', ('oga',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('ogv', ('ogv',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('plist', ('plist',), 'html', 'web.xml', 'E03', ('beautifulsoup4', 'lxml'), ('title',), 'README 未声明；EXT_MAP 已接受'),
    ('potx', ('potx',), 'office', 'office.pptx', 'E04', ('python-pptx',), (), 'README 未声明；EXT_MAP 已接受'),
    ('psv', ('psv',), 'data', 'data.csv', 'E08', (), ('rows', 'columns'), 'README 未声明；EXT_MAP 已接受'),
    ('rm', ('rm',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('rmvb', ('rmvb',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('rtf', ('rtf',), 'office', 'office.rtf', 'E04', ('striprtf',), (), 'README 未声明；EXT_MAP 已接受'),
    ('scr', ('scr',), 'pe', 'media.pe', 'E06', (), ('machine',), 'README 未声明；EXT_MAP 已接受'),
    ('shtml', ('shtml',), 'html', 'web.html', 'E03', ('beautifulsoup4',), ('title',), 'README 未声明；EXT_MAP 已接受'),
    ('sqlite3', ('sqlite3',), 'data', 'data.sqlite', 'E08', (), ('tables',), 'README 未声明；EXT_MAP 已接受'),
    ('sub', ('sub',), 'subtitle', 'misc.subtitle', 'E03', (), ('cues',), 'README 未声明；EXT_MAP 已接受'),
    ('tbz2', ('tbz2',), 'archive', 'archive.stream', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('tgz', ('tgz',), 'archive', 'archive.stream', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('tif', ('tif',), 'image', 'media.image', 'E06', ('pillow',), ('width', 'height'), 'README 未声明；EXT_MAP 已接受'),
    ('txz', ('txz',), 'archive', 'archive.stream', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('vob', ('vob',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('vsix', ('vsix',), 'archive', 'archive.zip', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('war', ('war',), 'archive', 'archive.zip', 'E07', (), ('entries',), 'README 未声明；EXT_MAP 已接受'),
    ('wma', ('wma',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('wmv', ('wmv',), 'video', 'video.frames', 'E06', ('av',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('wv', ('wv',), 'audio', 'media.audio', 'E06', ('mutagen',), ('duration',), 'README 未声明；EXT_MAP 已接受'),
    ('xhtml', ('xhtml',), 'html', 'web.html', 'E03', ('beautifulsoup4',), ('title',), 'README 未声明；EXT_MAP 已接受'),
    ('xltm', ('xltm',), 'office', 'office.xlsx', 'E04', ('openpyxl',), (), 'README 未声明；EXT_MAP 已接受'),
    ('xltx', ('xltx',), 'office', 'office.xlsx', 'E04', ('openpyxl',), (), 'README 未声明；EXT_MAP 已接受'),
    ('xsl', ('xsl',), 'html', 'web.xml', 'E03', ('beautifulsoup4', 'lxml'), ('title',), 'README 未声明；EXT_MAP 已接受'),
    ('xslt', ('xslt',), 'html', 'web.xml', 'E03', ('beautifulsoup4', 'lxml'), ('title',), 'README 未声明；EXT_MAP 已接受'),
    ('yml', ('yml',), 'data', 'data.yaml', 'E08', ('pyyaml',), ('type',), 'README 未声明；EXT_MAP 已接受'),
)

# 「等 / 60+ / 任意」行族内扩展名（76 条）：不单独进矩阵，只保留映射
_ALIASES = (
    ('conf', 'text', '文本 等'),
    ('editorconfig', 'text', '文本 等'),
    ('env', 'text', '文本 等'),
    ('gitignore', 'text', '文本 等'),
    ('license', 'text', '文本 等'),
    ('markdown', 'text', '文本 等'),
    ('mdx', 'text', '文本 等'),
    ('readme', 'text', '文本 等'),
    ('text', 'text', '文本 等'),
    ('asm', 'code', '源码 60+'),
    ('astro', 'code', '源码 60+'),
    ('bash', 'code', '源码 60+'),
    ('bat', 'code', '源码 60+'),
    ('bib', 'code', '源码 60+'),
    ('cc', 'code', '源码 60+'),
    ('cjs', 'code', '源码 60+'),
    ('cmake', 'code', '源码 60+'),
    ('cmd', 'code', '源码 60+'),
    ('css', 'code', '源码 60+'),
    ('cxx', 'code', '源码 60+'),
    ('dart', 'code', '源码 60+'),
    ('dockerfile', 'code', '源码 60+'),
    ('fish', 'code', '源码 60+'),
    ('gradle', 'code', '源码 60+'),
    ('h', 'code', '源码 60+'),
    ('hh', 'code', '源码 60+'),
    ('hpp', 'code', '源码 60+'),
    ('jsx', 'code', '源码 60+'),
    ('kt', 'code', '源码 60+'),
    ('kts', 'code', '源码 60+'),
    ('less', 'code', '源码 60+'),
    ('lua', 'code', '源码 60+'),
    ('m', 'code', '源码 60+'),
    ('makefile', 'code', '源码 60+'),
    ('mjs', 'code', '源码 60+'),
    ('mk', 'code', '源码 60+'),
    ('mm', 'code', '源码 60+'),
    ('php', 'code', '源码 60+'),
    ('pl', 'code', '源码 60+'),
    ('pm', 'code', '源码 60+'),
    ('proto', 'code', '源码 60+'),
    ('psm1', 'code', '源码 60+'),
    ('pyi', 'code', '源码 60+'),
    ('pyw', 'code', '源码 60+'),
    ('r', 'code', '源码 60+'),
    ('rb', 'code', '源码 60+'),
    ('s', 'code', '源码 60+'),
    ('sass', 'code', '源码 60+'),
    ('scala', 'code', '源码 60+'),
    ('scss', 'code', '源码 60+'),
    ('styl', 'code', '源码 60+'),
    ('sv', 'code', '源码 60+'),
    ('svelte', 'code', '源码 60+'),
    ('swift', 'code', '源码 60+'),
    ('tex', 'code', '源码 60+'),
    ('tsx', 'code', '源码 60+'),
    ('v', 'code', '源码 60+'),
    ('vhd', 'code', '源码 60+'),
    ('vhdl', 'code', '源码 60+'),
    ('vue', 'code', '源码 60+'),
    ('zsh', 'code', '源码 60+'),
    ('a', 'binary', '未知二进制 任意'),
    ('bin', 'binary', '未知二进制 任意'),
    ('class', 'binary', '未知二进制 任意'),
    ('dat', 'binary', '未知二进制 任意'),
    ('dex', 'binary', '未知二进制 任意'),
    ('dylib', 'binary', '未知二进制 任意'),
    ('elf', 'binary', '未知二进制 任意'),
    ('img', 'binary', '未知二进制 任意'),
    ('lib', 'binary', '未知二进制 任意'),
    ('o', 'binary', '未知二进制 任意'),
    ('obj', 'binary', '未知二进制 任意'),
    ('pyc', 'binary', '未知二进制 任意'),
    ('pyd', 'binary', '未知二进制 任意'),
    ('so', 'binary', '未知二进制 任意'),
    ('wasm', 'binary', '未知二进制 任意'),
)

# .ts 的第二个候选：仅由 resolver 使用，不进入 107+67 分母
_VARIANTS = {
    "mpegts": FormatSpec(
        id="mpegts", extensions=("ts",), family="video", reader="video.frames",
        declared=False, declared_level=None, error_category="E06",
        external_deps=("av",), degradation_note="",
        fixtures=(), min_metadata_keys=("duration",),
        note="扩展名 .ts 在非文本内容时按 MPEG-TS 处理",
    ),
}

_MAGIC = {
    '7z': ('377abcaf271c',),
    'bmp': ('424d',),
    'bz2': ('425a68',),
    'dll': ('4d5a',),
    'exe': ('4d5a',),
    'flac': ('664c6143',),
    'gif': ('47494638',),
    'gz': ('1f8b',),
    'jpg': ('ffd8ff',),
    'mkv': ('1a45dfa3',),
    'mp3': ('494433', 'fffb', 'fff3'),
    'ogg': ('4f676753',),
    'otf': ('4f54544f',),
    'parquet': ('50415231',),
    'pdf': ('25504446',),
    'png': ('89504e470d0a1a0a',),
    'rar': ('52617221',),
    'sqlite': ('53514c69746520666f726d6174203300',),
    'sys': ('4d5a',),
    'tar': ('7573746172',),
    'tiff': ('49492a00', '4d4d002a'),
    'ttf': ('00010000', '4f54544f', '74727565'),
    'webm': ('1a45dfa3',),
    'woff': ('774f4646',),
    'woff2': ('774f4632',),
    'xz': ('fd377a585a00',),
    'zip': ('504b0304', '504b0506', '504b0708'),
}


def _spec(row, declared: bool) -> FormatSpec:
    fid, exts, family, reader, err, deps, keys, note = row
    return FormatSpec(
        id=fid, extensions=tuple(exts), family=family, reader=reader,
        declared=declared,
        declared_level=(("L3" if fid in L3_ALLOWED else "L2") if declared else None),
        error_category=err,
        external_deps=tuple(deps), degradation_note=note,
        fixtures=FIXTURES.get(fid, ()),
        min_metadata_keys=tuple(keys), magic=_MAGIC.get(fid, ()), note=note,
    )


DECLARED: Tuple[FormatSpec, ...] = tuple(_spec(r, True) for r in _DECLARED)
UNDECLARED: Tuple[FormatSpec, ...] = tuple(_spec(r, False) for r in _UNDECLARED)
ALIASES: Tuple[Tuple[str, str, str], ...] = tuple(_ALIASES)
ALIAS_BY_EXT: Dict[str, str] = {ext: label for ext, _family, label in ALIASES}
VARIANTS: Dict[str, FormatSpec] = dict(_VARIANTS)

_BY_ID: Dict[str, FormatSpec] = {}
for _item in (*DECLARED, *UNDECLARED, *VARIANTS.values()):
    if _item.id in _BY_ID:
        raise RuntimeError(f"format_id 重复：{_item.id}")
    _BY_ID[_item.id] = _item

EXT_CANDIDATES: Dict[str, Tuple[str, ...]] = {"ts": ("typescript", "mpegts")}
DEFAULT_VARIANTS: Dict[str, str] = {"ts": "mpegts"}


def get(format_id: str) -> Optional[FormatSpec]:
    return _BY_ID.get(format_id)


def alias_declaration(ext: str) -> Optional[str]:
    """宽口径声明分组（文本 等 / 源码 60+ / 未知二进制 任意）；非别名返回 None。"""
    return ALIAS_BY_EXT.get(ext.lower().lstrip("."))


def iter_formats(declared: Optional[bool] = None) -> Iterable[FormatSpec]:
    if declared is None:
        return (*DECLARED, *UNDECLARED)
    return DECLARED if declared else UNDECLARED


def candidates_for(ext: str) -> Tuple[str, ...]:
    """扩展名 -> 可能的 format_id 列表（.ts 为 1:N）。"""
    ext = ext.lower().lstrip(".")
    if ext in EXT_CANDIDATES:
        return EXT_CANDIDATES[ext]
    found: List[str] = []
    for item in (*DECLARED, *UNDECLARED):
        if ext in item.extensions:
            found.append(item.id)
    return tuple(found)


def format_id_for(ext: str, is_text: Optional[bool] = None,
                  subtype: Optional[str] = None) -> Optional[str]:
    """把扩展名 / ZIP 子类型解析为 format_id；无法确定时返回 None。"""
    if subtype:
        sid = "typescript" if subtype == "ts" else subtype
        if sid in _BY_ID:
            return sid
    cands = candidates_for(ext)
    if not cands:
        return None
    if len(cands) == 1:
        return cands[0]
    # .ts：文本 -> typescript，其余 -> mpegts
    if "typescript" in cands and is_text:
        return "typescript"
    return DEFAULT_VARIANTS.get(ext, cands[0])


def extension_map() -> Dict[str, str]:
    """扩展名 -> 粗粒度 family（保持 S2a 之前的 detect 行为）。"""
    mapping: Dict[str, str] = {}
    for item in (*DECLARED, *UNDECLARED):
        for ext in item.extensions:
            mapping[ext] = item.family
    for ext, family, _ in ALIASES:
        mapping[ext] = family
    for ext, fid in DEFAULT_VARIANTS.items():
        mapping[ext] = VARIANTS[fid].family
    return mapping


def baseline_names() -> Dict[str, str]:
    """README 名字 -> format_id（ts -> typescript）。"""
    out: Dict[str, str] = {}
    for item in DECLARED:
        out[item.extensions[0]] = item.id
    return out


__all__ = [
    "FormatSpec", "DECLARED", "UNDECLARED", "ALIASES", "ALIAS_BY_EXT", "VARIANTS",
    "L3_ALLOWED", "DEP_MODULES", "FIXTURES", "EXT_CANDIDATES", "DEFAULT_VARIANTS",
    "get",
    "alias_declaration", "iter_formats", "candidates_for", "format_id_for",
    "extension_map", "baseline_names",
]
