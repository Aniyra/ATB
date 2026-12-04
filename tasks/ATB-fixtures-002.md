# ATB-fixtures-002 — 为 pdf/docx/xlsx/pptx 生成器补 `--force` 守卫

## id
`ATB-fixtures-002`

## goal
四个 Office/PDF fixture 生成器与已实现的 `mp3/mp4/png/jpg` 一致：当样本 sha256 与 `expect.json` 不一致时拒绝覆盖，只有显式 `--force` 才允许重写。不改任何 reader，不改格式声明。

## contract
- interface: `tests/fixtures/{pdf,docx,xlsx,pptx}/_make/make_fixture.py` 的 `main()`；命令行开关 `--force`。
- error_code: `none`（生成器脚本，不经过 `AtbError`）。
- registry_entry: 不变；`declared_level`、`fixtures`、`min_metadata_keys` 均不动。

## acceptance
```bat
python -m unittest discover -s tests
python main.py formats --matrix --check
python tools/freeze_baseline.py --check
python tools/agent_check.py
```

## scope.allow
- `tests/fixtures/pdf`
- `tests/fixtures/docx`
- `tests/fixtures/xlsx`
- `tests/fixtures/pptx`
- `docs/matrix.full.json`
- `docs/matrix.minimal.json`
- `docs/MATRIX.md`
- `README.md`
- `STATE.md`

## scope.deny
- `requirements.txt`
- `requirements-minimal.txt`
- `docs/claims_baseline.json`
- `atb/readers/`
- `atb/formats_registry.py`
- `.git/`
- `reports/`
- `.venv/`
- `dist/`
- `build/`
- `__pycache__/`

## dod
- [ ] 四个生成器在样本 sha256 与 `expect.json` 不一致时 exit 非 0，并提示 `--force`
- [ ] 加 `--force` 后才覆盖
- [ ] 未篡改样本时重复运行仍生成相同 sha256
- [ ] 重生成 `docs/matrix.full.json` / `docs/matrix.minimal.json` 并 `--write-docs`
- [ ] 双环境测试与 `--matrix --check`、`freeze_baseline --check` 全绿
- [ ] `python tools/agent_check.py` 通过
