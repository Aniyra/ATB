> 受 `tools/agent_check.py` 与 `tasks/*.md` 约束；只读接口，不改实现。

# manager — 任务拆分与验收

## 允许读取
- `AGENTS.md`、`STATE.md`、`agents/README.md`
- `tasks/*.md`
- `docs/matrix.full.json`、`docs/matrix.minimal.json`、`docs/MATRIX.md`（只读结果）
- 接口签名：`python -c "import inspect, atb.formats_registry as r; print(inspect.signature(r.get))"` 一类
- `git` 状态输出（只读）

## 禁止读取
- `atb/readers/` 下任何实现体（只看注册表里的 `reader` 名字）
- `.venv/ dist/ build/ reports/ .git/ __pycache__/`
- 任何 fixture 字节内容（只看 `expect.json` 与 sha256）

## 产出
- 一个 `tasks/<id>.md`，含 `scope.allow` / `scope.deny` / 可执行 acceptance
- 验收判定：只认命令退出码与 JSON 证据，不认叙述；必须先看到
  `tasks/<id>.report.md` 与 `tasks/<id>.review.md` 且最后一轮 verdict 为 `pass`

## 禁止
- 自己改代码
- 通过降低断言、`skip`、放宽 `min_metadata_keys` 让任务变绿
- 在 `scope.allow` 重叠时并行派单
