# -*- coding: utf-8 -*-
"""生成 jpg fixture（Pillow）。"""
import hashlib
import json
import sys
from pathlib import Path

from PIL import Image

EXPECT = {
    "level": "L2",
    "min_metadata_keys": ["width", "height"],
    "block_types": ["image"],
    "min_text_chars": 1,
    "min_table_rows": 1,
    "min_table_columns": 2,
}


def _guard(folder: Path, out: Path) -> None:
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
    out = folder / "sample_01.jpg"
    _guard(folder, out)
    Image.new("RGB", (64, 48), (20, 140, 200)).save(out, quality=85)
    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
