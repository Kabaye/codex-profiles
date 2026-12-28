"""Unified profile lifecycle tests. Never touches the real Codex home."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import manage_profile as lifecycle
import profile_sources

WAIT_SETTINGS = {"min_wait_timeout_ms": 30000, "default_wait_timeout_ms": 60000}


class UnifiedProfileLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name) / "codex-home"

    def install(self, profile: str, **kwargs):
        return lifecycle.apply(self.home, profile, **kwargs)

    def cli(self, *args):
        argv = ["manage_profile.py", "--home", str(self.home), *args]
        with patch.object(sys, "argv", argv), redirect_stdout(StringIO()) as output:
            self.assertEqual(lifecycle.main(), 0)
        return output.getvalue()

    def state(self) -> dict:
        return json.loads((self.home / "profiles" / "instructions-state.json").read_text(encoding="utf-8"))

    def config(self) -> dict:
        return tomllib.loads((self.home / "config.toml").read_text(encoding="utf-8"))

    def test_both_profiles_enable_delegation_without_a_mode(self):
        for profile in ("private", "work"):
            with self.subTest(profile=profile):
                self.home = Path(self.tmp.name) / profile
                self.cli("install", profile)
                self.assertEqual(self.state()["profile"], profile)
                self.assertNotIn("mode", self.state())
                self.assertFalse((self.home / "profiles/roles-state.json").exists())
                self.assertFalse((self.home / "agents").exists())
                status = json.loads(self.cli("status"))
                self.assertEqual(status["profile"], profile)
                self.assertNotIn("mode", status)
                config = self.config()
                self.assertEqual(config["agents"], {"enabled": True, "max_concurrent_threads_per_session": 3})
                self.assertEqual(config["features"]["multi_agent_v2"], {"multi_agent_mode_hint_text": ""})
                self.assertNotIn("code_mode", config["features"])
                self.assertNotIn("model_catalog_json", config)
                self.assertFalse((self.home / lifecycle.MANAGED_CATALOG).exists())
                self.assertEqual(self.install(profile, dry_run=True)["files"], [])

    def test_retired_mode_command_and_option_are_rejected_without_writes(self):
        for args in (("mode", "solo"), ("mode", "team"), ("install", "work", "--mode", "solo"),
                     ("install", "private", "--mode", "team")):
            with self.subTest(args=args), redirect_stderr(StringIO()), self.assertRaises(SystemExit) as exc:
                self.cli(*args)
            self.assertEqual(exc.exception.code, 2)
        self.assertFalse(self.home.exists())

    def test_work_keeps_corporate_routing(self):
        self.install("work")
        text = (self.home / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("OpenCode `work-code`", text)
        self.assertIn("--agent work-code --model litellm/sonnet", text)
        self.assertIn("--agent work-code --model litellm/corp-chat-max", text)
        self.assertIn('Default to Auto Cost with `cursor-agent --model "auto-smart[optimize_for=cost]"`', text)
        self.assertIn("Reserve `--model claude-sonnet-5-5-medium` for hard tasks", text)
        self.assertIn("Max Mode off", text)
        self.assertIn("exploreSubagentModel=inherit", text)
        self.assertIn("Cost setting for Auto before launch", text)
        self.assertIn("Pass only the task file path as prompt, including resumes", text)
        self.assertIn("Optional read-only `work-scout`", text)
        self.assertIn("--model litellm/corp-code-fast", text)
        self.assertIn("Root handles routine lookups", text)
        self.assertIn("focused checks", text)
        self.assertIn("--model litellm/corp-chat-max", text)
        self.assertNotIn("implementation requires an explicit user request", text)
        self.assertIn("work-quotas.json", text)
        self.assertIn("native Codex only when quota blocks both", text)
        self.assertIn("do not establish quota exhaustion", text)

    def test_refresh_preserves_selected_root_and_restores_delegation_settings(self):
        self.install("private")
        (self.home / "config.toml").write_text(
            'model = "fixture-selected"\nmodel_reasoning_effort = "high"\nunrelated_top = "keep"\n'
            '[agents]\nenabled = false\nmax_concurrent_threads_per_session = 4\n', encoding="utf-8",
        )
        self.cli("install", "work", "--preserve-root")
        config = self.config()
        self.assertEqual(config["model"], "fixture-selected")
        self.assertEqual(config["model_reasoning_effort"], "high")
        self.assertEqual(config["unrelated_top"], "keep")
        self.assertEqual(config["agents"], {"enabled": True, "max_concurrent_threads_per_session": 3})
        self.assertIn("work-code", (self.home / "AGENTS.md").read_text())
        self.assertEqual(self.state()["profile"], "work")
        self.assertEqual(self.install("work", preserve_root=True, dry_run=True)["files"], [])

    def test_unrelated_custom_catalog_is_refused(self):
        self.home.mkdir()
        custom = self.home / "custom-models.json"
        custom.write_text("{}", encoding="utf-8")
        (self.home / "config.toml").write_text(
            f'model_catalog_json = "{custom.as_posix()}"\n',
            encoding="utf-8",
         )
        with self.assertRaisesRegex(ValueError, "Unrelated model_catalog_json"):
            self.install("private")
        self.assertEqual(
            tomllib.loads((self.home / "config.toml").read_text(encoding="utf-8"))[
                "model_catalog_json"
            ],
            custom.as_posix(),
        )

    def test_remove_cleans_managed_catalog_and_preserves_unrelated_text(self):
        self.home.mkdir()
        (self.home / "config.toml").write_text(
            'unrelated_top = "keep"\n',
            encoding="utf-8",
        )
        (self.home / "AGENTS.md").write_text(
            "# unrelated instructions\n",
            encoding="utf-8",
        )
        self.install("private")
        lifecycle.apply(
            self.home,
            None,
        )
        config = tomllib.loads((self.home / "config.toml").read_text(encoding="utf-8"))
        self.assertEqual(config["unrelated_top"], "keep")
        self.assertNotIn("model", config)
        self.assertNotIn("model_catalog_json", config)
        self.assertFalse((self.home / lifecycle.MANAGED_CATALOG).exists())
        self.assertEqual(
            (self.home / "AGENTS.md").read_text(encoding="utf-8").strip(),
            "# unrelated instructions",
        )
        self.assertFalse((self.home / "profiles" / "roles-state.json").exists())

    def test_dry_run_does_not_write(self):
        result = self.install("private", dry_run=True)
        self.assertNotIn("mode", result)
        self.assertFalse(self.home.exists())

    def test_disabled_wait_settings_are_removed_without_changing_unowned_feature_keys(self):
        for profile in ("private", "work"):
            with self.subTest(profile=profile):
                self.home = Path(self.tmp.name) / profile
                self.home.mkdir()
                (self.home / "config.toml").write_text(
                    'model = "fixture-selected"\nmodel_reasoning_effort = "high"\n'
                    '[features.code_mode]\nenabled = false\n'
                    'experimental_show_cell_overhead = true\ndefault_exec_yield_time_ms = 17\n'
                    '[features.multi_agent_v2]\nmax_wait_timeout_ms = 120000\n'
                    'min_wait_timeout_ms = 1\ndefault_wait_timeout_ms = 2\n',
                    encoding="utf-8",
                )
                for _ in range(2):
                    lifecycle.apply(self.home, profile, preserve_root=True)
                    config = self.config()
                    self.assertEqual(config["model"], "fixture-selected")
                    self.assertEqual(config["model_reasoning_effort"], "high")
                    features = config["features"]
                    self.assertEqual(features["code_mode"], {
                        "enabled": False, "experimental_show_cell_overhead": True,
                    })
                    for key in WAIT_SETTINGS:
                        self.assertNotIn(key, features["multi_agent_v2"])
                    self.assertEqual(features["multi_agent_v2"]["max_wait_timeout_ms"], 120000)
                    self.assertEqual(features["multi_agent_v2"]["multi_agent_mode_hint_text"], "")
                lifecycle.apply(self.home, None)
                self.assertEqual(self.config()["features"], {
                    "code_mode": {"enabled": False, "experimental_show_cell_overhead": True},
                    "multi_agent_v2": {"max_wait_timeout_ms": 120000},
                })

    def test_commented_wait_examples_can_be_enabled_without_changing_code_mode_flag(self):
        source = Path(self.tmp.name) / "optional-sources"
        original_root = lifecycle.ROOT
        names = ("manifest.json", "shared/config.toml")
        for name in names:
            target = source / name
            target.parent.mkdir(parents=True, exist_ok=True)
            text = (original_root / name).read_text(encoding="utf-8")
            for prefix in ("[features.code_mode]", "[features.multi_agent_v2]",
                           "default_exec_yield_time_ms", "min_wait_timeout_ms", "default_wait_timeout_ms"):
                text = text.replace("# " + prefix, prefix)
            target.write_text(text, encoding="utf-8")
        with patch.object(lifecycle, "ROOT", source):
            for enabled in (True, False):
                original = f'[features]\ncode_mode = {str(enabled).lower()}\n'
                for profile in ("private", "work"):
                    with self.subTest(enabled=enabled, profile=profile):
                        text = lifecycle.build_config(original, profile, self.home)
                        parsed = tomllib.loads(text)
                        self.assertEqual(parsed["features"]["code_mode"], {
                            "enabled": enabled, "default_exec_yield_time_ms": 60000,
                        })
                        for key, value in WAIT_SETTINGS.items():
                            self.assertEqual(parsed["features"]["multi_agent_v2"][key], value)
                        removed = tomllib.loads(lifecycle.build_config(text, None, self.home))
                        self.assertEqual(removed["features"]["code_mode"], {"enabled": enabled})

    def test_config_reads_shared_source_for_both_profiles(self):
        source = Path(self.tmp.name) / "sources"
        (source / "shared").mkdir(parents=True)
        (source / "manifest.json").write_text(json.dumps(profile_sources.load(lifecycle.ROOT)), encoding="utf-8")
        config_source = source / "shared" / "config.toml"
        config_source.write_text(
            'model = "fixture-root"\nmodel_reasoning_effort = "high"\n'
            '[features.context_management]\nexperimental_mode = true\n'
            '[agents]\nenabled = true\n'
            'max_concurrent_threads_per_session = 7\n'
            '[features.multi_agent_v2]\nmulti_agent_mode_hint_text = "fixture hint"\n', encoding="utf-8"
        )
        with patch.object(lifecycle, "ROOT", source):
            for profile in ("private", "work"):
                with self.subTest(profile=profile):
                    config = tomllib.loads(lifecycle.build_config("", profile, self.home))
                    self.assertEqual(config["model"], "fixture-root")
                    self.assertEqual(config["model_reasoning_effort"], "high")
                    self.assertEqual(config["agents"]["max_concurrent_threads_per_session"], 7)
                    self.assertIs(config["features"]["context_management"]["experimental_mode"], True)
                    self.assertEqual(config["features"]["multi_agent_v2"]["multi_agent_mode_hint_text"], "fixture hint")
            config_source.write_text(config_source.read_text().replace("= 7", "= 5"), encoding="utf-8")
            refreshed = tomllib.loads(lifecycle.build_config("", "private", self.home))
            self.assertEqual(refreshed["agents"]["max_concurrent_threads_per_session"], 5)
            config_source.write_text('unowned_setting = "fixture"\n' + config_source.read_text(), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unsupported managed keys: unowned_setting"):
                lifecycle.build_config("", "work", self.home)


if __name__ == "__main__":
    unittest.main()
