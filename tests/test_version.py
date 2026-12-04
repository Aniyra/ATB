# -*- coding: utf-8 -*-
"""Conventional Commits → 版本号推导的单元测试。"""

import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import version  # noqa: E402


def _run(cwd, *args):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True,
                   text=True, encoding="utf-8", errors="replace")


def _commit(cwd, message):
    _run(cwd, "-c", "user.name=ATB", "-c", "user.email=atb@example.com",
         "commit", "-q", "-m", message)


def _write(cwd, name, text, newline=None):
    with open(os.path.join(cwd, name), "w", encoding="utf-8",
              newline=newline) as handle:
        handle.write(text)


class VersionTest(unittest.TestCase):
    def test_parse_tag(self):
        self.assertEqual(version.parse_tag("v2.1.0"), (2, 1, 0))
        self.assertIsNone(version.parse_tag("2.1.0"))
        self.assertIsNone(version.parse_tag("v2.1"))

    def test_format_version(self):
        self.assertEqual(version.format_version((2, 1, 0)), "2.1.0")

    def test_bump(self):
        self.assertEqual(version.bump((2, 1, 3), "major"), (3, 0, 0))
        self.assertEqual(version.bump((2, 1, 3), "minor"), (2, 2, 0))
        self.assertEqual(version.bump((2, 1, 3), "patch"), (2, 1, 4))
        self.assertEqual(version.bump((2, 1, 3), "none"), (2, 1, 3))

    def test_feat_is_minor(self):
        self.assertEqual(version.classify(["feat(s6): 交接协议"]), "minor")

    def test_fix_is_patch(self):
        self.assertEqual(version.classify(["fix(matrix): 换行归一化"]), "patch")

    def test_bang_is_major(self):
        self.assertEqual(
            version.classify(["refactor(mcp)!: atb_computer_use → atb_ui_edit"]),
            "major")

    def test_breaking_footer_is_major(self):
        message = "feat: 新行为\n\nBREAKING CHANGE: 旧输出不再保留"
        self.assertEqual(version.classify([message]), "major")

    def test_release_commit_is_ignored(self):
        self.assertEqual(
            version.classify(["chore(release): v2.1.0", "feat: x"]), "minor")
        self.assertEqual(version.classify(["chore(release): v2.1.0"]), "none")

    def test_plain_message_is_patch(self):
        self.assertEqual(version.classify(["随便写的一句"]), "patch")

    def test_app_version_is_semver(self):
        self.assertRegex(version.read_app_version(), r"^\d+\.\d+\.\d+$")


class VersionIntegrationTest(unittest.TestCase):
    """在临时 git 仓库里跑 check_tag / next_version / write。"""

    def _init(self, root, version_text="2.1.0", crlf=False):
        _run(root, "init", "-q")
        newline = "" if crlf else None
        line = "\r\n" if crlf else "\n"
        _write(root, "config.py",
               f'APP_VERSION = "{version_text}"{line}', newline=newline)
        _run(root, "add", ".")
        _commit(root, "chore: init")
        _run(root, "tag", "v2.1.0")

    def _release(self, root, version_text, tag):
        _write(root, "config.py", f'APP_VERSION = "{version_text}"\n')
        _run(root, "add", ".")
        _commit(root, f"chore(release): {tag}")
        _run(root, "tag", tag)

    def _feat(self, root, message="feat(tools): 新工具"):
        _write(root, "a.txt", "a\n")
        _run(root, "add", ".")
        _commit(root, message)

    def test_feat_bumps_minor_and_tag_passes(self):
        with tempfile.TemporaryDirectory() as root:
            self._init(root)
            self._feat(root)
            self.assertEqual(version.next_version(root=root), ("2.2.0", "minor"))
            self._release(root, "2.2.0", "v2.2.0")
            self.assertEqual(version.check_tag("v2.2.0", root=root), [])

    def test_fix_bumps_patch_and_tag_passes(self):
        with tempfile.TemporaryDirectory() as root:
            self._init(root)
            self._feat(root, "fix(matrix): 修复")
            self.assertEqual(version.next_version(root=root), ("2.1.1", "patch"))
            self._release(root, "2.1.1", "v2.1.1")
            self.assertEqual(version.check_tag("v2.1.1", root=root), [])

    def test_bang_bumps_major_and_tag_passes(self):
        with tempfile.TemporaryDirectory() as root:
            self._init(root)
            self._feat(root, "refactor(mcp)!: 改名")
            self.assertEqual(version.next_version(root=root), ("3.0.0", "major"))
            self._release(root, "3.0.0", "v3.0.0")
            self.assertEqual(version.check_tag("v3.0.0", root=root), [])

    def test_wrong_level_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            self._init(root)
            self._feat(root)
            self._release(root, "2.1.1", "v2.1.1")
            errors = version.check_tag("v2.1.1", root=root)
            self.assertTrue(any("应为 v2.2.0" in error for error in errors),
                            errors)

    def test_pre_release_tag_is_rejected_without_traceback(self):
        with tempfile.TemporaryDirectory() as root:
            self._init(root)
            self._feat(root)
            errors = version.check_tag("v2.2.0-rc1", root=root)
            self.assertTrue(any("不符合 vX.Y.Z" in error for error in errors),
                            errors)

    def test_exact_tag_requires_head_on_tag(self):
        with tempfile.TemporaryDirectory() as root:
            self._init(root)
            self.assertEqual(version.exact_tag(root=root), "v2.1.0")
            self._feat(root)
            self.assertIsNone(version.exact_tag(root=root))

    def test_write_preserves_crlf(self):
        with tempfile.TemporaryDirectory() as root:
            self._init(root, crlf=True)
            self._feat(root)
            version.write_app_version("2.2.0", root=root)
            with open(os.path.join(root, "config.py"), "rb") as handle:
                data = handle.read()
            self.assertIn(b'APP_VERSION = "2.2.0"\r\n', data)


if __name__ == "__main__":
    unittest.main()
