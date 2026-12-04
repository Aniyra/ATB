# Tasks

- One owner per file while a task is open.
- Acceptance must be reproducible commands, not prose.
- Stop on ambiguity; do not infer missing inputs.
- No “looks fine” / “should work” evidence. Paste the command and its output.
- Keep `scope.allow` / `scope.deny` explicit; do not touch denied paths.
- Definition of done must be mechanically checkable.
- Generated files (`docs/MATRIX.md`, README matrix block, `docs/matrix.*.json`) are written by tooling, never by hand.

## 交接文件（角色之间的通信通道）

任务单派发后不再修改；之后的往返用两个后缀文件承载，由 `python tools/agent_check.py` 校验。

- `tasks/<id>.report.md` — worker 每轮写，按 `## round N` 分轮，每轮含
  `### changes`、`### commands`、`### questions`。命令必须带退出码。
- `tasks/<id>.review.md` — reviewer 每轮写，含 `### findings`、`### verdict`；
  verdict 只能是 `pass` / `reject` / `blocked`。

状态机：

1. 先有 report round 1，review round N 只能对应已存在的 report round N。
2. `verdict: reject` 之后，worker 才能写 report round N+1。
3. `verdict: pass` 之后不得再出现新的 report round。
4. `verdict: blocked` 时，该轮 report 的 `### questions` 不能为空。
5. 交接文件名 `<id>` 必须与任务单文件名、`## id` 三者一致。

