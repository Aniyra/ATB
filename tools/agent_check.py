# -*- coding: utf-8 -*-
"""任务单契约校验器（S6 多 Agent 骨架）。

只读 `tasks/*.md`，不触碰 `.git/`、不创建 worktree、不修改任何文件。
校验：
  1. 必需段落齐全且非空（字段来自 tasks/TEMPLATE.md）
  2. `id` 唯一且符合 ATB-<area>-<nnn>，文件名与 id 一致
  3. `contract` 含 interface / error_code / registry_entry
  4. acceptance 至少包含一条既有门禁命令，且不含被禁断言
  5. scope.allow 路径存在（可关），跨任务不得重叠（单文件单一 owner）
  6. scope.deny 必须覆盖 requirements.txt / claims_baseline.json / .git/ / reports/
  7. 交接文件 `<id>.report.md` / `<id>.review.md` 的轮次与结论符合状态机
"""
from __future__ import annotations

import os
import re
import sys
from typing import Dict, List, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASKS_DIR = os.path.join(ROOT, "tasks")
SKIP_FILES = {"TEMPLATE.md", "README.md"}
HANDOFF_SUFFIXES = (".report.md", ".review.md")
REPORT_SECTIONS = ("changes", "commands", "questions")
REVIEW_SECTIONS = ("findings", "verdict")
VERDICTS = ("pass", "reject", "blocked")
EMPTY_ANSWERS = {"", "无", "- 无", "none", "- none"}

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


def _rounds(text: str) -> List[Tuple[int, str]]:
    """按 `## round N` 切块，返回 [(N, 轮次正文)]。"""
    out: List[Tuple[int, List[str]]] = []
    current: List[str] = None
    for line in text.splitlines():
        match = re.match(r"^##\s+round\s+(\d+)\s*$", line.strip(), re.IGNORECASE)
        if match:
            current = []
            out.append((int(match.group(1)), current))
        elif current is not None:
            current.append(line)
    return [(n, "\n".join(lines).strip()) for n, lines in out]


def _subsections(body: str) -> Dict[str, str]:
    """按 `### name` 切块，返回 {name: 正文}。"""
    out: Dict[str, List[str]] = {}
    current = ""
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith("### "):
            current = stripped[4:].strip().lower()
            out[current] = []
        elif current:
            out[current].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def _check_sequence(label: str, nums: List[int]) -> List[str]:
    if nums != list(range(1, len(nums) + 1)):
        return [f"{label}: round 必须从 1 连续递增，实际 {nums}"]
    return []


def _check_report(label: str, text: str) -> Tuple[List[str], Dict[int, str]]:
    errors: List[str] = []
    rounds = _rounds(text)
    if not rounds:
        return [f"{label}: 缺少 '## round N' 段落"], {}
    errors.extend(_check_sequence(label, [n for n, _ in rounds]))
    bodies: Dict[int, str] = {}
    for n, body in rounds:
        bodies[n] = body
        subs = _subsections(body)
        for key in REPORT_SECTIONS:
            if not subs.get(key):
                errors.append(f"{label}: round {n} 缺少或为空 '### {key}'")
    return errors, bodies


def _check_review(label: str, text: str,
                  report_bodies: Dict[int, str]) -> Tuple[List[str], Dict[int, str]]:
    errors: List[str] = []
    rounds = _rounds(text)
    if not rounds:
        return [f"{label}: 缺少 '## round N' 段落"], {}
    errors.extend(_check_sequence(label, [n for n, _ in rounds]))
    verdicts: Dict[int, str] = {}
    for n, body in rounds:
        subs = _subsections(body)
        for key in REVIEW_SECTIONS:
            if not subs.get(key):
                errors.append(f"{label}: round {n} 缺少或为空 '### {key}'")
        verdict = subs.get("verdict", "").strip().lower()
        verdicts[n] = verdict
        if verdict and verdict not in VERDICTS:
            errors.append(
                f"{label}: round {n} verdict 非法：{verdict}"
                f"（只允许 {'/'.join(VERDICTS)}）")
        if n not in report_bodies:
            errors.append(f"{label}: round {n} 没有对应的 report round")
            continue
        if verdict == "blocked":
            questions = _subsections(report_bodies[n]).get("questions", "")
            if questions.strip().lower() in EMPTY_ANSWERS:
                errors.append(
                    f"{label}: round {n} verdict=blocked，但 report 的 questions 为空")
        if verdict == "pass" and any(r > n for r in report_bodies):
            errors.append(f"{label}: round {n} verdict=pass，之后不应再有 report round")
    return errors, verdicts


def _check_handoffs(tasks_dir: str, task_stems: set) -> List[str]:
    errors: List[str] = []
    for name in sorted(os.listdir(tasks_dir)):
        if not name.endswith(HANDOFF_SUFFIXES):
            continue
        for suffix in HANDOFF_SUFFIXES:
            if name.endswith(suffix) and name[:-len(suffix)] not in task_stems:
                errors.append(
                    f"tasks/{name}: 找不到对应任务单 tasks/{name[:-len(suffix)]}.md")
                break

    for stem in sorted(task_stems):
        report_path = os.path.join(tasks_dir, stem + ".report.md")
        review_path = os.path.join(tasks_dir, stem + ".review.md")
        report_bodies: Dict[int, str] = {}
        verdicts: Dict[int, str] = {}

        if os.path.exists(report_path):
            with open(report_path, encoding="utf-8") as f:
                found, report_bodies = _check_report(
                    f"tasks/{stem}.report.md", f.read())
            errors.extend(found)
        if os.path.exists(review_path):
            label = f"tasks/{stem}.review.md"
            if not report_bodies:
                errors.append(f"{label}: 没有对应 report，先写 report 再审查")
            with open(review_path, encoding="utf-8") as f:
                found, verdicts = _check_review(label, f.read(), report_bodies)
            errors.extend(found)

        for n in report_bodies:
            if n > 1 and verdicts.get(n - 1) != "reject":
                errors.append(
                    f"tasks/{stem}.report.md: round {n} 之前需要"
                    f" review round {n - 1} 且 verdict=reject")
    return errors



def check_tasks(tasks_dir: str, root: str = ROOT,
                check_paths: bool = True) -> List[str]:
    errors: List[str] = []
    owners: List[Tuple[str, str, str]] = []
    seen_ids: Dict[str, str] = {}
    task_stems = set()

    for name in sorted(os.listdir(tasks_dir)):
        if (not name.endswith(".md") or name in SKIP_FILES
                or name.endswith(HANDOFF_SUFFIXES)):
            continue
        task_stems.add(name[:-3])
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
        if task_id and task_id != name[:-3]:
            errors.append(f"{label}: 文件名应与 id 一致（{task_id}.md）")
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
    errors.extend(_check_handoffs(tasks_dir, task_stems))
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
