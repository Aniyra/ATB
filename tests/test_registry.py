# -*- coding: utf-8 -*-
"""注册表 / 声明基线 / 矩阵守恒测试（S2b）。

守五条线：
  1. README 只冻结格式表块，其他段落可自由修改；
  2. 注册表只放声明，源码里不出现结果字段；
  3. L3 只允许 26 个已有读取级断言的格式；
  4. 107 declared + 67 undeclared = 174 条矩阵分母；
  5. docs/matrix.full.json / docs/matrix.minimal.json 与实跑一致，且手工改 status 会被哈希守卫发现。
"""

import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from atb import baseline as bl  # noqa: E402
from atb import formats_registry as reg  # noqa: E402
from atb import matrix  # noqa: E402
from atb.detect import EXT_MAP, detect  # noqa: E402
from atb.dispatch import file_info, read_file  # noqa: E402
from atb.readers import READER_BY_FORMAT  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGISTRY_SRC = os.path.join(ROOT, "atb", "formats_registry.py")


class BaselineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = bl.load_baseline()

    def test_frozen_claims_table_unchanged(self):
        actual = bl.format_table_sha256(bl.read_readme())
        self.assertEqual(
            actual, self.baseline["readme"]["format_table_sha256"],
            "README 格式表块已变化：分母被改动。请先确认声明，再运行 "
            "python tools/freeze_baseline.py --write --note \"原因\"。")

    def test_baseline_verify(self):
        ok, errors = bl.verify_baseline()
        self.assertTrue(ok, errors)

    def test_hash_ignores_text_outside_table(self):
        text = bl.read_readme()
        modified = text + "\n临时说明（格式表之外）\n"
        self.assertNotEqual(modified, text)
        self.assertEqual(bl.format_table_sha256(text), bl.format_table_sha256(modified))

    def test_hash_senses_table_change(self):
        text = bl.read_readme()
        modified = text.replace("| 文档 | `pdf` |", "| 文档 | `pdf2` |", 1)
        self.assertNotEqual(modified, text)
        self.assertNotEqual(bl.format_table_sha256(text), bl.format_table_sha256(modified))

    def test_diff_reports_added_and_removed(self):
        old = {"claimed": {"a": {}, "b": {}}, "undeclared": {}, "claimed_count": 2}
        new = {"claimed": {"a": {}, "c": {}}, "undeclared": {}, "claimed_count": 2}
        diff = bl.diff_baseline(old, new)
        self.assertTrue(any("新增 1" in line and "c" in line for line in diff), diff)
        self.assertTrue(any("删除 1" in line and "b" in line for line in diff), diff)

    def test_denominator_is_conserved(self):
        b = self.baseline
        self.assertEqual(b["claimed_count"], 107)
        self.assertEqual(b["undeclared_count"], 67)
        self.assertEqual(b["family_covered_count"], 76)
        self.assertEqual(b["claimed_count"] + b["undeclared_count"],
                         len(reg.iter_formats()))
        self.assertEqual(107 + 67, len(reg.DECLARED) + len(reg.UNDECLARED))

    def test_claimed_names_match_registry(self):
        names = reg.baseline_names()
        self.assertEqual(set(names), set(self.baseline["claimed"]))
        self.assertEqual(names["ts"], "typescript")
        self.assertEqual(len({s.id for s in reg.DECLARED}), 107)

    def test_undeclared_listed_separately(self):
        ids = {s.extensions[0] for s in reg.UNDECLARED}
        self.assertEqual(ids, set(self.baseline["undeclared"]))
        self.assertFalse(ids & set(self.baseline["claimed"]))
        for spec in reg.UNDECLARED:
            self.assertFalse(spec.declared)
            self.assertIsNone(spec.declared_level)

    def test_declared_schema(self):
        for spec in reg.DECLARED:
            self.assertTrue(spec.declared)
            self.assertIn(spec.declared_level, ("L1", "L2", "L3"))
            self.assertRegex(spec.error_category, r"^E\d{2}$")
            self.assertIsInstance(spec.fixtures, tuple)
            self.assertTrue(spec.reader)

    def test_l3_is_capped_at_26(self):
        self.assertEqual(len(reg.L3_ALLOWED), 26)
        l3_ids = {s.id for s in reg.DECLARED if s.declared_level == "L3"}
        self.assertEqual(l3_ids, set(reg.L3_ALLOWED))
        self.assertEqual(sum(1 for s in reg.DECLARED if s.declared_level == "L3"), 26)
        self.assertEqual(sum(1 for s in reg.DECLARED if s.declared_level == "L2"), 81)

    def test_registry_has_no_result_fields(self):
        with open(REGISTRY_SRC, encoding="utf-8") as f:
            source = f.read().lower()
        self.assertNotIn("status", source)
        self.assertNotIn("actual_level", source)

    def test_extension_map_matches_snapshot(self):
        self.assertEqual(len(EXT_MAP), 250)
        self.assertEqual(EXT_MAP, self.baseline["ext_map_snapshot"])

    def test_every_family_has_reader(self):
        for family in set(EXT_MAP.values()):
            self.assertIn(family, READER_BY_FORMAT, family)


class TsResolverTest(unittest.TestCase):
    def test_candidates_are_one_to_many(self):
        self.assertEqual(reg.candidates_for("ts"), ("typescript", "mpegts"))

    def test_text_ts_is_typescript(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.ts")
            with open(path, "w", encoding="utf-8") as f:
                f.write("const n: number = 1;\n")
            det = detect(path)
            self.assertEqual(det.format, "code")
            self.assertEqual(det.format_id, "typescript")

    def test_binary_ts_is_mpegts(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "b.ts")
            with open(path, "wb") as f:
                f.write(b"\x00" * 128)
            det = detect(path)
            self.assertEqual(det.format, "video")
            self.assertEqual(det.format_id, "mpegts")


class FormatIdPropagationTest(unittest.TestCase):
    def test_read_file_sets_format_id(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("hello")
            doc = read_file(path)
            self.assertEqual(doc.format, "text")
            self.assertEqual(doc.format_id, "txt")
            self.assertEqual(doc.to_dict()["format_id"], "txt")
            self.assertEqual(file_info(path)["format_id"], "txt")

    def test_forced_format_id(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.bin")
            with open(path, "wb") as f:
                f.write(b"%PDF-1.7\n")
            self.assertEqual(detect(path, "docx").format_id, "docx")
            self.assertEqual(detect(path, "pdf").format_id, "pdf")

    def test_alias_format_id_is_empty_with_warning(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "app.conf")
            with open(path, "w", encoding="utf-8") as f:
                f.write("key=value\n")
            doc = read_file(path)
            self.assertEqual(doc.format_id, "")
            self.assertTrue(any("仅粗粒度声明" in w and "文本 等" in w
                                for w in doc.warnings), doc.warnings)

    def test_code_alias_warning(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "a.kt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("fun main() {}\n")
            doc = read_file(path)
            self.assertEqual(doc.format_id, "")
            self.assertTrue(any("源码 60+" in w for w in doc.warnings), doc.warnings)


class MatrixTest(unittest.TestCase):
    @staticmethod
    def _current_env() -> str:
        try:
            missing = [p for p, m in reg.DEP_MODULES.items()
                       if importlib.util.find_spec(m) is None]
        except (ImportError, ValueError):
            return "minimal"
        return "full" if not missing else "minimal"

    def test_semantic_payload(self):
        payload = matrix.semantic_payload()
        self.assertEqual(payload["denominator"],
                         {"declared": 107, "undeclared": 67,
                          "variants": 1, "total": 174})
        self.assertEqual(len(payload["formats"]), 174)
        fixture_ids = {spec.id for spec in reg.iter_formats() if spec.fixtures}
        self.assertEqual(len(fixture_ids), 20)
        for row in payload["formats"]:
            if row["format_id"] in fixture_ids:
                self.assertIn(row["status"], ("pass", "degraded", "fail"))
            else:
                self.assertEqual(row["status"], "untested")
                self.assertIsNone(row["actual_level"])
        self.assertEqual([v["format_id"] for v in payload["variants"]], ["mpegts"])
        self.assertEqual(payload["variants"][0]["status"], "untested")

    def test_fixture_manifest_matches_registry(self):
        fixture_ids = {spec.id for spec in reg.iter_formats() if spec.fixtures}
        manifest = matrix.fixture_manifest()
        self.assertEqual(len(manifest), 3 * len(fixture_ids))
        paths = {path for path, _ in manifest}
        for fid in fixture_ids:
            prefix = f"tests/fixtures/{fid}/"
            self.assertTrue(any(p.startswith(prefix) and "/sample_01." in p
                                for p in paths), fid)
            self.assertIn(prefix + "expect.json", paths)
            self.assertIn(prefix + "_make/make_fixture.py", paths)

    def test_status_precedence(self):
        base = dict(has_fixture=True, has_expect=True, hash_ok=True, ok=True,
                    error_code=None, actual_level="L3", declared_level="L3",
                    missing_deps=[])
        self.assertEqual(matrix._derive_status(**base), "pass")
        self.assertEqual(matrix._derive_status(
            **{**base, "has_fixture": False}), "untested")
        self.assertEqual(matrix._derive_status(
            **{**base, "has_expect": False}), "fail")
        self.assertEqual(matrix._derive_status(
            **{**base, "hash_ok": False}), "fail")
        self.assertEqual(matrix._derive_status(
            **{**base, "ok": False}), "fail")
        self.assertEqual(matrix._derive_status(
            **{**base, "actual_level": "L1"}), "fail")
        self.assertEqual(matrix._derive_status(
            **{**base, "actual_level": "L1", "missing_deps": ["pymupdf"]}),
            "degraded")

    def test_fixture_hash_mismatch_is_fail(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sample.bin")
            with open(path, "wb") as f:
                f.write(b"not the fixture")
            expect = {"level": "L3", "min_metadata_keys": [],
                      "block_types": [], "fixture_sha256": "0" * 64}
            status, actual, evidence = matrix._run_fixture(
                reg.get("pdf"), path, expect)
            self.assertEqual(status, "fail")
            self.assertIsNone(actual)
            self.assertEqual(evidence["error_code"], "FIXTURE_HASH_MISMATCH")

    def test_l3_with_fixture_measures_l3(self):
        with open(matrix.matrix_path("full"), encoding="utf-8") as f:
            rows = {row["format_id"]: row for row in json.load(f)["formats"]}
        for spec in reg.DECLARED:
            if spec.declared_level != "L3":
                continue
            expect = os.path.join(ROOT, "tests", "fixtures", spec.id, "expect.json")
            if os.path.exists(expect):
                self.assertEqual(rows[spec.id]["actual_level"], "L3", spec.id)
            else:
                self.assertEqual(rows[spec.id]["status"], "untested", spec.id)

    def test_expect_level_mismatch_is_fail(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sample.bin")
            with open(path, "wb") as f:
                f.write(b"x")
            expect = {"level": "L2", "fixture_sha256": "0" * 64}
            status, actual, evidence = matrix._run_fixture(
                reg.get("pdf"), path, expect)
            self.assertEqual(status, "fail")
            self.assertIsNone(actual)
            self.assertEqual(evidence["error_code"], "EXPECT_LEVEL_MISMATCH")
            self.assertEqual(evidence["expect_level"], "L2")
            self.assertEqual(evidence["declared_level"], "L3")

    def test_readme_matrix_block_is_current(self):
        self.assertEqual(matrix.check_docs(), [])
        readme = bl.read_readme()
        self.assertIn(matrix.README_START, readme)
        self.assertIn(matrix.README_END, readme)
        self.assertGreater(readme.index(matrix.README_START),
                           readme.index("## 环境要求"))

    def test_matrix_doc_has_174_rows(self):
        with open(matrix.MATRIX_DOC_PATH, encoding="utf-8") as f:
            text = f.read()
        rows = [line for line in text.splitlines() if line.startswith("| `")]
        self.assertEqual(len(rows), 174)

    def test_check_fails_on_stale_docs(self):
        full = matrix._load_matrix("full")
        minimal = matrix._load_matrix("minimal")
        matrix_md = matrix.render_matrix_md(full, minimal)
        block = matrix.render_readme_block(full, minimal)
        readme = matrix.insert_readme_block(bl.read_readme(), block)
        self.assertEqual(matrix.check_docs_texts(readme, matrix_md, full, minimal), [])

        tampered_md = matrix_md.replace(
            "| `txt` | text | L3 | pass | pass |",
            "| `txt` | text | L3 | fail | pass |", 1)
        self.assertNotEqual(tampered_md, matrix_md)
        errors = matrix.check_docs_texts(readme, tampered_md, full, minimal)
        self.assertTrue(any("docs/MATRIX.md" in e for e in errors), errors)

        tampered_readme = readme.replace(
            "| full | 20 | 0 | 0 | 154 |",
            "| full | 19 | 1 | 0 | 154 |", 1)
        self.assertNotEqual(tampered_readme, readme)
        errors = matrix.check_docs_texts(tampered_readme, matrix_md, full, minimal)
        self.assertTrue(any("README" in e for e in errors), errors)

        digest = matrix.matrix_digest(full, minimal)
        tampered_digest = matrix_md.replace(digest, "0" * 64, 1)
        self.assertNotEqual(tampered_digest, matrix_md)
        errors = matrix.check_docs_texts(readme, tampered_digest, full, minimal)
        self.assertTrue(any("matrix_digest" in e for e in errors), errors)

    def test_committed_matrices_match_current_env(self):
        self.assertEqual(matrix.check_matrix(self._current_env()), [])

    def test_both_matrices_have_same_shape(self):
        inputs = []
        for env in ("full", "minimal"):
            with open(matrix.matrix_path(env), encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["denominator"],
                             {"declared": 107, "undeclared": 67,
                              "variants": 1, "total": 174})
            self.assertEqual(len(data["formats"]), 174)
            self.assertEqual(data["environment"]["name"], env)
            self.assertNotIn("patch", data["environment"])
            self.assertRegex(data["environment"]["python"], r"^\d+\.\d+$")
            self.assertEqual(set(data["environment"]["deps"]),
                             set(reg.DEP_MODULES))
            inputs.append(data["inputs_sha256"])
        self.assertNotEqual(inputs[0], inputs[1],
                            "full/minimal 的 environment 不同，inputs_sha256 必须不同")

    def test_committed_matrix_self_hash(self):
        for env in ("full", "minimal"):
            with open(matrix.matrix_path(env), encoding="utf-8") as f:
                data = json.load(f)
            payload = {k: data[k] for k in matrix.SEMANTIC_KEYS}
            self.assertEqual(data["self_sha256"], matrix.payload_sha256(payload))

    def test_manual_status_edit_is_detected(self):
        path = matrix.matrix_path(self._current_env())
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data["formats"][0]["status"] = "fail"
        with tempfile.TemporaryDirectory() as d:
            tampered = os.path.join(d, "matrix.json")
            with open(tampered, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            errors = matrix.validate_matrix_file(tampered)
            self.assertTrue(any("哈希不一致" in e for e in errors), errors)

    def test_registry_alignment(self):
        self.assertEqual(bl.verify_registry_alignment(), [])


if __name__ == "__main__":
    unittest.main()
