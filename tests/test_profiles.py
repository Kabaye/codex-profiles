"""Static profile tests."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import validate as presets


class ProfileStaticTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def test_static_profiles(self):
        self.assertEqual(presets.validate(), [])

    def test_validator_rejects_unsafe_manifest_source(self):
        root = Path(self.tmp.name) / "repo"
        shutil.copytree(
            presets.ROOT,
            root,
            ignore=shutil.ignore_patterns(".git", "temp", "__pycache__", "*.pyc"),
        )
        target = root / "manifest.json"
        data = json.loads(target.read_text(encoding="utf-8"))
        data["config"] = "../outside.toml"
        target.write_text(json.dumps(data), encoding="utf-8")
        self.assertTrue(
            any(
                "Unsafe manifest source path" in error
                for error in presets.validate(root=root)
            )
        )

    def test_validator_reads_model_requirements_from_shared_sources(self):
        root = Path(self.tmp.name) / "repo"
        shutil.copytree(
            presets.ROOT, root,
            ignore=shutil.ignore_patterns(".git", "temp", "__pycache__", "*.pyc"),
        )
        config = root / "shared" / "config.toml"
        config.write_text(
            config.read_text(encoding="utf-8").replace('model = "gpt-6.2-sol"', 'model = "fixture-root"'),
            encoding="utf-8",
        )
        catalog = {"models": [{"slug": "fixture-root", "supported_reasoning_levels": [{"effort": "xhigh"}]}]}
        self.assertEqual(presets.validate(root=root, catalog=catalog), [])
        catalog["models"] = [model for model in catalog["models"] if model["slug"] != "fixture-root"]
        self.assertIn("Model metadata does not confirm fixture-root / xhigh", presets.validate(root=root, catalog=catalog))


if __name__ == "__main__":
    unittest.main()
