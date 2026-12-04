# -*- coding: utf-8 -*-
"""S6 多 Agent 骨架：角色契约与任务单校验。"""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import agent_check  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VALID = """# T

## id
`ATB-demo-001`

## goal
演示。

## contract
- interface: 无
- error_code: none
- registry_entry: 不变

## acceptance
```bat
python tools/agent_check.py
```

## scope.allow
- `tools`

## scope.deny
- `requirements.txt`
- `docs/claims_baseline.json`
- `.git/`
- `reports/`

## dod
- [ ] 通过
"""

REPORT = """## round 1

### changes
- tests/fixtures/pdf

### commands
- `python -m unittest discover -s tests` → exit 0

### questions
- 无
"""

REPORT_ROUND2 = """## round 2

### changes
- tests/fixtures/docx

### commands
- `python -m unittest discover -s tests` → exit 0

### questions
- 无
"""

REVIEW = """## round 1

### findings
- 无

### verdict
pass
"""


def _write(folder: str, name: str, text: str) -> None:
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        f.write(text)


class AgentCheckTest(unittest.TestCase):
    def test_repo_tasks_pass(self):
        self.assertEqual(agent_check.check_tasks(agent_check.TASKS_DIR), [])

    def test_missing_section_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "a.md", VALID.replace("## dod", "## done"))
            errors = agent_check.check_tasks(d, check_paths=False)
            self.assertTrue(any("## dod" in e for e in errors), errors)

    def test_duplicate_id_and_overlap_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "a.md", VALID)
            _write(d, "b.md", VALID)
            errors = agent_check.check_tasks(d, check_paths=False)
            self.assertTrue(any("id 重复" in e for e in errors), errors)
            self.assertTrue(any("scope.allow 冲突" in e for e in errors), errors)

    def test_banned_acceptance_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "a.md", VALID.replace(
                "python tools/agent_check.py",
                "pytest -q  # assert True"))
            errors = agent_check.check_tasks(d, check_paths=False)
            self.assertTrue(any("被禁断言" in e for e in errors), errors)

    def test_report_requires_sections(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "ATB-demo-001.md", VALID)
            _write(d, "ATB-demo-001.report.md",
                   "## round 1\n\n### changes\n- tests/fixtures/pdf\n")
            errors = agent_check.check_tasks(d, check_paths=False)
            self.assertTrue(any("### commands" in e for e in errors), errors)

    def test_review_without_report_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "ATB-demo-001.md", VALID)
            _write(d, "ATB-demo-001.review.md", REVIEW)
            errors = agent_check.check_tasks(d, check_paths=False)
            self.assertTrue(any("没有对应 report" in e for e in errors), errors)

    def test_illegal_verdict_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "ATB-demo-001.md", VALID)
            _write(d, "ATB-demo-001.report.md", REPORT)
            _write(d, "ATB-demo-001.review.md", REVIEW.replace("pass", "lgtm"))
            errors = agent_check.check_tasks(d, check_paths=False)
            self.assertTrue(any("verdict 非法" in e for e in errors), errors)

    def test_reject_then_second_round_is_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "ATB-demo-001.md", VALID)
            _write(d, "ATB-demo-001.report.md", REPORT + "\n" + REPORT_ROUND2)
            _write(d, "ATB-demo-001.review.md", REVIEW.replace("pass", "reject"))
            self.assertEqual(agent_check.check_tasks(d, check_paths=False), [])

    def test_pass_blocks_further_rounds(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "ATB-demo-001.md", VALID)
            _write(d, "ATB-demo-001.report.md", REPORT + "\n" + REPORT_ROUND2)
            _write(d, "ATB-demo-001.review.md", REVIEW)
            errors = agent_check.check_tasks(d, check_paths=False)
            self.assertTrue(any("verdict=pass" in e for e in errors), errors)

    def test_blocked_requires_questions(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "ATB-demo-001.md", VALID)
            _write(d, "ATB-demo-001.report.md", REPORT)
            _write(d, "ATB-demo-001.review.md", REVIEW.replace("pass", "blocked"))
            errors = agent_check.check_tasks(d, check_paths=False)
            self.assertTrue(any("questions 为空" in e for e in errors), errors)

    def test_orphan_handoff_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            _write(d, "ATB-demo-001.report.md", REPORT)
            errors = agent_check.check_tasks(d, check_paths=False)
            self.assertTrue(any("找不到对应任务单" in e for e in errors), errors)

    def test_role_docs_are_present_and_not_draft(self):
        for name in ("README.md", "manager.md", "worker.md", "reviewer.md"):
            path = os.path.join(ROOT, "agents", name)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            self.assertNotIn("DRAFT", text, name)
        with open(os.path.join(ROOT, "agents", "manager.md"), encoding="utf-8") as f:
            manager = f.read()
        self.assertIn("禁止读取", manager)
        self.assertIn("atb/readers/", manager)


if __name__ == "__main__":
    unittest.main()
