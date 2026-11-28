# -*- coding: utf-8 -*-
"""web.py 差分测试：bs4 完整解析 vs 标准库降级解析，核心字段必须一致。

完整依赖环境会真正跑两条路径；最小依赖环境两条都走降级，测试仍应通过。
"""

import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from atb.dispatch import read_file  # noqa: E402

HTML = """<!doctype html>
<html><head><title>页面标题</title>
<meta name="description" content="摘要">
</head><body>
<h1>主标题</h1>
<h2>小节</h2>
<p>第一段内容。</p>
<p>第二段 <a href="/x">链接</a> 内容。</p>
<ul><li>列表一</li><li>列表二</li></ul>
<table><tr><th>列</th></tr><tr><td>值</td></tr></table>
<script>var hidden = 1;</script>
</body></html>
"""


def _paragraph_text(doc) -> str:
    return "\n".join(b.text for b in doc.blocks if b.type == "paragraph")


def _table_rows(doc):
    return [b.meta.get("rows") for b in doc.blocks if b.type == "table"]


def _headings(doc):
    return [(b.level, b.text) for b in doc.blocks if b.type == "heading"]


class WebFallbackDiffTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "a.html")
        with open(self.path, "w", encoding="utf-8") as f:
            f.write(HTML)

    def tearDown(self):
        self.tmp.cleanup()

    def test_fallback_matches_full_on_core_fields(self):
        full = read_file(self.path)
        with mock.patch.dict(sys.modules, {"bs4": None}):
            fallback = read_file(self.path)

        self.assertEqual(full.format, "html")
        self.assertEqual(fallback.format, "html")
        self.assertEqual(full.format_id, "html")
        self.assertEqual(fallback.format_id, "html")
        self.assertTrue(any("beautifulsoup4" in w or "降级" in w
                            for w in fallback.warnings), fallback.warnings)

        self.assertEqual(full.metadata.get("title"), fallback.metadata.get("title"))
        self.assertEqual(full.metadata.get("links"), fallback.metadata.get("links"))
        self.assertEqual(full.metadata.get("images"), fallback.metadata.get("images"))
        self.assertEqual(full.metadata.get("tables"), fallback.metadata.get("tables"))
        self.assertEqual(_headings(full), _headings(fallback))
        self.assertEqual(_paragraph_text(full), _paragraph_text(fallback))
        self.assertEqual(_table_rows(full), _table_rows(fallback))
        self.assertEqual(_table_rows(full), [[["列"], ["值"]]])
        self.assertNotIn("hidden", fallback.text())


if __name__ == "__main__":
    unittest.main()
