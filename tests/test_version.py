# -*- coding: utf-8 -*-
"""Conventional Commits → 版本号推导的单元测试。"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import version  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
