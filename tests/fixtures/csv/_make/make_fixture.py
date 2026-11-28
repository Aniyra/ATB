# -*- coding: utf-8 -*-
"""生成 csv fixture。"""
import hashlib
import json
from pathlib import Path

EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["rows", "columns"],
    "block_types": ["table"],
    "min_text_chars": 1,
    "min_table_rows": 3,
    "min_table_columns": 2,
}
CONTENT = "name,score\nAlice,90\nBob,85\n"


def main() -> None:
    folder = Path(__file__).resolve().parents[1]
    out = folder / "sample_01.csv"
    out.write_text(CONTENT, encoding="utf-8", newline="\n")
    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
