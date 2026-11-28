# Fixture generation

All fixtures are generated offline from committed scripts. Run from the repo root:

```bat
.venv\Scripts\python.exe tests\fixtures\<id>\_make\make_fixture.py
```

## Media fixtures without ffmpeg CLI

This machine has no `ffmpeg` / `ffprobe` executable. `mp3` and `mp4` are generated
with PyAV (`av 19.0.2`), whose bundled encoders are stable:

```bat
:: mp3: libmp3lame, 44100 Hz mono, 64 kbps, ~0.5 s
.venv\Scripts\python.exe tests\fixtures\mp3\_make\make_fixture.py

:: mp4: mpeg4, 64x48, 10 fps, 5 frames
.venv\Scripts\python.exe tests\fixtures\mp4\_make\make_fixture.py
```

Container metadata is left as PyAV writes it: `encoder=Lavf63.1.102` (stable for
this PyAV build), no `creation_time`. Two consecutive runs produce identical
sha256 values. If a future PyAV build changes the encoder tag, the fixture hash
will change and the generator must be rerun; that is a visible event, not a
silent drift.

## Determinism notes

- `docx`, `xlsx`, `pptx` normalize ZIP entry order and timestamps to
  `2020-01-01T00:00:00Z`; `xlsx` additionally normalizes
  `docProps/core.xml` `dcterms:modified` because `openpyxl` rewrites it on save.
- `pdf` uses PyMuPDF `reproducible=True, no_new_id=1` and fixed metadata dates.
- All text fixtures are written with `newline="\n"` and fixed content.

## Generator versions used for the committed fixtures

| Tool | Version | Affected fixtures |
|---|---|---|
| PyMuPDF | 2.0 | `pdf` |
| python-docx | 1.2.0 | `docx` |
| openpyxl | 3.1.5 | `xlsx` |
| python-pptx | 1.0.2 | `pptx` |
| Pillow | 13.0.0 | `png`, `jpg` (also `mp4` frame source) |
| PyAV | 19.0.2 | `mp3`, `mp4` |

`png`, `jpg`, `mp3`, `mp4` bytes are tool-version dependent. Regenerating on a
different machine must not silently overwrite a committed fixture: the four
generators compare the existing sample sha256 with `expect.json` and refuse to
overwrite on mismatch. Pass `--force` only after explicitly deciding to accept
the new bytes.
