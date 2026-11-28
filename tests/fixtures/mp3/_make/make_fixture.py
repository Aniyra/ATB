# -*- coding: utf-8 -*-
"""生成 mp3 fixture（PyAV + libmp3lame；无 ffmpeg CLI 依赖）。

生成命令：
  .venv\\Scripts\\python.exe tests\\fixtures\\mp3\\_make\\make_fixture.py
"""
import hashlib
import json
import sys
from pathlib import Path

import av

EXPECT = {
    "level": "L2",
    "min_metadata_keys": ["duration"],
    "block_types": ["heading", "kv"],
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
    out = folder / "sample_01.mp3"
    _guard(folder, out)
    with av.open(str(out), "w", format="mp3") as container:
        stream = container.add_stream("libmp3lame", rate=44100)
        stream.layout = "mono"
        stream.bit_rate = 64000
        total = 0
        for _ in range(22):          # ~0.5s at 1024 samples/frame
            frame = av.AudioFrame(format="s16", layout="mono", samples=1024)
            frame.sample_rate = 44100
            frame.pts = total
            total += frame.samples
            buf = bytes(frame.samples * 2)
            for plane in frame.planes:
                plane.update(buf)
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
