# -*- coding: utf-8 -*-
"""声明基线：解析 README 格式表、冻结分母、校验表块哈希。

只冻结「## 支持的格式 → ## 环境要求」这一段，不改 README 其他部分，
避免改错别字/徽章就触发分母重算。
"""

import hashlib
import json
import os
import re
from typing import Dict, List, Tuple

import config
from .formats_registry import DECLARED, UNDECLARED, extension_map

ROOT = config.BASE_DIR
README_PATH = os.path.join(ROOT, "README.md")
BASELINE_PATH = os.path.join(ROOT, "docs", "claims_baseline.json")

SECTION_START = "## 支持的格式"
SECTION_END = "## 环境要求"
ALIAS_LABELS = {"text": "文本 等", "code": "源码 60+", "binary": "未知二进制 任意"}
FORMAT_ID_OVERRIDES = {"ts": "typescript"}


def read_readme(path: str = README_PATH) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def format_table_text(readme: str) -> str:
    """返回格式表所在段的规范化文本（去行尾空白、去空行）。"""
    _, sep, rest = readme.partition(SECTION_START)
    if not sep:
        raise ValueError(f"README 缺少「{SECTION_START}」")
    body = rest.split(SECTION_END, 1)[0]
    return "\n".join(line.rstrip() for line in body.splitlines() if line.strip())


def format_table_sha256(readme: str) -> str:
    return hashlib.sha256(format_table_text(readme).encode("utf-8")).hexdigest()


def parse_claims(readme: str) -> Dict[str, dict]:
    """逐行解析 README 表格，返回 name -> {rows, line, claim_complete}。"""
    lines = readme.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == SECTION_START)
    except StopIteration:
        raise ValueError(f"README 缺少「{SECTION_START}」")

    claims: Dict[str, dict] = {}
    for i in range(start + 1, len(lines)):
        raw = lines[i].strip()
        if not raw:
            continue
        if not raw.startswith("|"):
            break
        cells = [c.strip() for c in raw.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if set(cells[0]) <= set("-: "):
            continue
        if cells[0] == "类别":
            continue

        category, fmt_cell = cells[0], cells[1]
        tokens = re.findall(r"`([^`]+)`", fmt_cell)
        if not tokens:
            m = re.search(r"（(.*?)）", fmt_cell)
            if m:
                tokens = [t.strip() for t in m.group(1).split("/") if t.strip()]
        complete = not any(k in fmt_cell for k in ("等", "…", "60+", "任意"))

        for token in tokens:
            name = token.strip().lower().rstrip("…").strip().strip("`")
            if not name or name.isdigit() or name == "任意":
                continue
            claims.setdefault(name, {"rows": [], "line": i + 1,
                                     "claim_complete": complete})
            claims[name]["rows"].append(category)
    return claims


def compute_baseline(readme: str, ext_map: Dict[str, str]) -> dict:
    claims = parse_claims(readme)
    claimed_names = list(claims)
    extra = sorted(set(ext_map) - set(claimed_names))
    family_covered = {"text": [], "code": [], "binary": []}
    drift: List[str] = []
    for ext in extra:
        family = ext_map[ext]
        if family in family_covered:
            family_covered[family].append(ext)
        else:
            drift.append(ext)

    return {
        "schema_version": 2,
        "readme": {
            "path": "README.md",
            "format_table_sha256": format_table_sha256(readme),
            "format_table_text": format_table_text(readme),
            "format_table_lines": "102-124",
        },
        "format_id_semantics": {
            "empty_means": "无具体格式条目（仅被宽口径声明覆盖），不是解析失败",
            "alias_warning": "仅粗粒度声明（<分组>），无具体格式条目",
        },
        "claimed_count": len(claimed_names),
        "claimed": {
            name: {
                "format_id": FORMAT_ID_OVERRIDES.get(name, name),
                "rows": claims[name]["rows"],
                "line": claims[name]["line"],
                "claim_complete": claims[name]["claim_complete"],
            }
            for name in claimed_names
        },
        "undeclared_count": len(drift),
        "undeclared": {ext: ext_map[ext] for ext in drift},
        "family_covered_count": sum(len(v) for v in family_covered.values()),
        "family_covered": family_covered,
        "ext_map_snapshot": dict(sorted(ext_map.items())),
    }


def load_baseline(path: str = BASELINE_PATH) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def diff_baseline(old: dict, new: dict) -> List[str]:
    """返回人类可读的增减差异。"""
    out: List[str] = []
    for key in ("claimed", "undeclared"):
        old_set, new_set = set(old.get(key, {})), set(new.get(key, {}))
        added, removed = sorted(new_set - old_set), sorted(old_set - new_set)
        if added:
            out.append(f"{key} 新增 {len(added)}：{', '.join(added)}")
        if removed:
            out.append(f"{key} 删除 {len(removed)}：{', '.join(removed)}")
    for key in ("claimed_count", "undeclared_count", "family_covered_count"):
        if old.get(key) != new.get(key):
            out.append(f"{key}：{old.get(key)} -> {new.get(key)}")
    old_ext, new_ext = old.get("ext_map_snapshot", {}), new.get("ext_map_snapshot", {})
    if old_ext != new_ext:
        added = sorted(set(new_ext) - set(old_ext))
        removed = sorted(set(old_ext) - set(new_ext))
        changed = sorted(k for k in set(old_ext) & set(new_ext) if old_ext[k] != new_ext[k])
        if added:
            out.append(f"ext_map 新增 {len(added)}：{', '.join(added)}")
        if removed:
            out.append(f"ext_map 删除 {len(removed)}：{', '.join(removed)}")
        if changed:
            out.append(f"ext_map 改族 {len(changed)}：{', '.join(changed)}")
    return out


def verify_baseline(path: str = BASELINE_PATH) -> Tuple[bool, List[str]]:
    """校验已提交 baseline 与当前 README + 注册表是否一致。"""
    old = load_baseline(path)
    new = compute_baseline(read_readme(), extension_map())
    errors: List[str] = []
    if old.get("readme", {}).get("format_table_sha256") != new["readme"]["format_table_sha256"]:
        errors.append("README 格式表块哈希变化：分母可能被改动")
    for key in ("claimed_count", "undeclared_count", "family_covered_count"):
        if old.get(key) != new[key]:
            errors.append(f"{key} 不一致：baseline={old.get(key)} 实际={new[key]}")
    for key, label in (("claimed", "声明"), ("undeclared", "未声明")):
        old_set, new_set = set(old.get(key, {})), set(new.get(key, {}))
        added, removed = sorted(new_set - old_set), sorted(old_set - new_set)
        if added:
            errors.append(f"{label}新增：{', '.join(added)}")
        if removed:
            errors.append(f"{label}删除：{', '.join(removed)}")
    if old.get("ext_map_snapshot") != new["ext_map_snapshot"]:
        errors.append("扩展名映射快照变化")
    return not errors, errors


def verify_registry_alignment(path: str = BASELINE_PATH) -> List[str]:
    """注册表声明与 baseline 冻结分母的交叉校验。"""
    old = load_baseline(path)
    errors: List[str] = []
    if len(DECLARED) != old.get("claimed_count"):
        errors.append(f"DECLARED={len(DECLARED)} 与 claimed_count="
                      f"{old.get('claimed_count')} 不一致")
    if len(UNDECLARED) != old.get("undeclared_count"):
        errors.append(f"UNDECLARED={len(UNDECLARED)} 与 undeclared_count="
                      f"{old.get('undeclared_count')} 不一致")
    declared_ids = {s.id for s in DECLARED}
    claimed_ids = {v["format_id"] for v in old.get("claimed", {}).values()}
    if declared_ids != claimed_ids:
        missing = sorted(claimed_ids - declared_ids)
        extra = sorted(declared_ids - claimed_ids)
        if missing:
            errors.append(f"注册表缺少 baseline 声明的 format_id：{', '.join(missing)}")
        if extra:
            errors.append(f"注册表多出 baseline 未声明的 format_id：{', '.join(extra)}")
    return errors
