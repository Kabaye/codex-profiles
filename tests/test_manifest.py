"""Manifest assembly stays equivalent to directly copying declared source files."""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import manage_instructions as instructions
import manage_profile as lifecycle
import profile_sources


class ManifestAssemblyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def manifest(self):
        return {
            "schema_version": 2,
            "config": "base.toml",
            "markers": {"begin": instructions.BEGIN, "end": instructions.END},
            "opencode_agents": "optional/agents.json",
            "profiles": {
                "synthetic": {"NOTES.md": ["second.md", "first.md"]},
                "unused": {"UNUSED.md": ["missing.md"]},
            },
        }

    def test_literal_copy_and_concatenation_match_every_published_profile(self):
        data = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        raw_config = (ROOT / data["config"]).read_text(encoding="utf-8")
        for profile, documents in data["profiles"].items():
            with self.subTest(profile=profile):
                generated = lifecycle.build_config("", profile, self.root / "home")
                self.assertEqual(tomllib.loads(generated), tomllib.loads(raw_config))
                docs = instructions.desired_docs(profile)
                for name, sources in documents.items():
                    parts = [(ROOT / source).read_text(encoding="utf-8").strip() for source in sources]
                    expected = "\n\n".join((data["markers"]["begin"], *parts, data["markers"]["end"]))
                    self.assertEqual(docs[name], expected)
                    self.assertEqual(docs[name].count(data["markers"]["begin"]), 1)
                    self.assertEqual(docs[name].count(data["markers"]["end"]), 1)
                self.assertTrue(all(text is None for name, text in docs.items() if name not in documents))

    def test_selected_profile_document_and_source_order(self):
        self.write("manifest.json", json.dumps(self.manifest()))
        self.write("base.toml", 'model = "fixture-root"\nmodel_reasoning_effort = "high"\n'
                   '[agents]\nenabled = true\nmax_concurrent_threads_per_session = 9\n')
        self.write("first.md", "- First source.\n")
        self.write("second.md", "- Second source.\n")
        with patch.object(lifecycle, "ROOT", self.root), patch.object(instructions, "ROOT", self.root):
            config = tomllib.loads(lifecycle.build_config("", "synthetic", self.root / "home"))
            self.assertEqual(config["agents"]["max_concurrent_threads_per_session"], 9)
            docs = instructions.desired_docs("synthetic")
            self.assertEqual(docs["NOTES.md"], f"{instructions.BEGIN}\n\n- Second source.\n\n- First source.\n\n{instructions.END}")
            self.assertIsNone(docs["UNUSED.md"])
            self.write("second.md", "- Updated source.\n")
            self.assertIn("Updated source.", instructions.desired_docs("synthetic")["NOTES.md"])

    def test_manifest_rejects_unsafe_paths_and_recipe_shapes(self):
        for unsafe in ("../outside.toml", "/absolute.toml", "C:/outside.toml", "dir\\file.toml", "./base.toml"):
            with self.subTest(path=unsafe):
                data = self.manifest()
                data["config"] = unsafe
                self.write("manifest.json", json.dumps(data))
                with self.assertRaisesRegex(ValueError, "Unsafe manifest source path"):
                    profile_sources.load(self.root)
        for docs in ({"../AGENTS.md": ["first.md"]}, {"AGENTS.md": ["../first.md"]},
                     {"AGENTS.md": ["first.md", "first.md"]}, {"team": {"instructions": {}}}):
            with self.subTest(docs=docs):
                data = self.manifest()
                data["profiles"]["synthetic"] = docs
                self.write("manifest.json", json.dumps(data))
                with self.assertRaises(ValueError):
                    profile_sources.load(self.root)

    def test_sources_reject_links_and_directories(self):
        (self.root / "directory.md").mkdir()
        with self.assertRaisesRegex(ValueError, "regular file"):
            profile_sources.source_text(self.root, "directory.md")
        target = Path(self.tmp.name) / "outside.md"
        target.write_text("outside fixture", encoding="utf-8")
        link = self.root / "linked.md"
        try:
            link.symlink_to(target)
        except OSError as exc:
            self.skipTest(f"This Windows account cannot create test symlinks: {exc.winerror}")
        with self.assertRaisesRegex(ValueError, "Linked manifest source"):
            profile_sources.source_text(self.root, "linked.md")

    @unittest.skipUnless(os.name == "nt", "Windows junction check")
    def test_sources_reject_directory_junctions(self):
        import _winapi
        target = Path(self.tmp.name) / "outside"
        target.mkdir()
        (target / "fixture.md").write_text("outside fixture", encoding="utf-8")
        _winapi.CreateJunction(str(target), str(self.root / "linked-dir"))
        with self.assertRaisesRegex(ValueError, "Linked manifest source"):
            profile_sources.source_text(self.root, "linked-dir/fixture.md")


if __name__ == "__main__":
    unittest.main()
