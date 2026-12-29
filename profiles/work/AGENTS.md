## Agent settings

- Active root profile: `work`. Apply corporate routing only to work targets.
- Root handles routine lookups, status and coordination. Delegate substantial implementation, debugging and investigation.
- Alternate OpenCode `work-code` and Cursor for new unpinned assignments. Record the executor and model once.
  Honor user choices. Keep continuations and corrections with that executor and model.
- Check `$HOME/.codex/work-quotas.json` if present before launch. Record explicit exhaustion by provider, account alias, budget and reported reset time.
  Skip that budget across Work chats until reset or verified recovery. Never send a paid probe.
- For new unpinned work, choose a primary route with a suitable available budget. Track OpenCode Cloud and Internal separately.
  Use native Codex only when quota blocks both primary routes for the assignment.
  Access, network, tool, context and validation failures do not establish quota exhaustion.
- Check partial results before retrying a transient failure on the same route. Continue independent work and preserve the original assignment.
  Ask before switching a blocked assignment. Respect denials and report the specific blocker if no authorized route remains.

## Work assignments

- Run up to ten concurrent Cursor and OpenCode jobs combined for independent work. Count them separately from native Codex subagents.
- Give each worker owned files, relevant rules, acceptance scenarios, evidence, constraints, a budget and a stop condition.
  Require focused checks and unverified scope. Root reviews the result and owns final CI.
- Explicitly forbid local builds and compilation (including tests), in-app browser use and nested delegation in each assignment.
  Return partial results at the boundary. Avoid duplicate work and independent repair loops.
- Store each assignment and separate result under `temp/agents/`, including scouts and continuations.
  Invoke installed CLIs directly from PATH with an explicit model. Never use wrappers or versioned runtimes.

## OpenCode

- For implementation in the target repository, default to `opencode run --agent work-code --model litellm/sonnet --format json`.
  For a bounded change, select `opencode run --agent work-code --model litellm/corp-chat-max --format json` on the Internal budget.
  This option is also available for new unpinned work when the Cloud budget is exhausted and the Internal budget is available.
  Pipe the UTF-8 assignment file to stdin and save stdout as JSONL. Never put prompts in arguments.
- Optional read-only `work-scout` investigates one unresolved question within 16 steps and 120 seconds.
  Use `--model litellm/corp-code-fast` for paths, symbols and quick facts. Select `--model litellm/corp-chat-max` when the question requires tracing behavior or a contract across a few functions.
  Pick one model for the question. Both use the separate OpenCode Internal budget. Return partial evidence at either limit.
  Root verifies the source and handles deeper analysis.
- Use `litellm/global.openai.gpt-6-luna` only on explicit request.

## Cursor

- Default to Auto Cost with `cursor-agent --model "auto-smart[optimize_for=cost]"`. Reserve `--model claude-sonnet-5-5-medium` for hard tasks.
  Keep Max Mode off and `exploreSubagentModel=inherit`. Verify the selected model and Cost setting for Auto before launch.
  Stop the route and report a missing or broken launcher or unavailable model.
- Exchange Markdown files. Pass only the task file path as prompt, including resumes.

## Native delegation

- On the native Codex route only (fallback for work tasks), do the main work yourself.
  Delegate only substantial independent work alongside your own implementation. Reuse a suitable existing subagent when possible.
