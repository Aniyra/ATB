# -*- coding: utf-8 -*-
"""生成 pdf fixture（PyMuPDF，固定元数据与 reproducible 保存）。"""
import hashlib
import json
import sys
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


def _guard(folder: Path, out: Path) -> None:
    """样本已存在且与 expect.json 不一致时拒绝覆盖（除非 --force）。"""
    if "--force" in sys.argv or not out.exists():
        return
    expect = folder / "expect.json"
    if not expect.exists():
        return
    expected = json.loads(expect.read_text(encoding="utf-8")).get("fixture_sha256")
    actual = hashlib.sha256(out.read_bytes()).hexdigest()
    if expected and expected != actual:
        raise SystemExit(
            f"{out} 已存在且 sha256 与 expect.json 不一致；"
            f"如确认要覆盖，请加 --force")


def main() -> None:
    folder = Path(__file__).resolve().parents[1]
    out = folder / "sample_01.pdf"
    _guard(folder, out)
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
