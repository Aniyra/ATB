# -*- coding: utf-8 -*-
"""按 Conventional Commits 推导版本号，并在 tag 时校验。

规则（与 CHANGELOG.md 一致）：
- 含 `!` 或 `BREAKING CHANGE:` → major
- 含 `feat` → minor
- 其余 → patch
- `chore(release): ...` 不参与推导

用法：
  python tools/version.py --next
  python tools/version.py --check --tag v2.2.0
  python tools/version.py --write
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
from typing import Iterable, List, Optional, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(ROOT, "config.py")

TAG_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
COMMIT_RE = re.compile(
    r"^(?P<type>[A-Za-z]+)(?:\((?P<scope>[^)]*)\))?(?P<bang>!)?:\s*(?P<desc>.+)")
RELEASE_RE = re.compile(r"^chore\(release\):", re.IGNORECASE)
APP_RE = re.compile(r'^APP_VERSION\s*=\s*"([^"]+)"', re.MULTILINE)
KINDS = ("major", "minor", "patch", "none")


def parse_tag(tag: str) -> Optional[Tuple[int, int, int]]:
    match = TAG_RE.match(tag.strip())
    if not match:
        return None
    return tuple(int(x) for x in match.groups())


def format_version(version: Tuple[int, int, int]) -> str:
    return ".".join(str(x) for x in version)


def bump(version: Tuple[int, int, int], kind: str) -> Tuple[int, int, int]:
    major, minor, patch = version
    if kind == "major":
        return (major + 1, 0, 0)
    if kind == "minor":
        return (major, minor + 1, 0)
    if kind == "patch":
        return (major, minor, patch + 1)
    return (major, minor, patch)


def classify(commits: Iterable[str]) -> str:
    """返回 major / minor / patch / none。"""
    kinds = set()
    for message in commits:
        subject = message.strip().splitlines()[0] if message.strip() else ""
        if RELEASE_RE.match(subject):
            continue
        match = COMMIT_RE.match(subject)
        breaking = ("BREAKING CHANGE:" in message
                    or "BREAKING-CHANGE:" in message
                    or (match is not None and match.group("bang") is not None))
        if breaking:
            return "major"
        if match is not None and match.group("type").lower() == "feat":
            kinds.add("minor")
        else:
            kinds.add("patch")
    if "minor" in kinds:
        return "minor"
    if "patch" in kinds:
        return "patch"
    return "none"


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or f"git {' '.join(args)} 失败")
    return result.stdout


def _try_git(*args: str) -> Optional[str]:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace")
    return result.stdout.strip() if result.returncode == 0 else None


def latest_tag(rev: str = "HEAD") -> Optional[str]:
    return _try_git("describe", "--tags", "--abbrev=0", "--match", "v*", rev)


def previous_tag(tag: str) -> Optional[str]:
    return _try_git("describe", "--tags", "--abbrev=0", "--match", "v*",
                    f"{tag}^")


def messages(rev_range: str) -> List[str]:
    out = _git("log", rev_range, "--format=%B%x00")
    return [item.strip() for item in out.split("\x00") if item.strip()]


def read_app_version(rev: str = "HEAD") -> str:
    """读取指定提交里的 APP_VERSION；提交不可用时回退到工作区文件。"""
    text = _try_git("show", f"{rev}:config.py")
    if text is None:
        with open(CONFIG_PATH, encoding="utf-8") as handle:
            text = handle.read()
    match = APP_RE.search(text)
    if not match:
        raise SystemExit(f"{rev}:config.py 中找不到 APP_VERSION")
    return match.group(1)


def write_app_version(version: str) -> None:
    with open(CONFIG_PATH, encoding="utf-8", newline="") as handle:
        text = handle.read()
    new_text, count = re.subn(
        r'^APP_VERSION\s*=\s*"[^"]+"',
        f'APP_VERSION = "{version}"',
        text, count=1, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit("config.py 中找不到可替换的 APP_VERSION")
    with open(CONFIG_PATH, "w", encoding="utf-8", newline="") as handle:
        handle.write(new_text)


def next_version() -> Tuple[Optional[str], str]:
    tag = latest_tag()
    if not tag:
        return None, "none"
    kind = classify(messages(f"{tag}..HEAD"))
    return format_version(bump(parse_tag(tag), kind)), kind


def check_tag(tag: str) -> List[str]:
    errors: List[str] = []
    version = parse_tag(tag)
    if not version:
        return [f"tag 不符合 vX.Y.Z：{tag}"]
    if _try_git("rev-parse", "--verify", f"{tag}^{{commit}}") is None:
        return [f"tag 不存在：{tag}"]

    app_version = read_app_version(tag)
    if app_version != format_version(version):
        errors.append(
            f"{tag} 的 config.APP_VERSION={app_version} 与 tag 不一致")

    previous = previous_tag(tag)
    if not previous:
        return errors

    kind = classify(messages(f"{previous}..{tag}"))
    if kind == "none":
        errors.append(f"{previous}..{tag} 没有可发布的提交")
        return errors

    expected = format_version(bump(parse_tag(previous), kind))
    if expected != format_version(version):
        errors.append(
            f"{previous}..{tag} 的提交类型要求 {kind}（应为 v{expected}），"
            f"但 tag 是 v{format_version(version)}；"
            "破坏性变更请用 `type(scope)!:` 或正文 `BREAKING CHANGE:`")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="按 Conventional Commits 推导版本号")
    parser.add_argument("--next", action="store_true", help="打印下一个版本")
    parser.add_argument("--check", action="store_true", help="校验 tag 与提交类型")
    parser.add_argument("--tag", help="要校验的 tag；省略时取 HEAD 上的 tag")
    parser.add_argument("--write", action="store_true", help="写入 config.py 的 APP_VERSION")
    args = parser.parse_args()

    if args.check:
        tag = args.tag or latest_tag()
        if not tag:
            print("错误：HEAD 上没有 tag，请用 --tag 指定")
            return 1
        errors = check_tag(tag)
        if errors:
            for error in errors:
                print(f"错误：{error}")
            return 1
        print(f"版本检查通过：{tag}")
        return 0

    if args.next or args.write:
        version, kind = next_version()
        if not version:
            print("错误：没有历史 tag，无法推导")
            return 1
        if kind == "none":
            print("没有需要发布的提交")
            return 1
        if args.write:
            write_app_version(version)
            print(f"APP_VERSION -> {version}（{kind}）")
            print("下一步：重生成 full/minimal 矩阵与 docs，再提交 "
                  f"chore(release): v{version}")
        else:
            print(f"{version}（{kind}）")
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
