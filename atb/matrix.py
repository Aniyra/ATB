# -*- coding: utf-8 -*-
"""格式矩阵：从注册表派生 174 条声明，按环境实跑 fixture，写入 docs/matrix.<env>.json。

结果与声明物理隔离：
  - atb/formats_registry.py 只放声明（declared / declared_level / fixtures / deps）
  - docs/matrix.full.json / docs/matrix.minimal.json 只放结果

``inputs_sha256`` 是 provenance（来源指纹），不是 stale-detection。它证明矩阵来自
哪份注册表、哪份 baseline、哪些 fixture 与环境；stale-detection 由 ``--check``
把 committed payload 与 fresh build 对比完成。
"""

import datetime
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional

import config
from . import baseline, dispatch
from . import formats_registry as reg
from .errors import AtbError
from .models import ReadOptions

ROOT = config.BASE_DIR
REGISTRY_PATH = os.path.join(ROOT, "atb", "formats_registry.py")
BASELINE_PATH = baseline.BASELINE_PATH
FIXTURE_ROOT = os.path.join(ROOT, "tests", "fixtures")
README_PATH = os.path.join(ROOT, "README.md")
MATRIX_DOC_PATH = os.path.join(ROOT, "docs", "MATRIX.md")
README_START = "<!-- MATRIX:START -->"
README_END = "<!-- MATRIX:END -->"
TOOL_VERSION = config.APP_VERSION
ENVS = ("full", "minimal")
SEMANTIC_KEYS = ("environment", "inputs_sha256", "denominator", "formats", "variants")
LEVEL_SCORE = {"L1": 1, "L2": 2, "L3": 3}


class MatrixInputError(RuntimeError):
    """矩阵输入不完整（例如 fixture 存在但 expect.json / 生成器缺失）。"""


def matrix_path(env: str) -> str:
    if env not in ENVS:
        raise ValueError(f"env 必须是 {ENVS}，收到 {env!r}")
    return os.path.join(ROOT, "docs", f"matrix.{env}.json")


def _git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                             capture_output=True, text=True, timeout=5)
        return out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _sha256_file(path: str) -> str:
    """计算文件 sha256；文本文件先做换行归一化（CRLF/CR → LF）。

    不归一化会让同一份提交在 Windows（CRLF 检出）与 Linux（LF 检出）得到不同摘要，
    `inputs_sha256` 随平台漂移，CI 必然失败。二进制文件按原字节计算。
    """
    with open(path, "rb") as f:
        data = f.read()
    if b"\x00" not in data:
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            pass
        else:
            data = text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _module_available(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def environment_fingerprint(name: str) -> dict:
    """{name, python: major.minor, platform, deps: {package: available}}。"""
    return {
        "name": name,
        "python": f"{sys.version_info.major}.{sys.version_info.minor}",
        "platform": sys.platform,
        "deps": {package: _module_available(module)
                 for package, module in sorted(reg.DEP_MODULES.items())},
    }


def detect_env_name() -> str:
    """full 当且仅当 DEP_MODULES 全部可导入，否则 minimal。仅用于 --check。"""
    return "full" if all(_module_available(module)
                         for module in reg.DEP_MODULES.values()) else "minimal"


def fixture_manifest() -> List[List[str]]:
    """[(relative_path, sha256)]：sample_01.*、expect.json、_make 生成器。"""
    if not os.path.isdir(FIXTURE_ROOT):
        return []
    entries: List[List[str]] = []
    for name in sorted(os.listdir(FIXTURE_ROOT)):
        folder = os.path.join(FIXTURE_ROOT, name)
        if name.startswith("_") or not os.path.isdir(folder):
            continue
        samples = sorted(f for f in os.listdir(folder) if f.startswith("sample_01."))
        expect = os.path.join(folder, "expect.json")
        if not samples and not os.path.exists(expect):
            continue
        if samples and not os.path.exists(expect):
            raise MatrixInputError(f"{folder}: fixture 存在但缺少 expect.json")
        if expect and not samples:
            raise MatrixInputError(f"{folder}: expect.json 存在但缺少 sample_01.<ext>")
        generator = os.path.join(folder, "_make", "make_fixture.py")
        if not os.path.exists(generator):
            raise MatrixInputError(f"{folder}: 缺少 _make/make_fixture.py 生成器")
        for path in (os.path.join(folder, samples[0]), expect, generator):
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            entries.append([rel, _sha256_file(path)])
    return entries


def inputs_sha256(environment: dict) -> str:
    payload = {
        "registry_sha256": _sha256_file(REGISTRY_PATH),
        "baseline_sha256": _sha256_file(BASELINE_PATH),
        "fixtures": fixture_manifest(),
        "environment": environment,
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _untested_evidence(reason: str, *, expect_level: Optional[str] = None,
                       declared_level: Optional[str] = None) -> dict:
    return {
        "ok": None,
        "error_code": None,
        "missing_deps": [],
        "missing_metadata": [],
        "fixture_sha256": None,
        "expect_level": expect_level,
        "declared_level": declared_level,
        "reason": reason,
        "measured": None,
    }


def _read_expect(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        expect = json.load(f)
    expect.setdefault("min_text_chars", 1)
    expect.setdefault("min_table_rows", 1)
    expect.setdefault("min_table_columns", 2)
    expect.setdefault("min_metadata_keys", [])
    expect.setdefault("block_types", [])
    return expect


def _missing_deps(spec: reg.FormatSpec) -> List[str]:
    return [package for package in spec.external_deps
            if not _module_available(reg.DEP_MODULES.get(package, package))]


def _measure_level(doc, spec: reg.FormatSpec, expect: dict):
    """返回 (actual_level, measured_components)。"""
    measured = {
        "l1": {"format_id": doc.format_id, "expected_format_id": spec.id,
               "mime": doc.mime, "satisfied": False},
        "l2": {"missing": [], "satisfied": False},
        "l3": {"missing_block_types": [], "text_chars": len(doc.text()),
               "tables": [], "satisfied": False},
        "actual_level": None,
    }
    if not doc.ok:
        return None, measured

    l1 = bool(doc.format_id == spec.id and doc.mime)
    measured["l1"]["satisfied"] = l1
    if not l1:
        return None, measured

    missing = [key for key in expect.get("min_metadata_keys", [])
               if key not in doc.metadata]
    measured["l2"]["missing"] = missing
    measured["l2"]["satisfied"] = not missing
    if missing:
        measured["actual_level"] = "L1"
        return "L1", measured

    present = {block.type for block in doc.blocks}
    missing_blocks = [t for t in expect.get("block_types", []) if t not in present]
    measured["l3"]["missing_block_types"] = missing_blocks
    tables = []
    for block in doc.blocks:
        if block.type == "table":
            rows = block.meta.get("rows") or []
            tables.append({"rows": len(rows),
                           "columns": max((len(row) for row in rows), default=0)})
    measured["l3"]["tables"] = tables

    text_ok = len(doc.text()) >= int(expect.get("min_text_chars", 1))
    table_ok = True
    if "table" in expect.get("block_types", []):
        min_rows = int(expect.get("min_table_rows", 1))
        min_cols = int(expect.get("min_table_columns", 2))
        table_ok = any(t["rows"] >= min_rows and t["columns"] >= min_cols
                       for t in tables)
    l3 = not missing_blocks and text_ok and table_ok
    measured["l3"]["satisfied"] = l3
    actual = "L3" if l3 else "L2"
    measured["actual_level"] = actual
    return actual, measured


def _reason(actual: Optional[str], spec: reg.FormatSpec,
            missing_deps: List[str]) -> str:
    if actual is None:
        return "L1 未满足"
    if spec.declared_level and LEVEL_SCORE.get(actual, 0) >= LEVEL_SCORE[spec.declared_level]:
        return f"{actual} 满足声明 {spec.declared_level}"
    if missing_deps:
        return f"{actual} < {spec.declared_level}；缺依赖 {', '.join(missing_deps)}"
    return f"{actual} < {spec.declared_level}；非依赖原因"


def _read_document(spec: reg.FormatSpec, fixture_abs: str):
    """视频走临时 frame_dir，避免矩阵运行污染 reports/。"""
    if spec.family == "video":
        with tempfile.TemporaryDirectory(prefix="atb_matrix_") as tmp:
            return dispatch.read_file(
                fixture_abs, ReadOptions(frames=1, frame_dir=tmp))
    return dispatch.read_file(fixture_abs)


def _run_fixture(spec: reg.FormatSpec, fixture_abs: str, expect: dict):
    fixture_sha = _sha256_file(fixture_abs)
    missing_deps = _missing_deps(spec)
    expect_level = expect.get("level")
    evidence = {
        "ok": None,
        "error_code": None,
        "missing_deps": missing_deps,
        "missing_metadata": [],
        "fixture_sha256": fixture_sha,
        "expect_level": expect_level,
        "declared_level": spec.declared_level,
        "reason": "",
        "measured": None,
    }
    if expect_level != spec.declared_level:
        evidence["error_code"] = "EXPECT_LEVEL_MISMATCH"
        evidence["reason"] = (f"expect.level={expect_level} != "
                              f"declared_level={spec.declared_level}")
        return "fail", None, evidence

    expected_sha = expect.get("fixture_sha256")
    if expected_sha != fixture_sha:
        evidence["ok"] = False
        evidence["error_code"] = "FIXTURE_HASH_MISMATCH"
        evidence["reason"] = f"fixture_sha256 不匹配：expect={expected_sha} actual={fixture_sha}"
        return "fail", None, evidence

    try:
        doc = _read_document(spec, fixture_abs)
    except AtbError as e:
        evidence["ok"] = False
        evidence["error_code"] = e.code
        evidence["reason"] = f"read_file raised {e.code}"
        return "fail", None, evidence
    except Exception as e:
        evidence["ok"] = False
        evidence["error_code"] = type(e).__name__
        evidence["reason"] = f"read_file raised {type(e).__name__}: {e}"
        return "fail", None, evidence

    actual, measured = _measure_level(doc, spec, expect)
    evidence["ok"] = doc.ok
    evidence["missing_metadata"] = measured["l2"]["missing"]
    evidence["reason"] = _reason(actual, spec, missing_deps)
    evidence["measured"] = measured
    status = _derive_status(
        has_fixture=True, has_expect=True, hash_ok=True, ok=doc.ok,
        error_code=None, actual_level=actual,
        declared_level=spec.declared_level, missing_deps=missing_deps)
    return status, actual, evidence


def _derive_status(*, has_fixture: bool, has_expect: bool, hash_ok: bool,
                   ok: bool, error_code: Optional[str], actual_level: Optional[str],
                   declared_level: Optional[str], missing_deps: List[str]) -> str:
    """状态优先级（B1），degraded 只允许出现在 actual < declared 且缺可选依赖时。"""
    if not has_fixture:
        return "untested"
    if not has_expect:
        return "fail"
    if not hash_ok:
        return "fail"
    if not ok or error_code:
        return "fail"
    if LEVEL_SCORE.get(actual_level, 0) >= LEVEL_SCORE.get(declared_level, 0):
        return "pass"
    if ok and missing_deps:
        return "degraded"
    return "fail"


def _record(spec: reg.FormatSpec) -> dict:
    fixtures = list(spec.fixtures)
    if not fixtures:
        status, actual = "untested", None
        evidence = _untested_evidence("no fixture",
                                      declared_level=spec.declared_level)
    else:
        fixture_rel = fixtures[0]
        fixture_abs = os.path.join(ROOT, fixture_rel)
        expect_abs = os.path.join(os.path.dirname(fixture_abs), "expect.json")
        has_fixture = os.path.exists(fixture_abs)
        has_expect = os.path.exists(expect_abs)
        if not has_fixture:
            status, actual = "untested", None
            evidence = _untested_evidence("fixture path 不存在",
                                          declared_level=spec.declared_level)
        elif not has_expect:
            status, actual = "fail", None
            evidence = _untested_evidence(
                "fixture 存在但缺少 expect.json",
                declared_level=spec.declared_level)
            evidence["ok"] = False
            evidence["error_code"] = "EXPECT_MISSING"
            evidence["fixture_sha256"] = _sha256_file(fixture_abs)
        else:
            try:
                expect = _read_expect(expect_abs)
            except Exception as e:
                status, actual = "fail", None
                evidence = _untested_evidence(
                    f"expect.json 无法读取：{type(e).__name__}: {e}",
                    declared_level=spec.declared_level)
                evidence["ok"] = False
                evidence["error_code"] = "EXPECT_INVALID"
                evidence["fixture_sha256"] = _sha256_file(fixture_abs)
            else:
                status, actual, evidence = _run_fixture(
                    spec, fixture_abs, expect)
    return {
        "format_id": spec.id,
        "declared": spec.declared,
        "declared_level": spec.declared_level,
        "actual_level": actual,
        "status": status,
        "fixtures": fixtures,
        "evidence": evidence,
        "warnings": [] if spec.declared else ["README 未声明；EXT_MAP 已接受"],
    }


def _variant_record(spec: reg.FormatSpec) -> dict:
    return {
        "format_id": spec.id,
        "declared": False,
        "declared_level": None,
        "actual_level": None,
        "status": "untested",
        "fixtures": [],
        "evidence": _untested_evidence("resolver variant；不计入 174 分母"),
        "warnings": [spec.note] if spec.note else [],
    }


def semantic_payload() -> dict:
    formats = [_record(spec) for spec in (*reg.DECLARED, *reg.UNDECLARED)]
    variants = [_variant_record(spec) for spec in reg.VARIANTS.values()]
    return {
        "denominator": {
            "declared": len(reg.DECLARED),
            "undeclared": len(reg.UNDECLARED),
            "variants": len(reg.VARIANTS),
            "total": len(formats),
        },
        "formats": formats,
        "variants": variants,
    }


def payload_sha256(payload: dict) -> str:
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def build_matrix(env: str) -> dict:
    environment = environment_fingerprint(env)
    payload = {
        **semantic_payload(),
        "environment": environment,
        "inputs_sha256": inputs_sha256(environment),
    }
    return {
        **payload,
        "checked_at": datetime.datetime.now(datetime.timezone.utc)
                      .replace(microsecond=0).isoformat(),
        "tool_version": TOOL_VERSION,
        "commit": _git_commit(),
        "self_sha256": payload_sha256(payload),
    }


def write_matrix(env: str) -> dict:
    data = build_matrix(env)
    path = matrix_path(env)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return data


def validate_matrix_file(path: str, expected_env: Optional[str] = None) -> List[str]:
    """校验单个已提交矩阵：自哈希、分母、format-id 集、provenance。"""
    if not os.path.exists(path):
        return [f"缺少 {path}；运行 python main.py formats --matrix --env <full|minimal>"]
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    errors: List[str] = []
    payload = {key: data.get(key) for key in SEMANTIC_KEYS}
    if data.get("self_sha256") != payload_sha256(payload):
        errors.append(f"{path} 自校验哈希不一致：文件可能被手工编辑")

    expected_denominator = {"declared": 107, "undeclared": 67,
                            "variants": 1, "total": 174}
    if payload.get("denominator") != expected_denominator:
        errors.append(f"{path} denominator={payload.get('denominator')}，"
                      f"期望 {expected_denominator}")

    rows = payload.get("formats") or []
    ids = {row.get("format_id") for row in rows}
    expected_ids = {spec.id for spec in (*reg.DECLARED, *reg.UNDECLARED)}
    if ids != expected_ids or len(rows) != len(expected_ids):
        errors.append(f"{path} format-id 集合与注册表不一致")
    variant_ids = {row.get("format_id") for row in payload.get("variants") or []}
    if variant_ids != set(reg.VARIANTS):
        errors.append(f"{path} variants={sorted(variant_ids)}，"
                      f"期望 {sorted(reg.VARIANTS)}")

    environment = payload.get("environment") or {}
    if expected_env and environment.get("name") != expected_env:
        errors.append(f"{path} environment.name={environment.get('name')!r}，"
                      f"期望 {expected_env!r}")
    try:
        actual_inputs = inputs_sha256(environment)
    except Exception as e:
        errors.append(f"{path} 无法重算 inputs_sha256：{type(e).__name__}: {e}")
    else:
        if payload.get("inputs_sha256") != actual_inputs:
            errors.append(f"{path} inputs_sha256 与 registry/baseline/fixture/environment 不一致")
    return errors


def _same_environment(recorded: dict, current: dict) -> bool:
    return (recorded.get("python") == current.get("python")
            and recorded.get("platform") == current.get("platform")
            and recorded.get("deps") == current.get("deps"))


def check_matrix(env: str) -> List[str]:
    """校验两个已提交矩阵与文档；只把当前 env 的文件与 fresh build 对比。不写文件。"""
    errors: List[str] = []
    ok, base_errors = baseline.verify_baseline()
    if not ok:
        errors.extend(base_errors)
    errors.extend(baseline.verify_registry_alignment())

    for name in ENVS:
        errors.extend(validate_matrix_file(matrix_path(name), expected_env=name))

    path = matrix_path(env)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            committed = json.load(f)
        fresh = build_matrix(env)
        if _same_environment(committed.get("environment") or {},
                             fresh["environment"]):
            for key in SEMANTIC_KEYS:
                if committed.get(key) != fresh[key]:
                    errors.append(f"{path} 的 {key} 与 {env} 实跑不一致")
    try:
        errors.extend(check_docs())
    except MatrixInputError as e:
        errors.append(str(e))
    return errors


# ── 生成文档 ─────────────────────────────────────────────────
def _load_matrix(env: str) -> dict:
    path = matrix_path(env)
    if not os.path.exists(path):
        raise MatrixInputError(f"缺少 {path}")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _payload_from_matrix(data: dict) -> dict:
    return {key: data.get(key) for key in SEMANTIC_KEYS}


def matrix_digest(full: dict, minimal: dict) -> str:
    payload = {"full": _payload_from_matrix(full),
               "minimal": _payload_from_matrix(minimal)}
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _status_map(data: dict) -> Dict[str, dict]:
    return {row["format_id"]: row for row in data.get("formats") or []}


def _status_counts(data: dict) -> Dict[str, int]:
    counts = {"pass": 0, "degraded": 0, "fail": 0, "untested": 0}
    for row in data.get("formats") or []:
        status = row.get("status", "untested")
        counts[status] = counts.get(status, 0) + 1
    return counts


def _table_rows(rows: List[dict], maps: Dict[str, Dict[str, dict]]) -> List[str]:
    out = []
    for row in rows:
        fid = row["format_id"]
        spec = reg.get(fid)
        family = spec.family if spec else "—"
        level = row.get("declared_level") or "—"
        fixture = ", ".join(row.get("fixtures") or []) or "—"
        full_status = maps["full"].get(fid, {}).get("status", "MISSING")
        minimal_status = maps["minimal"].get(fid, {}).get("status", "MISSING")
        out.append(f"| `{fid}` | {family} | {level} | {full_status} | "
                   f"{minimal_status} | {fixture} |")
    return out


def render_matrix_md(full: dict, minimal: dict) -> str:
    digest = matrix_digest(full, minimal)
    maps = {"full": _status_map(full), "minimal": _status_map(minimal)}
    rows = full.get("formats") or []
    declared = [r for r in rows if r.get("declared")]
    undeclared = [r for r in rows if not r.get("declared")]
    return (
        "# ATB 格式矩阵\n\n"
        "自动生成，禁止手改。数据来源：`docs/matrix.full.json` / "
        "`docs/matrix.minimal.json`。\n\n"
        "- 分母：107 declared + 67 undeclared = 174\n"
        "- resolver 变体：`mpegts`（不计入分母）\n"
        f"- matrix_digest: `{digest}`\n\n"
        "## 口径说明\n\n"
        "- `full` / `minimal` 列是实跑状态，`untested` 显式保留，不隐藏。\n"
        "- 音频/图片的 L3 由 `heading` / `kv` / `image` 块满足；"
        "这与文档类 L3（结构 + 正文）语义不同，不要按文档结构理解。\n"
        "- `mp3` / `mp4` / `png` / `jpg` 的 fixture 字节依赖 PyAV / Pillow 版本；"
        "生成器与版本见 `tests/fixtures/_make/README.md`。\n\n"
        "## 已声明（107）\n\n"
        "| format_id | family | declared_level | full | minimal | fixture |\n"
        "|---|---|---|---|---|---|\n"
        + "\n".join(_table_rows(declared, maps)) + "\n\n"
        "## 未声明（67）\n\n"
        "| format_id | family | declared_level | full | minimal | fixture |\n"
        "|---|---|---|---|---|---|\n"
        + "\n".join(_table_rows(undeclared, maps)) + "\n"
    )


def render_readme_block(full: dict, minimal: dict) -> str:
    digest = matrix_digest(full, minimal)
    f, m = _status_counts(full), _status_counts(minimal)
    return (
        f"{README_START}\n"
        "### 格式矩阵摘要（自动生成，禁止手改）\n\n"
        "- 分母：107 declared + 67 undeclared = 174；"
        "另有 1 个 resolver 变体 `mpegts`（不计入分母）。\n"
        "- 完整 174 行：[docs/MATRIX.md](docs/MATRIX.md)\n"
        f"- matrix_digest: `{digest}`\n\n"
        "| 环境 | pass | degraded | fail | untested |\n"
        "|---|---|---|---|---|\n"
        f"| full | {f['pass']} | {f['degraded']} | {f['fail']} | {f['untested']} |\n"
        f"| minimal | {m['pass']} | {m['degraded']} | {m['fail']} | {m['untested']} |\n\n"
        "> 音频/图片的 L3 由 `heading` / `kv` / `image` 块满足，"
        "与文档类 L3 语义不同。\n"
        f"{README_END}"
    )


def insert_readme_block(readme: str, block: str) -> str:
    start = readme.find(README_START)
    end = readme.find(README_END)
    if start != -1 and end != -1 and end > start:
        return readme[:start] + block + readme[end + len(README_END):]
    lines = readme.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.strip() == "## 环境要求":
            prefix = "".join(lines[:i + 1])
            suffix = "".join(lines[i + 1:]).lstrip("\n")
            return prefix + "\n" + block + "\n\n" + suffix
    raise MatrixInputError("README 缺少「## 环境要求」标题，无法插入矩阵摘要")


def write_docs() -> tuple:
    full, minimal = _load_matrix("full"), _load_matrix("minimal")
    matrix_md = render_matrix_md(full, minimal)
    block = render_readme_block(full, minimal)
    os.makedirs(os.path.dirname(MATRIX_DOC_PATH), exist_ok=True)
    with open(MATRIX_DOC_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(matrix_md)
    with open(README_PATH, encoding="utf-8") as f:
        readme = f.read()
    with open(README_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(insert_readme_block(readme, block))
    return MATRIX_DOC_PATH, README_PATH


def check_docs_texts(readme: str, matrix_md: str, full: dict,
                     minimal: dict) -> List[str]:
    errors: List[str] = []
    expected_md = render_matrix_md(full, minimal)
    if matrix_md != expected_md:
        errors.append("docs/MATRIX.md 与 committed 矩阵不一致（可能过期或手改）")
    block = render_readme_block(full, minimal)
    if readme != insert_readme_block(readme, block):
        errors.append("README 矩阵摘要块与 committed 矩阵不一致（可能过期或手改）")
    digest = matrix_digest(full, minimal)
    for label, text in (("docs/MATRIX.md", matrix_md), ("README", readme)):
        found = re.search(r"matrix_digest:\s*`([0-9a-f]{64})`", text)
        if not found:
            errors.append(f"{label} 缺少 matrix_digest")
        elif found.group(1) != digest:
            errors.append(f"{label} matrix_digest 不匹配")
    return errors


def check_docs() -> List[str]:
    full, minimal = _load_matrix("full"), _load_matrix("minimal")
    if not os.path.exists(MATRIX_DOC_PATH):
        return [f"缺少 {MATRIX_DOC_PATH}；运行 python main.py formats --matrix --write-docs"]
    with open(MATRIX_DOC_PATH, encoding="utf-8") as f:
        matrix_md = f.read()
    with open(README_PATH, encoding="utf-8") as f:
        readme = f.read()
    return check_docs_texts(readme, matrix_md, full, minimal)
