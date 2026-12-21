"""Upgrade former profile-owned roles without republishing them."""
from pathlib import Path
import hashlib
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import manage_profile as lifecycle
import manage_instructions as instructions


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class RoleOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name) / "home"
        self.record = self.home / "profiles" / "roles-state.json"
        self.record.parent.mkdir(parents=True)
        self.agents = self.home / "agents"

    def snapshot(self):
        return {p.relative_to(self.home).as_posix(): p.read_bytes()
                for p in self.home.rglob("*") if p.is_file()}

    def previous(self, names, version=3):
        data = {"version": version, "profile": "work", "mode": "team" if names else "solo",
                "owned": {name: sha(b"previous") for name in names}}
        self.record.write_text(json.dumps(data), encoding="utf-8")

    def transferred(self, *filenames):
        folder = self.agents / "codex-config"
        folder.mkdir(parents=True)
        owned = {}
        for filename in filenames:
            raw = f"# global fixture {filename}\n".encode()
            (folder / filename).write_bytes(raw)
            owned["codex-config/" + filename] = sha(raw)
        state = self.home / "codex-config" / "roles-state.json"
        state.parent.mkdir()
        state.write_text(json.dumps({"version": 1, "owned": owned}), encoding="utf-8")

    def test_existing_solo_state_upgrades_without_a_selector_or_duplicate_ownership(self):
        self.previous([])
        old = f"{instructions.BEGIN}\nprevious fixture\n{instructions.END}"
        (self.home / "AGENTS.md").write_text(old, encoding="utf-8")
        state = self.record.with_name(instructions.STATE)
        state.write_text(json.dumps({"version": 1, "profile": "work", "mode": "solo",
                                     "owned": {"AGENTS.md": instructions.digest(old)}}), encoding="utf-8")
        self.transferred("sol-worker.toml", "luna-worker.toml")
        initial = self.snapshot()
        preview = lifecycle.apply(self.home, "work", dry_run=True)
        self.assertEqual(self.snapshot(), initial)
        self.assertIn(str(Path("profiles/roles-state.json")), preview["files"])
        self.assertEqual(lifecycle.apply(self.home, "work")["files"], preview["files"])
        self.assertFalse(self.record.exists())
        self.assertNotIn("mode", json.loads(state.read_text()))
        self.assertIn("max_concurrent_threads_per_session = 3", (self.home / "config.toml").read_text())
        self.assertEqual(lifecycle.apply(self.home, "work")["files"], [])

    def test_existing_worker_ownership_requires_verified_handoff(self):
        self.previous(["codex-profiles/sol-worker.toml", "codex-profiles/luna-worker.toml"])
        self.transferred("sol-worker.toml", "luna-worker.toml")
        old = self.agents / "codex-profiles/sol-worker.toml"
        old.parent.mkdir()
        old.write_bytes(b"previous")
        new = self.agents / "codex-config/sol-worker.toml"
        for case in ("duplicate", "changed", "missing"):
            with self.subTest(case=case):
                if case == "changed":
                    old.unlink()
                    new.write_bytes(b"modified")
                if case == "missing":
                    new.unlink()
                before = self.snapshot()
                for dry_run in (True, False):
                    with self.assertRaisesRegex(ValueError, "codex-config sync-roles"):
                        lifecycle.apply(self.home, "work", dry_run=dry_run)
                    self.assertEqual(self.snapshot(), before)

    def test_config_and_custom_roles_survive_release_profile_switch_and_remove(self):
        workers = ["sol-worker.toml", "luna-worker.toml"]
        self.previous(["codex-profiles/" + filename for filename in workers])
        self.transferred(*workers)
        (self.agents / "custom.toml").write_text("independent\n")
        before = self.snapshot()
        del before["profiles/roles-state.json"]
        for profile in ("work", "private", None):
            lifecycle.apply(self.home, profile)
            self.assertFalse(self.record.exists())
            self.assertEqual({name: raw for name, raw in self.snapshot().items()
                              if name.startswith(("agents/", "codex-config/"))}, before)

    def test_legacy_flat_terra_and_workers_release_only_after_sync(self):
        names = ["terra-computer.toml", "sol-worker.toml", "luna-worker.toml"]
        self.previous(names, version=2)
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "codex-config sync-roles"):
            lifecycle.apply(self.home, "private")
        self.assertEqual(self.snapshot(), before)
        self.transferred(*names)
        lifecycle.apply(self.home, "private")
        self.assertFalse(self.record.exists())
        self.assertEqual({p.name for p in self.agents.rglob("*.toml")}, set(names))

    def test_legacy_alias_hash_and_rollback_protect_user_data(self):
        self.previous(["profile-worker.toml"], version=1)
        self.agents.mkdir()
        alias = self.agents / "profile-worker.toml"
        alias.write_bytes(b"changed")
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "changed or missing"):
            lifecycle.apply(self.home, "work")
        self.assertEqual(self.snapshot(), before)
        alias.write_bytes(b"previous")
        before = self.snapshot()
        real = instructions.write

        def fail(path, data):
            if path == self.record and data is None:
                raise OSError("injected retirement failure")
            real(path, data)

        with patch.object(instructions, "write", side_effect=fail):
            with self.assertRaisesRegex(OSError, "retirement failure"):
                lifecycle.apply(self.home, "work")
        self.assertEqual(self.snapshot(), before)
        lifecycle.apply(self.home, "work")
        self.assertFalse(alias.exists())

    def test_shared_role_lock_blocks_retirement_during_config_sync(self):
        self.previous([])
        lock = self.home / ".agent-roles.lock"
        lock.mkdir()
        for dry_run in (True, False):
            with self.assertRaisesRegex(ValueError, "Another role operation"):
                lifecycle.apply(self.home, "work", dry_run=dry_run)
        self.assertTrue(lock.is_dir())
        self.assertTrue(self.record.exists())

    @unittest.skipUnless(os.name == "nt", "Windows junction check")
    def test_namespace_junction_cannot_redirect_ownership_checks(self):
        import _winapi
        self.previous(["codex-profiles/sol-worker.toml"])
        outside = Path(self.tmp.name) / "outside"
        outside.mkdir()
        self.agents.mkdir()
        _winapi.CreateJunction(str(outside), str(self.agents / "codex-profiles"))
        with self.assertRaisesRegex(ValueError, "Linked directory"):
            lifecycle.apply(self.home, "work")
        self.assertEqual(list(outside.iterdir()), [])
        self.assertTrue(self.record.exists())

    def test_owner_state_rejects_escaping_or_foreign_paths(self):
        for name in ("../outside.toml", "codex-config/terra-computer.toml", "codex-profiles/../sol-worker.toml"):
            self.previous([name])
            before = self.snapshot()
            with self.assertRaisesRegex(ValueError, "Unsafe filename or hash"):
                lifecycle.apply(self.home, "private")
            self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main()
