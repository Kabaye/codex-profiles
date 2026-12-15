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

For work tasks, OpenCode and Cursor are equal primary executors in both modes.
New assignments default to corporate Sonnet (`litellm/sonnet`) on OpenCode and Claude Sonnet 5.5 Medium (`claude-sonnet-5-5-medium`) on Cursor.
Aim for approximately **50/50 by count of new unpinned bounded assignments**.
Alternate the initial route using available assignment history and record the executor and model.
When there is no history, either route may start. An explicit user-selected route takes precedence.

Keep assignment files and results for both executors under the target repository's `temp/agents/`, including scouts and resumed sessions.

Corrections and technical continuations keep their original executor and model unless the user requests a change. They count as the same assignment. Do not run both executors on the same assignment or split/rerun work just to balance the ratio. The policy uses the available task history, so the observed ratio can vary across unrelated chats. Optional Code Fast scouting is separate from implementation-route balancing. In Team, corporate assignments share its three-job limit.

New Cursor assignments use `--model "claude-sonnet-5-5-medium"` with Max Mode off and `exploreSubagentModel=inherit`. Verify the selected model before launch and stop and report if unavailable. The user can explicitly select Cursor Auto Cost (`auto-smart[optimize_for=cost]`) or OpenCode Luna (`litellm/global.openai.gpt-6-luna`) on their respective routes. Verify Cost before running Auto Cost. Only explicit quota exhaustion of the selected primary route permits fallback to native Codex under its native delegation instructions. Record quota fallback separately from the initial route. Native Luna uses high in both profiles.

Invoke the installed `opencode` and `cursor-agent` commands directly by name from PATH with the selected model. The Work profile contains the invocation examples. Cursor uses the installed standard launcher without new proxy/wrapper scripts, absolute launcher paths, versioned runtime selection or direct Node/index.js invocation. If that launcher is missing or broken, preserve the error and stop. Repair the installation separately before retrying the same route.

Every OpenCode/Cursor assignment explicitly prohibits local builds and compilation (including through tests) and in-app browser use, and requires cloud CI verification for the pushed commit. The managed `work-code` prompt carries the same constraints and reports build verification as pending when CI is unavailable or outside its assignment. The read-only `work-scout` has no shell access.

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
