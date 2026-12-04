# -*- coding: utf-8 -*-
"""按 Conventional Commits 推导版本号，并在 tag 时校验。

规则（与 CHANGELOG.md 一致）：
- 含 `!` 或 `BREAKING CHANGE:` → major
- 含 `feat` → minor
- 其余 → patch
- `chore(release): ...` 不参与推导

边界：
- 只校验 tag 内容、config.py 的 APP_VERSION、提交类型三者一致；
  不判断 tag 是否为最新版本。
- `--check` 不带 `--tag` 时要求 HEAD 正好在 vX.Y.Z tag 上。
- pre-release tag（如 `v2.2.0-rc1`）不支持推导，会给出明确错误。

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

TAG_RE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
COMMIT_RE = re.compile(
    r"^(?P<type>[A-Za-z]+)(?:\((?P<scope>[^)]*)\))?(?P<bang>!)?:\s*(?P<desc>.+)")
RELEASE_RE = re.compile(r"^chore\(release\):", re.IGNORECASE)
APP_RE = re.compile(r'^APP_VERSION\s*=\s*"([^"]+)"', re.MULTILINE)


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


def _git(*args: str, root: str = ROOT) -> str:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True,
        encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise SystemExit(result.stderr.strip() or f"git {' '.join(args)} 失败")
    return result.stdout


def _try_git(*args: str, root: str = ROOT) -> Optional[str]:
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, text=True,
        encoding="utf-8", errors="replace")
    return result.stdout.strip() if result.returncode == 0 else None


def _semver_tags_merged(rev: str, root: str) -> List[str]:
    """rev 可达的 vX.Y.Z tag；非 semver（pre-release、vtest）被忽略。"""
    out = _try_git("tag", "--merged", rev, "--list", "v*", root=root)
    if not out:
        return []
    return [line.strip() for line in out.splitlines() if parse_tag(line.strip())]


def latest_tag(rev: str = "HEAD", root: str = ROOT) -> Optional[str]:
    tags = _semver_tags_merged(rev, root)
    return max(tags, key=parse_tag) if tags else None


def exact_tag(rev: str = "HEAD", root: str = ROOT) -> Optional[str]:
    """HEAD 正好指向的 vX.Y.Z tag；没有则返回 None。"""
    tag = _try_git("describe", "--tags", "--exact-match", "--match", "v*",
                   rev, root=root)
    return tag if tag and parse_tag(tag) else None


def previous_tag(tag: str, root: str = ROOT) -> Optional[str]:
    tags = _semver_tags_merged(f"{tag}^", root)
    return max(tags, key=parse_tag) if tags else None


def messages(rev_range: str, root: str = ROOT) -> List[str]:
    out = _git("log", rev_range, "--format=%B%x00", root=root)
    return [item.strip() for item in out.split("\x00") if item.strip()]


def read_app_version(rev: str = "HEAD", root: str = ROOT) -> str:
    """读取指定提交里的 APP_VERSION；提交不可用时回退到工作区文件。"""
    text = _try_git("show", f"{rev}:config.py", root=root)
    if text is None:
        with open(os.path.join(root, "config.py"), encoding="utf-8") as handle:
            text = handle.read()
    match = APP_RE.search(text)
    if not match:
        raise SystemExit(f"{rev}:config.py 中找不到 APP_VERSION")
    return match.group(1)


def write_app_version(version: str, root: str = ROOT) -> None:
    path = os.path.join(root, "config.py")
    with open(path, encoding="utf-8", newline="") as handle:
        text = handle.read()
    new_text, count = re.subn(
        r'^APP_VERSION\s*=\s*"[^"]+"',
        f'APP_VERSION = "{version}"',
        text, count=1, flags=re.MULTILINE)
    if count != 1:
        raise SystemExit("config.py 中找不到可替换的 APP_VERSION")
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(new_text)


def next_version(root: str = ROOT) -> Tuple[Optional[str], str]:
    tag = latest_tag(root=root)
    if not tag:
        return None, "none"
    kind = classify(messages(f"{tag}..HEAD", root=root))
    return format_version(bump(parse_tag(tag), kind)), kind


def check_tag(tag: str, root: str = ROOT) -> List[str]:
    version = parse_tag(tag)
    if not version:
        return [f"tag 不符合 vX.Y.Z：{tag}（pre-release 需手动确认版本）"]
    if _try_git("rev-parse", "--verify", f"{tag}^{{commit}}", root=root) is None:
        return [f"tag 不存在：{tag}"]

    errors: List[str] = []
    app_version = read_app_version(tag, root=root)
    if app_version != format_version(version):
        errors.append(
            f"{tag} 的 config.APP_VERSION={app_version} 与 tag 不一致")

    previous = previous_tag(tag, root=root)
    if not previous:
        return errors
    previous_version = parse_tag(previous)
    if previous_version is None:
        return errors + [f"上一个 tag {previous} 不是 vX.Y.Z，无法推导"]

    kind = classify(messages(f"{previous}..{tag}", root=root))
    if kind == "none":
        errors.append(f"{previous}..{tag} 没有可发布的提交")
        return errors

    expected = format_version(bump(previous_version, kind))
    if expected != format_version(version):
        errors.append(
            f"{previous}..{tag} 的提交类型要求 {kind}（应为 v{expected}），"
            f"但 tag 是 v{format_version(version)}；"
            "破坏性变更请用 `type(scope)!:` 或正文 `BREAKING CHANGE:`")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="按 Conventional Commits 推导版本号")
    parser.add_argument("--next", action="store_true", help="打印下一个版本")
    parser.add_argument("--check", action="store_true",
                        help="校验 tag、config.APP_VERSION 与提交类型一致")
    parser.add_argument("--tag",
                        help="要校验的 tag；省略时要求 HEAD 正好在 vX.Y.Z tag 上")
    parser.add_argument("--write", action="store_true",
                        help="写入 config.py 的 APP_VERSION")
    parser.add_argument("--root", default=ROOT, help="仓库根目录（默认当前仓库）")
    args = parser.parse_args()

    if args.check:
        tag = args.tag or exact_tag(root=args.root)
        if not tag:
            print("错误：HEAD 上没有 vX.Y.Z tag；"
                  "pre-release 或旧提交请用 --tag 指定")
            return 1
        errors = check_tag(tag, root=args.root)
        if errors:
            for error in errors:
                print(f"错误：{error}")
            return 1
        print(f"版本检查通过：{tag}")
        return 0

    if args.next or args.write:
        version, kind = next_version(root=args.root)
        if not version:
            print("错误：没有历史 vX.Y.Z tag，无法推导")
            return 1
        if kind == "none":
            print("没有需要发布的提交")
            return 1
        if args.write:
            write_app_version(version, root=args.root)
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
