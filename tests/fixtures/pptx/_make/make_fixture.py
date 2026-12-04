# -*- coding: utf-8 -*-
"""生成 pptx fixture（python-pptx，固定 core properties，ZIP 时间戳归一化）。"""
import datetime
import hashlib
import json
import sys
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

FIXED = datetime.datetime(2020, 1, 1, 0, 0, 0)
EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["slides"],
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
    out = folder / "sample_01.pptx"
    _guard(folder, out)
    tmp = folder / "_tmp.pptx"

    prs = Presentation()
    prs.core_properties.title = "ATB PPTX Fixture"
    prs.core_properties.author = "ATB"
    prs.core_properties.created = FIXED
    prs.core_properties.modified = FIXED
    prs.core_properties.revision = 1
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    slide.shapes.title.text = "ATB PPTX Fixture"
    box = slide.shapes.add_textbox(Inches(1), Inches(1.8), Inches(5), Inches(1))
    box.text_frame.text = "Slide body for the S3 matrix."
    table_shape = slide.shapes.add_table(
        2, 2, Inches(1), Inches(3), Inches(4), Inches(1))
    table = table_shape.table
    table.cell(0, 0).text = "名称"
    table.cell(0, 1).text = "数量"
    table.cell(1, 0).text = "苹果"
    table.cell(1, 1).text = "3"
    prs.save(tmp)
    normalize_zip(tmp, out)
    tmp.unlink()

    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
