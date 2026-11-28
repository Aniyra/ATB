# -*- coding: utf-8 -*-
"""生成 sqlite fixture（标准库 sqlite3）。"""
import hashlib
import json
import sqlite3
from pathlib import Path

EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["tables"],
    "block_types": ["kv", "table"],
    "min_text_chars": 1,
    "min_table_rows": 2,
    "min_table_columns": 2,
}


def main() -> None:
    folder = Path(__file__).resolve().parents[1]
    out = folder / "sample_01.sqlite"
    if out.exists():
        out.unlink()
    conn = sqlite3.connect(out)
    conn.execute("CREATE TABLE user (id INTEGER PRIMARY KEY, name TEXT)")
    conn.executemany("INSERT INTO user (name) VALUES (?)", [("Alice",), ("Bob",)])
    conn.commit()
    conn.close()
    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
