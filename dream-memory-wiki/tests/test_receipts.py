"""Run from the package root: python3 -B -m unittest discover -s tests."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[1]


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "wiki-root"
        shutil.copytree(PACKAGE / "examples/label-trial", self.root)
        self.receipt = self.root / "receipt.json"

    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", str(PACKAGE / "scripts/verify_chain.py"),
                               args[0], str(self.root), *map(str, args[1:])],
                              text=True, capture_output=True)

    def verify(self):
        return self.invoke("verify", self.receipt)

    def test_fixture(self):
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"verified_chains": 3})

    def test_changed_raw(self):
        (self.root / "raw/decision.md").write_text("a different decision")
        self.assertIn("digest changed", self.verify().stderr)

    def test_broken_citation(self):
        p = self.root / "wiki/topics/label-trial.md"
        p.write_text(p.read_text().replace("../sources/decision.md", "missing.md"))
        self.assertIn("does not link", self.verify().stderr)

    def test_source_cannot_point_elsewhere(self):
        p = self.root / "wiki/sources/decision.md"
        p.write_text(p.read_text().replace("../../raw/decision.md", "../../raw/discussion.md"))
        self.assertIn("declared raw", self.verify().stderr)

    def test_missing_quote(self):
        data = json.loads(self.receipt.read_text())
        data["records"][1]["quote"] = "Rain inspection passed."
        self.receipt.write_text(json.dumps(data))
        self.assertIn("excerpt not found", self.verify().stderr)

    def test_snapshot_conflicts_and_new_targets(self):
        new = "wiki/topics/inspection.md"
        existing = "wiki/topics/label-trial.md"
        snap = self.invoke("snapshot", existing, new)
        self.assertEqual(snap.returncode, 0, snap.stderr)
        ref = self.root / "basis.json"
        ref.write_text(snap.stdout)
        self.assertIsNone(json.loads(snap.stdout)["paths"][new])
        self.assertEqual(self.invoke("basis", ref).returncode, 0)
        (self.root / new).write_text("created concurrently")
        self.assertNotEqual(self.invoke("basis", ref).returncode, 0)

    def test_refuses_escape_and_symlink(self):
        self.assertNotEqual(self.invoke("snapshot", "../outside").returncode, 0)
        outside = self.root.parent / "outside"
        outside.write_text("outside")
        try:
            (self.root / "redirect").symlink_to(outside)
        except OSError:
            self.skipTest("symlinks unavailable")
        self.assertNotEqual(self.invoke("snapshot", "redirect").returncode, 0)
