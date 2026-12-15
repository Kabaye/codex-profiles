## Team mode

- Use the user-selected root model and effort.
- When delegating, prefer one active worker. Add workers for worthwhile independent work.
  Allow at most three delegated jobs total, including native agents, external CLI jobs and waiting jobs. Exclude root.
- Use `sol_worker` for native implementation, debugging and complex or uncertain tasks.
  Use `luna_worker` for mechanical edits, exploration and routine checks. Return growing complexity to root.
- Give each worker owned files, a bounded task, constraints and checks. Use `fork_turns = "none"`.
- Workers complete their assignment and checks directly, with delegation disabled.
- Independent review only when the user explicitly requests one.
