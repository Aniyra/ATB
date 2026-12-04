# -*- coding: utf-8 -*-
"""生成 xlsx fixture（openpyxl，固定 properties，ZIP 时间戳归一化）。"""
import datetime
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

from openpyxl import Workbook

FIXED = datetime.datetime(2020, 1, 1, 0, 0, 0)
EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["sheets"],
    "block_types": ["table"],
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
            data = zin.read(name)
            if name == "docProps/core.xml":
                # openpyxl 在 save() 时把 modified 改成当前时间，这里强制归一化
                data = re.sub(
                    rb"<dcterms:modified([^>]*)>.*?</dcterms:modified>",
                    rb"<dcterms:modified\1>2020-01-01T00:00:00Z</dcterms:modified>",
                    data)
            zout.writestr(item, data)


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
    out = folder / "sample_01.xlsx"
    _guard(folder, out)
    tmp = folder / "_tmp.xlsx"

    wb = Workbook()
    wb.properties.creator = "ATB"
    wb.properties.title = "ATB XLSX Fixture"
    wb.properties.created = FIXED
    wb.properties.modified = FIXED
    ws = wb.active
    ws.title = "销售"
    ws.append(["地区", "金额"])
    ws.append(["华东", 120])
    ws2 = wb.create_sheet("库存")
    ws2.append(["SKU", "数量"])
    ws2.append(["A-1", 8])
    wb.save(tmp)
    normalize_zip(tmp, out)
    tmp.unlink()

    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
