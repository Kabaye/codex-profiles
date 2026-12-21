# Codex Profiles

Root models, Sol/Luna roles and native delegation instructions. [codex-config](https://github.com/Kabaye/codex-config) owns common rules, account policy, browser/Computer Use policy, Terra and skill installation.

## Files and assembly

```text
manifest.json                   Source lists, order, destinations and role selection
shared/
  config.toml                   Root defaults, context management, optional wait examples
  agents/
    sol-worker.toml             Sol 6.2 / high
    luna-worker.toml            Luna 6 / high
profiles/
  private/AGENTS.md             Private profile metadata
  work/
    AGENTS.md                   Work profile and corporate routing in both modes
    opencode-agents.json         Optional named OpenCode agents
modes/
  solo/
    config.toml                 Native delegation and wait defaults
    AGENTS.md                   Root model preference only
  team/
    config.toml                 Three concurrent subagents, empty native hint, optional wait examples
    AGENTS.md                   Common native subagent rules, limits and review policy
    private/AGENTS.md           Native primary-work instruction for Private Team
    work/AGENTS.md              Native primary-work instruction scoped to the work fallback
scripts/                        Read the manifest and apply its files
tests/                         Isolated lifecycle checks
```

**Profile** means the computer's environment: `private` or `work`. **Mode** controls native Sol/Luna delegation: `solo` installs neither, `team` installs both. Their role definitions are shared across profiles. Corporate routing belongs to the Work profile and is present in both modes. Terra is installed independently by codex-config in both profiles and remains available in either native mode. Role files describe workers; they do not start them.

Open `profiles.private.team` in **manifest.json** to see the complete Private Team recipe. Each recipe declares:

- `config`: TOML files to merge in the listed order into `$CODEX_HOME/config.toml`.
- `instructions`: destination filenames and the ordered Markdown parts for each.
- `roles`: role files to copy into `$CODEX_HOME/agents/codex-profiles/`, retaining their filenames. The destination directory is declared by `roles_directory`.

The scripts read this recipe. Models, effort, mode settings, instruction text and source selection come from files. Historical migration fingerprints and ownership checks remain implementation details.

## Manual Private Team installation

1. Combine `shared/config.toml` and `modes/team/config.toml`. Merge their keys into the existing `$CODEX_HOME/config.toml`, preserving unrelated settings and any root model/effort you selected.
2. Concatenate `profiles/private/AGENTS.md`, `modes/team/private/AGENTS.md` and `modes/team/AGENTS.md` in that order.
   Leave a blank line between files and inside the begin/end markers declared in the manifest.
   Put the result in the `codex-profiles` block of `$CODEX_HOME/AGENTS.md`, preserving the separate `codex-config` block and user text.
3. Copy the two declared Sol/Luna files from `shared/agents/` to `$CODEX_HOME/agents/codex-profiles/`. Terra lives separately in `$CODEX_HOME/agents/codex-config/`.

These are the same inputs the manager uses. No Python execution is needed to obtain their settings or instructions. When switching to Solo manually, remove the former Team-only keys and Sol/Luna role files. Restart Codex and use a new chat to load changed role/config definitions.

| Profile | Global `AGENTS.md` |
| --- | --- |
| `private` | Private profile + selected native mode |
| `work` | Work profile including corporate routing + selected native mode |

All instructions are assembled into global `AGENTS.md`. **codex-config** includes account/access rules directly, with path conditions for personal projects on work computers. Neither manager installs separate `WORK.md` or `PRIVATE.md` policies. Migration removes former managed sidecar blocks while preserving user prose. Every source list is visible in the manifest.

Native wait defaults are unchanged. Optional Code Mode and agent wait settings are kept as commented TOML examples; uncomment them to enable tuning. Values are milliseconds and control waiting, not command execution deadlines.

Team selects its primary-work instruction from `modes/team/private/AGENTS.md` or `modes/team/work/AGENTS.md`. Private keeps the direct instruction to do the main work yourself; Work scopes it to the native Codex route, which is a fallback for work tasks. Common rules in `modes/team/AGENTS.md` prefer one active worker and allow at most three delegated jobs excluding root, require explicit requests for independent review and no nested delegation. Solo loads none of these rules; its mode instructions preserve the selected root model and effort.

Universal browser/Computer Use and default language rules, Terra Computer and the explicitly selected Astra 6.2 Designer are defined only in codex-config. Each manager owns its named folder under `agents/`; Codex discovers roles recursively. Profile operations preserve the config folder and custom roles.

### Work routing

In both modes root handles routine lookups, status and coordination. Substantial work alternates between available OpenCode and Cursor executors.
Keep a user's selection and continuations pinned. Ask before moving a blocked assignment. Only confirmed exhaustion of both primary budgets
allows native fallback for new work. After a transient failure, check partial results and retry on the same route.
Access denials remain binding. Continue independent work while a route is blocked. Team's three-job limit includes external workers.

The Work instructions use `$HOME/.codex/work-quotas.json` as a local record of confirmed denials across chats on one machine.
Agents maintain it when a provider reports exhaustion. Keep only the provider, nonsecret account alias, budget and provider reset time.
Never store credentials or request contents. An unknown reset requires verified recovery. Separate budgets stay eligible.
This is an instruction for the agent, with no background process or launcher wrapper.

Root supplies the relevant rules, evidence and limits and verifies delivery and CI. Workers return focused findings.
The read-only scout has no shell access. See [Work instructions](profiles/work/AGENTS.md) for active models and constraints.

### Launch examples

Use a distinct result path for each run.

```powershell
Get-Content -LiteralPath "REPO_PATH/temp/agents/OPENCODE_TASK.md" -Encoding utf8 -Raw -ErrorAction Stop |
  opencode run --dir "REPO_PATH" --agent work-code --model litellm/sonnet --format json > "REPO_PATH/temp/agents/OPENCODE_RESULT.jsonl"
```

```powershell
cursor-agent --workspace "REPO_PATH" --model "claude-sonnet-5-5-medium" --print --output-format stream-json "temp/agents/CURSOR_TASK.md"
```

## Apply and remove

Requires Python 3.11+ and the native Codex model catalog. Run in PowerShell 7 from this checkout:

```powershell
# Explicit install applies shared root defaults; omitted --mode defaults to solo
python -X utf8 scripts/manage_profile.py install private --mode team --dry-run
python -X utf8 scripts/manage_profile.py install private --mode team
# For a work computer: install work --mode team

# Apply sources and select mode, preserving the user-selected root model/effort
python -X utf8 scripts/manage_profile.py mode team --dry-run
python -X utf8 scripts/manage_profile.py mode team
python -X utf8 scripts/manage_profile.py mode solo

# Instructions only: preserves config, role files and role state
python -X utf8 scripts/manage_profile.py sync-instructions --dry-run
python -X utf8 scripts/manage_profile.py sync-instructions
python -X utf8 scripts/manage_profile.py status

python -X utf8 scripts/manage_profile.py remove --dry-run
python -X utf8 scripts/manage_profile.py remove
```

Install and mode changes update `agents/codex-profiles/` and migrate verified former flat role files. Unrelated roles and the config namespace remain. Instruction-only sync does not update models, role effort or role ownership. Installed profile/mode and ownership hashes live under `$CODEX_HOME/profiles/`.

For an older flat installation, update codex-config first and run `../codex-config/manage.ps1 sync-roles -DryRun`, then `../codex-config/manage.ps1 sync-roles`. This moves Terra into `agents/codex-config/`. Apply the current native mode with `scripts/manage_profile.py mode team` or `mode solo` to move Sol/Luna into `agents/codex-profiles/` and release old Terra ownership. Modified flat files stop migration for review. Both managers coordinate role writes through the same short-lived `.agent-roles.lock`.

Optional OpenCode integration: pass `--opencode-config "$HOME/.config/opencode/opencode.json"` to install, mode, sync or remove. The file must already contain valid JSON. Only the named agents declared in the manifest's `opencode_agents` source are managed; providers, secrets and unrelated agents remain. Omitting the option leaves OpenCode untouched.

Modified owned instruction blocks or named OpenCode agents stop writes for review. Removal deletes owned settings and blocks, preserving unrelated content. Runtime writes roll back on failure; no permanent backup is created. Omitting a previously managed OpenCode path during removal retains its ownership record for later explicit removal.

## Validation

```powershell
python -X utf8 scripts/validate.py
python -X utf8 -m unittest discover -s tests -v
```

Tests use temporary homes and synthetic configs, including manual-versus-script assembly checks. Optional model metadata validation: `python -X utf8 scripts/validate.py --profile work --models PATH_TO_MODELS_JSON`. Static checks do not establish model entitlement, quota behavior or actual GUI tools.
