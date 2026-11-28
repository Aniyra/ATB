# -*- coding: utf-8 -*-
"""生成 wav fixture（标准库 wave）。"""
import hashlib
import json
import wave
from pathlib import Path

EXPECT = {
    "level": "L2",
    "min_metadata_keys": ["duration"],
    "block_types": ["heading", "kv"],
    "min_text_chars": 1,
    "min_table_rows": 1,
    "min_table_columns": 2,
}


def main() -> None:
    folder = Path(__file__).resolve().parents[1]
    out = folder / "sample_01.wav"
    with wave.open(str(out), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\x00\x00" * 4000)   # 0.5s silence
    expect = dict(EXPECT)
    expect["fixture_sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
    (folder / "expect.json").write_text(
        json.dumps(expect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(out, out.stat().st_size, expect["fixture_sha256"])


if __name__ == "__main__":
    main()
