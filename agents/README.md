> S6 骨架：契约由 `tools/agent_check.py` 机械校验；worktree 必须人工创建（见文末冲突说明）。

# agents/ — 多 Agent 骨架

本目录只放**角色契约**，不放实现。验收仍只有一套：`docs/matrix.*.json` + `docs/MATRIX.md` + 146+ 测试，
不引入第二个真相来源。

## 角色

| 文件 | 角色 | 能改代码 |
|---|---|---|
| `manager.md` | 拆任务、定契约、验收判定 | 否 |
| `worker.md` | 单文件 owner，按任务单实现 | 是（仅 scope.allow） |
| `reviewer.md` | 只读审查，产出意见 | 否 |

## 规则

1. 一个任务单 = 一个 `tasks/<id>.md`，字段来自 `tasks/TEMPLATE.md`；由 `python tools/agent_check.py` 机械校验。
2. 一个文件同一时刻只能有一个 owner：`scope.allow` 路径不得跨任务重叠（`agent_check` 会拒绝）。
3. 信息防火墙：manager 与 reviewer 的上下文只到目录图、任务状态、接口签名；不读 `atb/readers/*.py` 的实现体。
4. 验收命令必须是既有门禁（unittest / `formats --matrix --check` / `--write-docs` / `freeze_baseline --check`）。
   不接受 `pytest`、`skip`、`assert True`、`except: pass`。
5. 首个任务只做一个小模块，跑通契约后再并行。
6. 角色之间不直接对话，用 `<id>.report.md` / `<id>.review.md` 交接（见 `tasks/README.md`）；
   `agent_check` 校验轮次交替与 verdict 枚举。

## 与项目硬规则的冲突（已知，未绕过）

`git worktree add` 会写入 `.git/worktrees/`，而 AGENTS.md 明令禁止 agent 读写 `.git/`。
因此 worktree 由人工在受控环境创建，agent 只在给定工作目录内工作；`agent_check` 不触碰 `.git/`。
