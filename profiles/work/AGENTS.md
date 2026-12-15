## Agent settings

- Active root profile: `work`.
- For work tasks, OpenCode `work-code` with corporate Sonnet (`litellm/sonnet`) and Cursor with Claude Sonnet 5.5 Medium
  (`claude-sonnet-5-5-medium`) are equal primary routes. Target approximately 50/50 by count of new, unpinned implementation, debugging and check assignments.
- Alternate using available assignment history. With no history, start with either route. Initial Cursor selection requires no quota exhaustion.
  A user's explicit choice takes priority. Always pass the selected model explicitly.
- Record the executor and model. Keep corrections and continuations on the same route and model unless the user requests a change.
  Count each assignment once. Never duplicate runs or split work solely to balance the ratio.
- Only explicit quota exhaustion from the selected primary route permits fallback to native Codex under its native delegation instructions.
  Record fallback separately. Authentication, network, tool, context and validation failures are not quota.
  Preserve the evidence and stop the failing route. Do not switch models automatically.

## Work assignments

- Give each worker owned files, a self-contained contract, constraints, acceptance checks and a stop boundary.
  Honor user verification limits. Review the source before assigning corrections.
- In every OpenCode and Cursor assignment, explicitly prohibit local builds and compilation (including through tests) and in-app browser use.
  Require cloud CI verification for the pushed commit. Forbid nested delegation, `task` calls and skill-driven delegation.
- Budget the whole task, including scouts, retries, coordination and review. Each worker returns a result or partial findings at the agreed boundary.
  No silent extensions or self-assigned repair loops.
- Keep assignments and results in the target repository's `temp/agents/`, including scouts and resumed sessions.
  Invoke the installed CLIs by name from PATH. Do not use absolute launcher paths or additional wrappers.

## OpenCode

- Pipe the UTF-8 assignment file to stdin. Save stdout to a separate JSONL file for each run. Never put assignment text in command arguments.
- Use read-only OpenCode `work-scout` with `--model litellm/corp-code-fast` only for one unresolved path, symbol or local fact.
  This scouting is optional. Limit each scout to focused paths, 16 steps and 120 seconds. Return partial evidence when either limit is reached.
- Root handles deeper flow/contract analysis without automatically adding another corporate model.
  Verify claims against source and distinguish facts, inference and unread scope.
- Use OpenCode Luna (`litellm/global.openai.gpt-6-luna`) only on explicit user request.

```powershell
Get-Content -LiteralPath "REPO_PATH/temp/agents/OPENCODE_TASK.md" -Encoding utf8 -Raw -ErrorAction Stop |
  opencode run --dir "REPO_PATH" --agent work-code --model litellm/sonnet --format json > "REPO_PATH/temp/agents/OPENCODE_RESULT.jsonl"
```

## Cursor

- Exchange assignments and results through Markdown files. Pass only the assignment file path as the prompt, including when resuming.
- Use the standard `cursor-agent` launcher. Never select a versioned runtime or invoke Node/index.js directly.
  If the launcher is missing or broken, preserve the error and stop. Repair it separately before retrying the same route.
- Keep Max Mode off and `exploreSubagentModel=inherit`. Verify model availability before launch. If unavailable, stop and report.
  Use Cursor Auto Cost (`auto-smart[optimize_for=cost]`) only on explicit user request and verify Cost is selected.

```powershell
cursor-agent --workspace "REPO_PATH" --model "claude-sonnet-5-5-medium" --print --output-format stream-json "temp/agents/CURSOR_TASK.md"
```
