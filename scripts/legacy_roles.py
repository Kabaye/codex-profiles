"""Retire pre-migration role ownership after codex-config has taken over."""
from __future__ import annotations

from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import re

import manage_instructions as instructions

WORKERS = {"sol-worker.toml", "luna-worker.toml"}
ALIASES = {"profile-default.toml", "profile-worker.toml", "profile-explorer.toml"}
STATE = Path("profiles/roles-state.json")


def load(home: Path) -> dict | None:
    raw = instructions.read(home / STATE)
    if raw is None:
        return None
    state = json.loads(raw)
    if (not isinstance(state, dict) or type(state.get("version")) is not int
            or state["version"] not in {1, 2, 3} or not isinstance(state.get("profile"), str)
            or state["profile"] not in {*instructions.MANIFEST["profiles"], "lite"}):
        raise ValueError("Unknown or malformed legacy profile role state")
    owned = state.get("owned")
    if not isinstance(owned, dict) or (state["version"] == 1 and not owned):
        raise ValueError("Missing profile role ownership manifest")
    allowed = ({f"codex-profiles/{name}" for name in WORKERS} if state["version"] == 3
               else WORKERS | ALIASES | {"terra-computer.toml"})
    for name, digest in owned.items():
        if name not in allowed or not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("Unsafe filename or hash in profile role state")
    return state


@contextmanager
def migration(home: Path, dry_run: bool):
    """Serialize retirement with config sync. Never create a lock for a preview."""
    if instructions.read(home / STATE) is None:
        yield None
        return
    lock = home / ".agent-roles.lock"
    for path in (lock, home / "profiles/roles.lock", home / "routing-rules/roles.lock"):
        if path.exists() or path.is_symlink():
            raise ValueError(f"Another role operation may be active; review {path.name}")
    if not dry_run:
        lock.mkdir()
    try:
        yield load(home)
    finally:
        if not dry_run:
            lock.rmdir()


def retirement(home: Path, state: dict) -> dict[Path, bytes]:
    """Only former aliases and our old record can be removed by this manager."""
    retired = {}
    transferred = {}
    for name, sha in state["owned"].items():
        path = home / "agents" / name
        raw = instructions.read(path)
        if name in ALIASES:
            if raw is None or hashlib.sha256(raw).hexdigest() != sha:
                raise ValueError(f"Legacy alias changed or missing: {name}")
            retired[path] = raw
        else:
            transferred[f"codex-config/{path.name}"] = raw
    if transferred:
        message = "Run codex-config sync-roles before releasing legacy profile roles"
        raw = instructions.read(home / "codex-config/roles-state.json")
        config = json.loads(raw) if raw is not None else None
        if not isinstance(config, dict) or config.get("version") != 1 or not isinstance(config.get("owned"), dict):
            raise ValueError(message)
        for name, previous in transferred.items():
            current = instructions.read(home / "agents" / name)
            if previous is not None or current is None or hashlib.sha256(current).hexdigest() != config["owned"].get(name):
                raise ValueError(message)
    record = home / STATE
    raw = instructions.read(record)
    if raw is None or json.loads(raw) != state:
        raise ValueError("Profile role ownership changed during preflight; retry")
    retired[record] = raw
    return retired
