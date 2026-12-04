# -*- coding: utf-8 -*-
"""生成 docx fixture（python-docx，固定 core properties，ZIP 时间戳归一化）。"""
import datetime
import hashlib
import json
import sys
import zipfile
from pathlib import Path

from docx import Document

FIXED = datetime.datetime(2020, 1, 1, 0, 0, 0)
EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["paragraphs"],
    "block_types": ["heading", "paragraph", "table"],
    "min_text_chars": 1,
    "min_table_rows": 2,
    "min_table_columns": 2,
}


def normalize_zip(src: Path, dst: Path) -> None:
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as zout:
        names = zin.namelist()
        ordered = [n for n in names if n == "[Content_Types].xml"] + sorted(
            n for n in names if n != "[Content_Types].xml")
        for name in ordered:
            info = zin.getinfo(name)
            item = zipfile.ZipInfo(name, date_time=(2020, 1, 1, 0, 0, 0))
            item.compress_type = zipfile.ZIP_DEFLATED
            item.external_attr = info.external_attr
            item.internal_attr = info.internal_attr
            item.create_system = info.create_system
            zout.writestr(item, zin.read(name))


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
    out = folder / "sample_01.docx"
    _guard(folder, out)
    tmp = folder / "_tmp.docx"

    doc = Document()
    doc.core_properties.title = "ATB DOCX Fixture"
    doc.core_properties.author = "ATB"
    doc.core_properties.created = FIXED
    doc.core_properties.modified = FIXED
    doc.core_properties.revision = 1
    doc.add_heading("ATB DOCX Fixture", level=1)
    doc.add_paragraph("First paragraph for the S3 matrix.")
    table = doc.add_table(rows=2, cols=2)
    for (r, c), value in {
        (0, 0): "名称", (0, 1): "数量",
        (1, 0): "苹果", (1, 1): "3",
    }.items():
        table.cell(r, c).text = value
    doc.save(tmp)
    normalize_zip(tmp, out)
    tmp.unlink()

    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
