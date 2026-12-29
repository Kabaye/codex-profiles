# Codex Profiles

Choose one environment, `work` or `private`. Both use the same native delegation settings and the same four global roles.
[Codex Config](https://github.com/Kabaye/codex-config) owns the role files, shared delegation rules, account policy,
browser policy and skill installation. This repository owns the root defaults, native concurrency and routing by environment.

## Sources

The root [AGENTS.md](AGENTS.md) governs repository maintenance only. Each profile installs the sources listed in the manifest.

| File | Purpose |
| --- | --- |
| `manifest.json` | Shared settings, instruction sources and destinations |
| `shared/config.toml` | Root model and effort, context management, three concurrent native Codex subagents and optional wait settings |
| `profiles/private/AGENTS.md` | Private instructions for native delegation |
| `profiles/work/AGENTS.md` | Corporate routing and the native fallback |
| `profiles/work/opencode-agents.json` | Optional named OpenCode agents |

Both profiles install a single marked block in `$CODEX_HOME/AGENTS.md`. The manager preserves the separate `codex-config`
block and user text. When upgrading an earlier split layout, it retires only verified managed blocks in `WORK.md` and `PRIVATE.md`.

For manual assembly, merge the keys in `shared/config.toml` into `$CODEX_HOME/config.toml`. Place the selected profile's
instruction fragments in manifest order between the profile markers. Install the four role definitions from `codex-config`.
Commented wait settings are optional and measured in milliseconds.

## Work routing

Root handles routine lookups, status and coordination. Substantial work alternates between available OpenCode and Cursor executors.
Keep a user's selection and continuations pinned. Ask before moving a blocked assignment. Native fallback for new work requires confirmation
that quotas block both primary routes for the assignment. Consider OpenCode's Cloud and Internal budgets separately.
After a transient failure, check partial results and retry on the same route.
Access denials remain binding. Continue independent work while a route is blocked.
Work allows up to ten concurrent Cursor and OpenCode jobs combined, independent of the three native Codex slots.

The Work instructions use `$HOME/.codex/work-quotas.json` as a local record of confirmed denials across chats on one machine.
Agents maintain it when a provider reports exhaustion. Keep only the provider, nonsecret account alias, budget and provider reset time.
Never store credentials or request contents. An unknown reset requires verified recovery. Separate budgets stay eligible.
This is an instruction for the agent, with no background process or launcher wrapper.

Root supplies the relevant rules, evidence and limits and verifies delivery and CI. Workers return focused findings.
For bounded changes, OpenCode `work-code` can select `litellm/corp-chat-max` on the Internal budget, including when Cloud is exhausted.
The read-only OpenCode scout uses Code Fast for quick lookups and can use Chat Max for a focused code trace or contract question.
See [Work instructions](profiles/work/AGENTS.md) for model IDs and limits.

### Launch examples

Use a distinct result path for each run. Cursor defaults to Auto Cost. Reserve `claude-sonnet-5-5-medium` for hard tasks.
Keep continuations on the original executor and model.

```powershell
Get-Content -LiteralPath "REPO_PATH/temp/agents/OPENCODE_TASK.md" -Encoding utf8 -Raw -ErrorAction Stop |
  opencode run --dir "REPO_PATH" --agent work-code --model litellm/sonnet --format json > "REPO_PATH/temp/agents/OPENCODE_RESULT.jsonl"
```

```powershell
cursor-agent --workspace "REPO_PATH" --model "auto-smart[optimize_for=cost]" --print --output-format stream-json "temp/agents/CURSOR_TASK.md"
```

## Apply and remove

Use PowerShell 7 and Python 3.11+ from this checkout. Install or update `codex-config` first. On an existing Work machine
the following sequence migrates verified Sol and Luna files and keeps the selected root model and effort.
Use `private` instead of `work` on a Private machine.

```powershell
../codex-config/manage.ps1 sync-roles
../codex-config/manage.ps1 sync-instructions -Profile work
python -X utf8 scripts/manage_profile.py install work --preserve-root --dry-run
python -X utf8 scripts/manage_profile.py install work --preserve-root
python -X utf8 scripts/manage_profile.py status
```

An explicit install without `--preserve-root` applies the shared root defaults. Start a new chat after restarting Codex
to load changed roles and settings.

```powershell
# Apply shared defaults on a Private computer
python -X utf8 scripts/manage_profile.py install private

# Refresh only the installed profile's instructions
python -X utf8 scripts/manage_profile.py sync-instructions --dry-run
python -X utf8 scripts/manage_profile.py sync-instructions

# Remove profile-owned settings and instructions
python -X utf8 scripts/manage_profile.py remove --dry-run
python -X utf8 scripts/manage_profile.py remove
```

The active profile and ownership hashes live in `$CODEX_HOME/profiles/instructions-state.json`. A full profile update
retires the former role record after verifying the transfer to `codex-config`. Removing a profile preserves global and custom roles.
Conflicting edits stop the operation for review. Failed writes roll back without permanent backups.

For OpenCode, pass `--opencode-config "$HOME/.config/opencode/opencode.json"` to install, sync or remove.
Only the named agents in the manifest are managed. Omitting the option preserves the file and any recorded ownership.

## Validation

```powershell
python -X utf8 scripts/validate.py
python -X utf8 -m unittest discover -s tests -v
```

Tests use temporary homes, old installation records and synthetic configs. To verify the root model against a refreshed
local catalog, pass `--models PATH_TO_MODELS_JSON` to `scripts/validate.py`. Static checks do not establish account access or quotas.
