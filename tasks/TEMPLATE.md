# Task template

## id
`ATB-<area>-<nnn>`

## goal
One paragraph; state the observable outcome, not the activity.

## contract
- interface: files / functions / CLI / MCP names that must not change, or must be added.
- error_code: expected `ATB-Exxxx`, or `none`.
- registry_entry: `format_id` / `declared_level` / `fixtures` changes, if any.

## acceptance
Executable commands, each with expected exit code or output:

```bat
python -m unittest discover -s tests
python main.py formats --matrix --check
python tools/freeze_baseline.py --check
```

## scope.allow
- List the files/directories this task may modify.

## scope.deny
- `requirements.txt`
- MCP tool names/parameters
- `docs/claims_baseline.json` unless explicitly allowed
- reader behavior unless a “行为变更” entry is reported

## dod
- [ ] acceptance commands pass in both `full` and `minimal`
- [ ] no `status` / `actual_level` in `atb/formats_registry.py`
- [ ] generated docs are current (`--check` exit 0)
- [ ] every reported number has a reproducing command
