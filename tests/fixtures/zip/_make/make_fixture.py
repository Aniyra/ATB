# -*- coding: utf-8 -*-
"""生成 zip fixture（标准库，固定 ZIP 时间戳）。"""
import hashlib
import json
import zipfile
from pathlib import Path

EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["entries"],
    "block_types": ["table"],
    "min_text_chars": 1,
    "min_table_rows": 2,
    "min_table_columns": 5,
}


def main() -> None:
    folder = Path(__file__).resolve().parents[1]
    out = folder / "sample_01.zip"
    members = [
        ("readme.txt", b"ATB ZIP fixture\n"),
        ("data/info.txt", b"second member\n"),
    ]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in members:
            item = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(item, data)

    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
