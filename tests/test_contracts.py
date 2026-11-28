# -*- coding: utf-8 -*-
"""契约文件测试：AGENTS.md / tasks/TEMPLATE.md / STATE.md。"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from atb import matrix  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(rel: str) -> str:
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


class ContractsTest(unittest.TestCase):
    def test_agents_md_exists_and_is_short(self):
        text = _read("AGENTS.md")
        self.assertLessEqual(len(text.splitlines()), 80)
        self.assertIn("6 steps", text)
        self.assertIn("atb/readers/", text)
        self.assertIn("docs/MATRIX.md", text)
        self.assertNotIn("| format_id | family |", text)

    def test_tasks_template_has_required_keys(self):
        text = _read("tasks/TEMPLATE.md")
        for key in ("## id", "## goal", "## contract", "interface:", "error_code:",
                    "registry_entry:", "## acceptance", "## scope.allow",
                    "## scope.deny", "## dod"):
            self.assertIn(key, text, key)

    def test_state_md_exists_and_is_short(self):
        text = _read("STATE.md")
        self.assertLessEqual(len(text.splitlines()), 60)
        self.assertIn("S1–S5 done", text)
        self.assertIn("Handoff", text)
        self.assertIn("174", text)
        digest = matrix.matrix_digest(
            matrix._load_matrix("full"), matrix._load_matrix("minimal"))
        self.assertIn(f"matrix_digest: `{digest}`", text)


if __name__ == "__main__":
    unittest.main()
