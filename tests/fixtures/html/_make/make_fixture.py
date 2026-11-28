# -*- coding: utf-8 -*-
"""生成 html fixture。"""
import hashlib
import json
from pathlib import Path

EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["title"],
    "block_types": ["heading", "paragraph", "table"],
    "min_text_chars": 1,
    "min_table_rows": 2,
    "min_table_columns": 2,
}
CONTENT = """<!doctype html>
<html><head><title>ATB HTML Fixture</title></head><body>
<h1>Main heading</h1>
<p>First paragraph for the S3 matrix.</p>
<table><tr><th>Name</th><th>Score</th></tr><tr><td>Alice</td><td>90</td></tr></table>
</body></html>
"""


def main() -> None:
    folder = Path(__file__).resolve().parents[1]
    out = folder / "sample_01.html"
    out.write_text(CONTENT, encoding="utf-8", newline="\n")
    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
