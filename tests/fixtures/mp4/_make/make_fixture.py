# -*- coding: utf-8 -*-
"""生成 mp4 fixture（PyAV + mpeg4；无 ffmpeg CLI 依赖）。

生成命令：
  .venv\\Scripts\\python.exe tests\\fixtures\\mp4\\_make\\make_fixture.py
"""
import hashlib
import json
import sys
from pathlib import Path

import av
from PIL import Image

EXPECT = {
    "level": "L3",
    "min_metadata_keys": ["duration"],
    "block_types": ["heading", "kv", "paragraph", "image"],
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
    out = folder / "sample_01.mp4"
    _guard(folder, out)
    with av.open(str(out), "w", format="mp4") as container:
        stream = container.add_stream("mpeg4", rate=10)
        stream.width = 64
        stream.height = 48
        stream.pix_fmt = "yuv420p"
        for i in range(5):
            img = Image.new("RGB", (64, 48), (20 + i * 30, 120, 180))
            frame = av.VideoFrame.from_image(img)
            frame.pts = i
            for packet in stream.encode(frame):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)

    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
