# -*- coding: utf-8 -*-
"""任务单契约校验器（S6 多 Agent 骨架）。

只读 `tasks/*.md`，不触碰 `.git/`、不创建 worktree、不修改任何文件。
校验：
  1. 必需段落齐全且非空（字段来自 tasks/TEMPLATE.md）
  2. `id` 唯一且符合 ATB-<area>-<nnn>
  3. `contract` 含 interface / error_code / registry_entry
  4. acceptance 至少包含一条既有门禁命令，且不含被禁断言
  5. scope.allow 路径存在（可关），跨任务不得重叠（单文件单一 owner）
  6. scope.deny 必须覆盖 requirements.txt / claims_baseline.json / .git/ / reports/
"""
from __future__ import annotations

import os
import re
import sys
from typing import Dict, List, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASKS_DIR = os.path.join(ROOT, "tasks")
SKIP_FILES = {"TEMPLATE.md", "README.md"}

REQUIRED_SECTIONS = ("## id", "## goal", "## contract", "## acceptance",
                     "## scope.allow", "## scope.deny", "## dod")
CONTRACT_KEYS = ("interface:", "error_code:", "registry_entry:")
REQUIRED_DENY = ("requirements.txt", "docs/claims_baseline.json", ".git/", "reports/")

ID_RE = re.compile(r"^ATB-[a-z0-9]+(?:-[a-z0-9]+)*-\d{3}$")
BANNED = ("assert true", "except: pass", "unittest.skip", "@skip", "pytest", "skipif")
GATES = (
    "python -m unittest discover -s tests",
    "python main.py formats --matrix --check",
    "python main.py formats --matrix --write-docs",
    "python tools/freeze_baseline.py --check",
    "python tools/agent_check.py",
)


def _sections(text: str) -> Dict[str, str]:
    out: Dict[str, List[str]] = {}
    current = ""
    for line in text.splitlines():
        if line.startswith("## "):
            current = line.split("##", 1)[1].strip()
            out[current] = []
        elif current:
            out[current].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def _acceptance_commands(body: str) -> List[str]:
    cmds = []
    for line in body.splitlines():
        s = line.strip().strip("`").strip()
        if s.startswith("python ") or s.startswith(".venv\\Scripts\\python.exe "):
            cmds.append(s)
    return cmds


def _allow_paths(body: str) -> List[str]:
    paths = []
    for line in body.splitlines():
        s = line.strip()
        if not s.startswith("- "):
            continue
        raw = s[2:].strip().strip("`").strip()
        if raw and " " not in raw:
            paths.append(raw.replace("\\", "/").rstrip("/"))
    return paths


def _overlap(a: str, b: str) -> bool:
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def check_tasks(tasks_dir: str, root: str = ROOT,
                check_paths: bool = True) -> List[str]:
    errors: List[str] = []
    owners: List[Tuple[str, str, str]] = []
    seen_ids: Dict[str, str] = {}

    for name in sorted(os.listdir(tasks_dir)):
        if not name.endswith(".md") or name in SKIP_FILES:
            continue
        path = os.path.join(tasks_dir, name)
        with open(path, encoding="utf-8") as f:
            secs = _sections(f.read())
        label = f"tasks/{name}"

        for section in REQUIRED_SECTIONS:
            key = section.split("##", 1)[1].strip()
            if key not in secs or not secs[key]:
                errors.append(f"{label}: 缺少或为空段落 {section}")

        task_id = secs.get("id", "").strip("`").strip()
        if task_id and not ID_RE.match(task_id):
            errors.append(f"{label}: id 不符合 ATB-<area>-<nnn>：{task_id}")
        if task_id in seen_ids:
            errors.append(f"{label}: id 重复 {task_id}（另见 {seen_ids[task_id]}）")
        elif task_id:
            seen_ids[task_id] = label

        contract = secs.get("contract", "").lower()
        for key in CONTRACT_KEYS:
            if key not in contract:
                errors.append(f"{label}: contract 缺少 {key}")

        accept = secs.get("acceptance", "")
        cmds = _acceptance_commands(accept)
        if not cmds:
            errors.append(f"{label}: acceptance 没有可执行命令")
        elif not any(c in GATES for c in cmds):
            errors.append(f"{label}: acceptance 未包含既有门禁命令")
        lowered = accept.lower()
        for bad in BANNED:
            if bad in lowered:
                errors.append(f"{label}: acceptance 含被禁断言 {bad}")

        deny = secs.get("scope.deny", "")
        for need in REQUIRED_DENY:
            if need not in deny:
                errors.append(f"{label}: scope.deny 缺少 {need}")

        for rel in _allow_paths(secs.get("scope.allow", "")):
            if check_paths and not os.path.exists(os.path.join(root, rel)):
                errors.append(f"{label}: scope.allow 路径不存在 {rel}")
            owners.append((label, task_id or name, rel))

    for i, (label_a, id_a, path_a) in enumerate(owners):
        for label_b, id_b, path_b in owners[i + 1:]:
            if label_a == label_b:
                continue
            if _overlap(path_a, path_b):
                errors.append(
                    f"scope.allow 冲突：{id_a} 与 {id_b} 同时占用 {path_a} / {path_b}")
    return errors


def main() -> int:
    errors = check_tasks(TASKS_DIR)
    if errors:
        for e in errors:
            print(f"错误：{e}")
        return 1
    count = len([n for n in os.listdir(TASKS_DIR)
                 if n.endswith(".md") and n not in SKIP_FILES])
    print(f"任务契约校验通过：{count} 个任务单")
    return 0


if __name__ == "__main__":
    sys.exit(main())
