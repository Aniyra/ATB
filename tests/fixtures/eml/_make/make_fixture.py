# -*- coding: utf-8 -*-
"""生成 eml fixture。"""
import hashlib
import json
from pathlib import Path

EXPECT = {
    "level": "L2",
    "min_metadata_keys": ["subject"],
    "block_types": ["heading", "kv", "paragraph"],
    "min_text_chars": 1,
    "min_table_rows": 1,
    "min_table_columns": 2,
}
CONTENT = (
    "From: Alice <alice@example.com>\n"
    "To: Bob <bob@example.com>\n"
    "Subject: ATB EML Fixture\n"
    "Date: Wed, 01 Jan 2020 00:00:00 +0000\n"
    "MIME-Version: 1.0\n"
    "Content-Type: text/plain; charset=\"utf-8\"\n"
    "\n"
    "First email body paragraph.\n"
    "\n"
    "Second paragraph.\n"
)


def main() -> None:
    folder = Path(__file__).resolve().parents[1]
    out = folder / "sample_01.eml"
    out.write_text(CONTENT, encoding="utf-8", newline="\n")
    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
