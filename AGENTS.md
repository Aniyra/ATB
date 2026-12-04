# AGENTS.md — ATB working contract

## Purpose
ATB (All Tool Box) is a read-only, AI-Agent-oriented file toolbox: detect → parse → unified `Document`.
Python 3.10+, standard library + optional dependencies, zero MCP SDK dependency.

## Directory map
- `main.py` — CLI entry (`read/text/info/scan/formats/doctor/mcp/...`).
- `atb/` — detection, dispatch, models, output, MCP server, errors, baseline, matrix.
- `atb/readers/` — readers: text, office, pdf, web, data, media, video, archive, misc.
- `tests/` — unittest suite; `tests/fixtures/<id>/` holds `sample_01.<ext>`, `expect.json`, `_make/make_fixture.py`.
- `docs/` — frozen `docs/claims_baseline.json`; generated `docs/MATRIX.md`, `docs/matrix.full.json`, `docs/matrix.minimal.json`; `FORMAT_AUDIT.md`.
- `tools/` — `freeze_baseline.py`, `agent_check.py`（任务单契约校验）, `version.py`（版本号推导与 tag 校验）。
- `tasks/` — 任务单（`TEMPLATE.md` + 具体任务）；`<id>.report.md` / `<id>.review.md` 为角色交接通道，由 `agent_check.py` 校验。
- `agents/` — manager / worker / reviewer 角色契约（信息防火墙、单文件 owner）。
- `skills/atb/SKILL.md` — agent-facing skill: when to use ATB, tool choice, token budget.
- `requirements.txt` (full) / `requirements-minimal.txt` (stdlib + Pillow + PyYAML).

## Hard rules
1. `status` / `actual_level` never appear in `atb/formats_registry.py`; results live only in matrix JSON.
2. Registry is declaration-only: `declared`, `declared_level`, `fixtures`, `external_deps`, `min_metadata_keys`.
3. Frozen claims table = README block `## 支持的格式` → `## 环境要求`.
   Never replace it with generated matrix content.
   Manual claim edits are allowed only through `python tools/freeze_baseline.py --write --note "..."`,
   which prints the added/removed names and the denominator change.
4. The generated README summary lives after `## 环境要求`, between `<!-- MATRIX:START -->` / `<!-- MATRIX:END -->`.
5. No reader behavior changes without a reported “行为变更” entry. Do not change MCP tool names/parameters or `requirements.txt`.
6. Every fixture needs `sample_01.<ext>`, `expect.json`, `_make/make_fixture.py`; no empty files, renamed extensions, or hand-crafted invalid bytes.
7. `expect.json.level` must equal the registry `declared_level`; mismatch is `fail` (`EXPECT_LEVEL_MISMATCH`).
8. `minimal` = stdlib + Pillow + PyYAML; all other optional parsers absent. Never mix zero-dep and Pillow/PyYAML matrices.
9. `--check` fresh-compares only when the current environment fingerprint (`python` / `platform` / `deps`) equals the committed one; otherwise structural/provenance checks only.
10. Video matrix reads must use `tempfile.TemporaryDirectory()` + `ReadOptions(frames=1, frame_dir=tmp)`; never write `reports/`.
11. Version comes from Conventional Commits via `tools/version.py`; a tag must be `vX.Y.Z`,
    equal `config.APP_VERSION`, and match the commit types (`!` / `BREAKING CHANGE:` → major).
    Historical tags are never re-cut; see `CHANGELOG.md`.

## Add a format — 6 steps
1. Add the claim to the frozen README table; run `python tools/freeze_baseline.py --write --note "..."`.
2. Add the `FormatSpec` and `FIXTURES` entry in `atb/formats_registry.py`.
3. Add fixture + `expect.json` + `_make/make_fixture.py`; generate offline and deterministically.
4. Regenerate both matrices in their matching environments: `python main.py formats --matrix --env full` and `--env minimal`.
5. Run `python main.py formats --matrix --write-docs`.
6. Run `python main.py formats --matrix --check`, `python -m unittest discover -s tests`, `python tools/freeze_baseline.py --check`.

## Release replay / renumbering
Before replaying or renumbering a release, compare the old and new tags:

```bat
git diff <old-tag> <new-tag> --stat
```

Only version strings, `README.md`, `STATE.md`, and generated matrix files
(`docs/MATRIX.md`, `docs/matrix.*.json`) may differ. Any difference under `tools/` or
`atb/` must be explained line by line before tagging. v2.0.0 silently dropped the v1.4.1
cp1252 fix (`tools/freeze_baseline.py` stdout/stderr UTF-8 reconfigure) this way.

## Commands
- `python main.py formats --matrix --check`
- `python main.py formats --matrix --write-docs`
- `python tools/freeze_baseline.py --check`
- `python tools/agent_check.py`
- `python tools/version.py --next`
- `python tools/version.py --check --tag vX.Y.Z`
- `python -m unittest discover -s tests`

## Forbidden directories
Do not read or modify: `.venv/ dist/ build/ reports/ .git/ __pycache__/`.
Do not modify `*.ico` or `*.png`; generated PNG fixtures under `tests/fixtures/` are the only exception.
