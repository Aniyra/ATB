---
name: atb
description: "ATB is a read-only, local file toolbox exposed as 14 MCP tools (stdio JSON-RPC) that turn PDF, Word, Excel, PowerPoint, archives, databases, images, audio and video into one unified document shape. Use when the host agent must inspect a local binary, office document, archive, spreadsheet, image, audio or video file it cannot read natively, or must triage a directory of mixed files. Do not use when the file is plain text or source code the host can already read, when the target is a URL, when the task is writing or editing files, or when a huge file cannot be bounded by page, sheet or archive member. 触发词：PDF、Word/文档、Excel/表格、压缩包、视频、图片、音频、未知二进制文件、目录清点。"
---

# ATB — read-only file toolbox for agents

## 1. What this is

- A read-only toolbox. It parses files into one structure: `metadata` + `blocks` + `text`.
- Two entry points, same behaviour: MCP server over stdio (`python main.py mcp`) and a CLI fallback (`python main.py read|text|info|scan|formats|err`).
- Python 3.10+, standard library first; optional parsers improve quality but the server never crashes when they are absent.
- ATB **never modifies the input file, never writes source code, and never fetches URLs**. Video tools write extracted frames / storyboard images under `reports/` only.

## 2. When to use / when not to use

**Use when**
- The file is a PDF, Office document, archive, database, image, audio, video, subtitle, email, or an unknown binary the host cannot decode.
- The extension is missing, wrong, or meaningless and format detection is needed.
- A directory must be triaged before reading anything.
- The host needs consistent `metadata`/`blocks`/`text` instead of per-format parsing.

**Do not use when**
- The file is plain text or source code the host can read natively — read it directly.
- The target is a URL. ATB does not fetch the web.
- The task is writing, editing, converting, or renaming files.
- The file is huge and cannot be bounded by `pages`, `sheet`, or `member` — bound it first, or ask the user.

## 3. Tool selection (all 14)

| Tool | Purpose | Choose it when | Cost / risk |
|---|---|---|---|
| `atb_file_info` | Format, MIME, size, mtime, SHA256; no parsing | Unknown extension, or before a big read | Very low |
| `atb_read_file` | Full unified read: metadata + blocks + text | Default reader for any format | Medium; bounded by `max_chars` (default 200000, `0` = unlimited) |
| `atb_extract_text` | Text only, no blocks | You only need prose for the prompt | Lower than `read_file` |
| `atb_list_formats` | Runtime list of formats, extensions, readers | Before claiming support for a format | Very low |
| `atb_scan_directory` | Count, size, format distribution | Triage a folder; pick files to read | Low; `limit` caps results |
| `atb_search_text` | Keyword hits with context, any format | You need one fact inside a large file | Low–medium; `max_chars` bounds the search |
| `atb_read_batch` | Read many files at once | Same options for a known list | High; ≤200 paths, rest reported as skipped |
| `atb_read_video` | Timeline + real JPEG frames | The host model supports image input | High; token formula below |
| `atb_video_storyboard` | Whole video as one labelled contact sheet | First pass over a long video | ~1600 tokens per 1.2M px sheet |
| `atb_video_zoom` | Full-resolution frame or cropped region | Read small text inside a storyboard cell | Low per call |
| `atb_video_guide` | Budget guide: tokens, MB, frames per context | Before any video call with uncertain parameters | Negligible |
| `atb_compress_history` | Deterministic conversation summary | Context is filling or handing off | Low; no model call |
| `atb_query_quota` | AI API balance lookup | User asks about remaining credit | **The only network call**; needs user keys |
| `atb_ui_edit` | Windows UI Automation edits | Rare, user-approved UI automation | **Experimental, Windows-only, needs consent**; writes UI state |

## 4. Recommended workflow

1. Unknown extension or unsure file → `atb_file_info`.
2. Read content → `atb_read_file`; text only → `atb_extract_text`.
3. Bound the read: PDF `pages: "1-5,8"`, Excel `sheet: "Sheet1"`, archive `member: "dir/file.txt"`, encrypted `password`.
4. Many files → `atb_read_batch`; one fact in a big file → `atb_search_text`.
5. Directory first → `atb_scan_directory`, then read only what matters.
6. Video → `atb_video_storyboard` for an overview, then `atb_video_zoom` on a cell, then `atb_read_video` with `start`/`end` for motion.
7. Before handoff or when context is tight → `atb_compress_history`.
8. Before claiming a format is supported → `atb_list_formats`; for measured status read `docs/MATRIX.md`.

## 5. Token / cost budget

- `max_chars`: default **200000**; `0` means unlimited. Always set a value for large files.
- Tables: readers cap at **500 rows** internally (`MAX_ROWS`) and add a warning; there is no row parameter. Split by `sheet` or `member` for more.
- PDF: use `pages` (`"1-5,8"`) instead of whole documents.
- Video frames: single frame tokens ≈ `ceil(width × height / 750)`. Defaults: **12 frames**, `width` 768 (128–1920), `quality` 80 (50–95). `frames` is capped at a safe threshold of 240.
- Keep image content **≤25% of the context window**. Example: 768×432 ≈ 442 tokens/frame; 12 frames ≈ 5.3k tokens.
- Storyboard ≈ **1600 tokens** per 1.2M-pixel sheet (`budget` default 1200000, `cells` auto 4–16, max 64, `sheets` max 8).
- If a call is likely to exceed **20% of the context**, say so before calling and propose `start`/`end` segments or fewer frames.
- When unsure, call `atb_video_guide` first — it returns the current formula and per-window frame limits.

## 6. Output schema

`atb_read_file` returns JSON with: `ok`, `path`, `format`, `format_id`, `handler`, `mime`, `size`, `size_human`, `mtime`, `sha256`, `metadata`, `stats{blocks,words,chars}`, `blocks`, `text`, `truncated`, `warnings`, and `error` when `ok=false`.

- `format` is the coarse family (`office`, `audio`, `video`); `format_id` is the specific format (`docx`, `mp3`, `mp4`).
- **`format_id == ""` means the extension is covered only by a broad declaration, not a parse failure.** Check `ok` and `error` instead.
- Always surface `warnings` and `truncated` to the user; both mean the answer may be incomplete.
- `atb_extract_text` returns plain text, not JSON.
- `atb_search_text` returns `hits`, `total_hits`, `returned`, `truncated`, `searched_chars`, `note`.
- `atb_read_batch` returns one record per path, plus an explicit `skipped` record beyond 200.

## 7. Error handling

| Code | Meaning | One action |
|---|---|---|
| `E00003` | Invalid argument | Fix the call; check required fields |
| `E00004` | File too large | Ask for a bounded read or raise the limit deliberately |
| `E01001` | Path missing | Confirm the path; quote Windows paths with spaces |
| `E01002` | Permission denied | Ask for access or copy the file to a readable place |
| `E01003` | File locked | Ask the user to close the owning app |
| `E01004` | Directory given as file | Use `atb_scan_directory` / CLI `scan` |
| `E02001` | Unknown format | `atb_file_info`, then retry with explicit `format` |
| `E03001` | Text decode failed | Retry with the right encoding, or treat as binary |
| `E04001` | Office parse failed | Ask for a re-save as docx/xlsx/pptx; check password |
| `E05001` | PDF parse failed | Check encryption; supply `password` |
| `E06001` / `E06002` | Image / media metadata failed | Verify magic bytes; missing ffprobe gives file-level info only |
| `E07001` / `E07002` | Archive failed / encrypted | Supply `password`; RAR needs system `unrar`, 7z needs `py7zr` |
| `E08001` / `E08002` | Structured data / SQLite failed | Re-read as `format: "text"`; check the SQLite header |
| `E09001` | Output write failed | CLI `--out` target is unwritable |
| `E10002` | MCP argument error | `arguments` must be an object; `path` is required |
| `E11001` | Missing optional dependency | **Name the package, tell the user, do not retry blindly** |
| `E13001`–`E13004` | UI editing unavailable / failed | Windows + `uiautomation` only; do not substitute blind clicks |
| `E14001` | History file unparseable | Supports json / jsonl / markdown / plain text logs |

Rules: at most **two retries**, each with a changed parameter; then stop and report the code plus the user-visible consequence. Run `python main.py err <code>` for the full solution text.

## 8. Capability honesty

- **No vision input** → say "I cannot see the frames" and offer: a vision-capable model, a user description, or CLI `atb video` to export frames. Never guess video content.
- **No OCR** unless `tesseract` is installed; scanned PDFs and screenshots are text-free images.
- **No web fetching.** URLs must be downloaded by the user first.
- **No writing.** ATB cannot create, edit, or convert files.
- Missing optional dependency → report `E11001` with the package name; do not silently pretend the format is unsupported.

## 9. Examples

1. "把这些 PDF 的第 1–3 页转成 CSV 给我" → `atb_read_file(path, pages="1-3")`; extract the table blocks, write the CSV yourself.
2. "看看这个 Excel 里 Sheet2 的内容" → `atb_read_file(path, sheet="Sheet2", max_chars=20000)`.
3. "压缩包里有个 report.md，读出来" → `atb_read_file(path, member="docs/report.md")`.
4. "这个 .bin 是什么文件" → `atb_file_info(path)`, then `atb_read_file(path, format=<detected>)` if needed.
5. "这个目录里都是些什么文件" → `atb_scan_directory(path, recursive=true, limit=500)`, then batch-read only the relevant subset.
6. "总结这个视频讲了什么" → `atb_video_storyboard(path)`, then `atb_video_zoom(path, time=<cell time>)` for details, then `atb_read_video(path, start, end, frames=8)` for motion.

Need candidate formats at runtime: call `atb_list_formats`; do not trust a hardcoded list. Measured per-format status lives in `docs/MATRIX.md`.

## 10. Wiring (MCP)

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

## 11. References

- `README.md` — full CLI and MCP documentation.
- `docs/MATRIX.md` — measured `pass` / `degraded` / `fail` / `untested` status per format.
- `python main.py formats --json` — coarse format list; `python main.py err` — error code catalogue.
- `AGENTS.md` — repository rules for agents editing ATB itself.
