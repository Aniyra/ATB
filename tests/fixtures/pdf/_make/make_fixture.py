# -*- coding: utf-8 -*-
"""生成 pdf fixture（PyMuPDF，固定元数据与 reproducible 保存）。"""
import hashlib
import json
from pathlib import Path

import pymupdf

FIXED = "D:20200101000000Z"
EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["pages"],
    "block_types": ["heading", "paragraph"],
    "min_text_chars": 1,
    "min_table_rows": 1,
    "min_table_columns": 2,
}


def main() -> None:
    folder = Path(__file__).resolve().parents[1]
    out = folder / "sample_01.pdf"
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "ATB PDF Fixture", fontsize=18)
    page.insert_text((72, 110), "First page body for the S3 matrix.", fontsize=11)
    page = doc.new_page()
    page.insert_text((72, 72), "Second page body for the S3 matrix.", fontsize=11)
    doc.set_metadata({
        "title": "ATB PDF Fixture",
        "author": "ATB",
        "creationDate": FIXED,
        "modDate": FIXED,
    })
    doc.save(out, garbage=4, deflate=True, no_new_id=1, reproducible=True)
    doc.close()

    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
