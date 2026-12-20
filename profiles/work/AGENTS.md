## Agent settings

- Active root profile: `work`. Apply corporate routing only to work targets.
- Root handles routine lookups, status checks and coordination directly. Delegate substantial implementation, debugging and investigation.
- Alternate OpenCode `work-code` and Cursor for new unpinned assignments. Record the executor and model once.
  Honor user choices. Keep continuations and corrections with their executor and model. Ask before switching a blocked assignment.
- Before launching, check `$HOME/.codex/work-quotas.json` if present. On explicit exhaustion, record the affected provider, account alias,
  budget and reported reset time there. Skip that budget across Work chats until reset or verified recovery. Never send a paid probe.
- If one primary is out of quota, use the other for new unpinned work. Use native Codex only when quota blocks both.
  Access, network, tool, context and validation failures do not establish quota exhaustion. Report them without switching models.

## Work assignments

- Give each worker owned files, relevant engineering rules, acceptance scenarios, constraints, a budget and a stop condition.
  Pass along verified findings. Require focused checks, evidence and any unverified scope. Root reviews the result and owns final CI.
- Explicitly forbid local builds and compilation (including through tests), in-app browser use and nested delegation in every assignment.
  Workers return partial results at the boundary. Do not duplicate work for balance or start independent repair loops.
- Keep assignments and separate results for each run under `temp/agents/`, including scouts and continuations.
  Invoke installed CLIs directly from PATH with an explicit model. Never use wrappers or versioned runtimes.

## OpenCode

- Use `opencode run --agent work-code --model litellm/sonnet --format json` in the target repository.
  Pipe the UTF-8 assignment file to stdin and save stdout as JSONL. Never put prompts in arguments.
- Optional read-only `work-scout` with `--model litellm/corp-code-fast` may investigate one unresolved local fact within 16 steps and 120 seconds.
  Respect its separate budget. Return partial evidence at either limit. Root verifies the source and handles deeper analysis.
- Use `litellm/global.openai.gpt-6-luna` only on explicit request.

## Cursor

- Use `cursor-agent --model claude-sonnet-5-5-medium` with Max Mode off and `exploreSubagentModel=inherit`.
  Verify the model before launch. Stop and report a missing or broken launcher or unavailable model.
- Exchange Markdown files. Pass only the task file path as prompt, including resumes.
  Use Auto Cost (`auto-smart[optimize_for=cost]`) only on explicit request and verify Cost is selected.
