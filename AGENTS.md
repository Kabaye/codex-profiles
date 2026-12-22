## Rule updates

- Edit routing in `profiles/<profile>/AGENTS.md`. Keep shared instructions in `codex-config/common/AGENTS.md`.
- Before changing a rule, find every affected local and remote repository, installed target and dependent guide.
  Update them in the same task, including any copies in `codex-config` or `codex-skills`. Preserve unrelated edits.
- Validate both profiles and sync the active profile without changing its selection or root model.
  Verify the installation and each affected repository's default branch against the source after pushing. Report any skipped or stale copy.
