# -*- coding: utf-8 -*-
"""声明基线生成器。

用法：
    python tools/freeze_baseline.py --check
    python tools/freeze_baseline.py --write --note "加入 heif 支持"

--check 只读：README 格式表块或扩展名映射变化时 exit 1。
--write 是显式改分母的动作：必须带 --note，并打印新增/删除/总数变化。
"""

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from atb import baseline as bl  # noqa: E402
from atb.formats_registry import extension_map  # noqa: E402


def main(argv=None) -> int:
    # Windows 控制台默认 cp1252 时，打印中文会抛 UnicodeEncodeError 并 exit 1；
    # 与 atb/mcp.py、atb/ui.py 保持一致，显式切到 UTF-8。
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    parser = argparse.ArgumentParser(description="冻结 / 校验 README 格式声明基线")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="校验，不一致 exit 1")
    group.add_argument("--write", action="store_true", help="写入新基线（必须带 --note）")
    parser.add_argument("--note", default="", help="改分母的原因（--write 必填）")
    parser.add_argument("--baseline", default=bl.BASELINE_PATH)
    args = parser.parse_args(argv)

    if args.write and not args.note.strip():
        parser.error("--write 必须带 --note，说明为什么改分母")

    try:
        new = bl.compute_baseline(bl.read_readme(), extension_map())
    except Exception as e:  # 解析失败不应写坏文件
        print(f"ERROR: {e}")
        return 2

    if args.check:
        ok, errors = bl.verify_baseline(args.baseline)
        if ok:
            print(f"baseline OK：声明 {new['claimed_count']}，"
                  f"未声明 {new['undeclared_count']}，"
                  f"族内 {new['family_covered_count']}，"
                  f"扩展名 {len(new['ext_map_snapshot'])}")
            return 0
        print("baseline 不一致：")
        for err in errors:
            print(f"  - {err}")
        print("如确认要改分母，请运行：python tools/freeze_baseline.py --write --note \"原因\"")
        return 1

    old = bl.load_baseline(args.baseline) if os.path.exists(args.baseline) else {}
    diff = bl.diff_baseline(old, new)
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
    new["frozen_at"] = now
    new["history"] = list(old.get("history", [])) + [{
        "at": now,
        "note": args.note.strip(),
        "claimed_count": new["claimed_count"],
        "undeclared_count": new["undeclared_count"],
        "family_covered_count": new["family_covered_count"],
    }]
    os.makedirs(os.path.dirname(args.baseline), exist_ok=True)
    with open(args.baseline, "w", encoding="utf-8") as f:
        json.dump(new, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"已写入 {args.baseline}")
    print(f"声明 {new['claimed_count']}，未声明 {new['undeclared_count']}，"
          f"族内 {new['family_covered_count']}，扩展名 {len(new['ext_map_snapshot'])}")
    print(f"格式表块 sha256：{new['readme']['format_table_sha256']}")
    if diff:
        print("本次变化：")
        for line in diff:
            print(f"  - {line}")
    else:
        print("分母未变化（仅刷新哈希/历史记录）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
