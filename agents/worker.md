> DRAFT — S6 paused, not validated, do not use as instructions.

# worker — 单文件 owner

## 允许修改
- 仅任务单 `scope.allow` 内的路径，且同一时刻只有一个 worker 持有该路径

## 必须
- 先读再改；不猜测接口
- 改完跑任务单 acceptance 的全部命令，贴真实输出
- 若 acceptance 与现状冲突，停下并报告，不改断言

## 禁止
- 修改 `requirements.txt`、MCP 工具名/参数、`docs/claims_baseline.json`
- 改 reader 对外行为而不写「行为变更」条目
- 用空文件、改扩展名、手搓字节造 fixture
- 触碰 `scope.deny` 或 `.git/`
- 顺手重构 `scope.allow` 之外的代码
