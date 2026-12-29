"""Environment routing stays independent of global worker ownership."""
from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import manage_instructions as instructions
import profile_sources


class ProfileRoutingTests(unittest.TestCase):
    def test_profiles_only_own_environment_routing(self):
        for profile in ("work", "private"):
            with self.subTest(profile=profile):
                docs = instructions.desired_docs(profile)
                policy = docs["AGENTS.md"]
                self.assertEqual(policy.count(instructions.BEGIN), 1)
                self.assertEqual(policy.count(instructions.END), 1)
                self.assertIn("## Agent settings", policy)
                self.assertIn("## Native delegation", policy)
                self.assertEqual("ten concurrent Cursor and OpenCode jobs combined" in policy, profile == "work")
                self.assertNotIn("max_concurrent_threads_per_session", policy)
                self.assertIsNone(docs["WORK.md"])
                self.assertIsNone(docs["PRIVATE.md"])
                for shared in ("luna_worker", "sol_worker", "terra_computer", "astra_designer",
                               "temp/task-plans/", "at most three delegated jobs", "## Team mode", "## Solo mode"):
                    self.assertNotIn(shared, policy)
                for corporate in ("work-code", "work-scout", "work-quotas.json", "temp/agents/", "Cursor"):
                    self.assertEqual(corporate in policy, profile == "work", corporate)

    def test_primary_work_instruction_is_scoped_by_profile(self):
        private_rule = "- Do the main work yourself."
        fallback = "- On the native Codex route only (fallback for work tasks), do the main work yourself."
        for profile in ("work", "private"):
            policy = instructions.desired_docs(profile)["AGENTS.md"]
            self.assertEqual(policy.count(private_rule), int(profile == "private"))
            self.assertEqual(policy.count(fallback), int(profile == "work"))

    def test_worker_returns_evidence_without_running_cloud_ci(self):
        prompt = instructions.opencode_definitions()["work-code"]["prompt"]
        self.assertIn("focused checks", prompt)
        self.assertIn("Never build or compile locally", prompt)
        self.assertIn("Do not start or monitor pipelines", prompt)
        self.assertNotIn("Verify the pushed commit", prompt)

    def test_retries_preserve_work_assignments(self):
        work = instructions.desired_docs("work")["AGENTS.md"]
        self.assertIn("Alternate OpenCode `work-code` and Cursor", work)
        self.assertIn("new unpinned assignments", work)
        self.assertIn("Check partial results before retrying a transient failure on the same route", work)
        self.assertIn("do not establish quota exhaustion", work)
        self.assertIn("Ask before switching a blocked assignment", work)

    def test_manifest_fragment_rejects_managed_markers(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with TemporaryDirectory() as tmp:
            fragment = Path(tmp) / "fragments" / "rules.md"
            fragment.parent.mkdir()
            fragment.write_text(instructions.BEGIN + "\ninvalid", encoding="utf-8")
            data = profile_sources.load(ROOT)
            data["profiles"] = {"work": {"AGENTS.md": ["fragments/rules.md"]}}
            import json
            (Path(tmp) / "manifest.json").write_text(json.dumps(data), encoding="utf-8")
            with patch.object(instructions, "ROOT", Path(tmp)):
                with self.assertRaisesRegex(ValueError, "unmarked fragments"):
                    instructions.desired_docs("work")


if __name__ == "__main__":
    unittest.main()
