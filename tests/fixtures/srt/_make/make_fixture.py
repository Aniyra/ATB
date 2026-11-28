# -*- coding: utf-8 -*-
"""生成 srt fixture。"""
import hashlib
import json
from pathlib import Path

EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["cues"],
    "block_types": ["heading", "paragraph"],
    "min_text_chars": 1,
    "min_table_rows": 1,
    "min_table_columns": 2,
}
CONTENT = (
    "1\n00:00:00,000 --> 00:00:01,000\nFirst cue.\n\n"
    "2\n00:00:01,500 --> 00:00:02,500\nSecond cue.\n"
)


def main() -> None:
    folder = Path(__file__).resolve().parents[1]
    out = folder / "sample_01.srt"
    out.write_text(CONTENT, encoding="utf-8", newline="\n")
    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
