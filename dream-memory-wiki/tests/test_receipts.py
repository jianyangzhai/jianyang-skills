"""Run from the package root: python3 -B -m unittest discover -s tests."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

PACKAGE = Path(__file__).resolve().parents[1]
TOPIC = "wiki/topics/label-trial.md"


class CheckerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "wiki-root"
        shutil.copytree(PACKAGE / "examples/label-trial", self.root)
        self.receipt = self.root / "receipt.json"

    def invoke(self, *args):
        return subprocess.run([sys.executable, "-B", str(PACKAGE / "scripts/verify_chain.py"),
                               args[0], str(self.root), *map(str, args[1:])],
                              text=True, encoding="utf-8", capture_output=True)

    def verify(self):
        return self.invoke("verify", self.receipt)

    def lint(self):
        result = self.invoke("lint")
        return result.returncode, json.loads(result.stdout)

    def edit(self, name, old, new):
        path = self.root / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def page(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


class ReceiptTests(CheckerTests):
    def test_fixture(self):
        result = self.verify()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"verified_citations": 3})

    def test_changed_raw(self):
        (self.root / "raw/decision.md").write_text("a different decision")
        self.assertIn("digest changed", self.verify().stderr)

    def test_page_must_cite_the_declared_raw(self):
        self.edit(TOPIC, "../../raw/decision.md", "../../raw/discussion.md")
        self.assertIn("does not link", self.verify().stderr)

    def test_link_inside_code_is_not_a_citation(self):
        self.edit(TOPIC, "[Decision](../../raw/decision.md)", "`[Decision](../../raw/decision.md)`")
        self.edit(TOPIC, "[decision B](../../raw/decision.md)", "decision B")
        self.assertIn("does not link", self.verify().stderr)

    def test_missing_quote(self):
        data = json.loads(self.receipt.read_text())
        data["records"][1]["quote"] = "Rain inspection passed."
        self.receipt.write_text(json.dumps(data))
        self.assertIn("excerpt not found", self.verify().stderr)

    def test_snapshot_conflicts_and_new_targets(self):
        new = "wiki/topics/inspection.md"
        snap = self.invoke("snapshot", TOPIC, new)
        self.assertEqual(snap.returncode, 0, snap.stderr)
        ref = self.root / "basis.json"
        ref.write_text(snap.stdout)
        self.assertIsNone(json.loads(snap.stdout)["paths"][new])
        self.assertEqual(self.invoke("basis", ref).returncode, 0)
        (self.root / new).write_text("created concurrently")
        self.assertNotEqual(self.invoke("basis", ref).returncode, 0)

    def test_snapshot_expands_directories(self):
        snap = json.loads(self.invoke("snapshot", "raw").stdout)
        self.assertEqual(sorted(snap["paths"]),
                         ["raw/decision.md", "raw/discussion.md", "raw/installation.md"])
        self.assertEqual(snap, json.loads((self.root / "manifest.json").read_text()))

    def test_refuses_escape_and_symlink(self):
        self.assertNotEqual(self.invoke("snapshot", "../outside").returncode, 0)
        outside = self.root.parent / "outside"
        outside.write_text("outside")
        try:
            (self.root / "redirect").symlink_to(outside)
        except OSError:
            self.skipTest("symlinks unavailable")
        self.assertNotEqual(self.invoke("snapshot", "redirect").returncode, 0)


class LintTests(CheckerTests):
    def test_fixture_is_clean(self):
        code, report = self.lint()
        self.assertEqual(code, 0)
        self.assertFalse(any(report["errors"].values()))
        self.assertFalse(any(report["warnings"].values()))
        self.assertEqual(report["stats"]["pages"], 2)
        self.assertEqual(report["stats"]["wiki_links"], 1)
        self.assertEqual(report["stats"]["raw_cited"], 3)

    def test_broken_link_fails(self):
        self.edit(TOPIC, "../../raw/decision.md", "../../raw/gone.md")
        code, report = self.lint()
        self.assertEqual(code, 1)
        self.assertEqual({row["link"] for row in report["errors"]["broken_links"]}, {"../../raw/gone.md"})

    def test_link_leaving_the_root_is_broken(self):
        self.page("wiki/topics/escape.md", "[out](../../../outside.md)")
        code, report = self.lint()
        self.assertEqual(code, 1)
        self.assertEqual(report["errors"]["broken_links"][0]["page"], "wiki/topics/escape.md")

    def test_orphan_and_island_pages(self):
        self.page("wiki/topics/alone.md", "No links here.")
        self.page("wiki/topics/island-a.md", "[b](island-b.md)")
        self.page("wiki/topics/island-b.md", "[a](island-a.md)")
        code, report = self.lint()
        self.assertEqual(code, 0)
        self.assertEqual(report["warnings"]["orphan_pages"], ["wiki/topics/alone.md"])
        self.assertEqual(report["warnings"]["unreachable_pages"],
                         ["wiki/topics/alone.md", "wiki/topics/island-a.md", "wiki/topics/island-b.md"])
        self.assertEqual(len(report["warnings"]["ungrounded_pages"]), 3)

    def test_log_links_do_not_count_as_entrances(self):
        self.page("wiki/topics/alone.md", "No links here.")
        self.page("wiki/log.md", "[alone](topics/alone.md) and [stale](topics/deleted.md)")
        code, report = self.lint()
        self.assertEqual(code, 0)
        self.assertEqual(report["warnings"]["orphan_pages"], ["wiki/topics/alone.md"])

    def test_changed_and_unsealed_raw(self):
        (self.root / "raw/decision.md").write_text("a different decision")
        (self.root / "raw/new.md").write_text("a later record")
        code, report = self.lint()
        self.assertEqual(code, 1)
        self.assertEqual(report["errors"]["raw_changed"], ["raw/decision.md"])
        self.assertEqual(report["warnings"]["raw_unsealed"], ["raw/new.md"])

    def test_missing_manifest_and_index_are_warnings(self):
        (self.root / "manifest.json").unlink()
        (self.root / "wiki/index.md").unlink()
        code, report = self.lint()
        self.assertEqual(code, 0)
        self.assertEqual(len(report["warnings"]["raw_unsealed"]), 3)
        self.assertTrue(report["warnings"]["missing_index"])
        self.assertEqual(report["warnings"]["orphan_pages"], [TOPIC])

    def test_compare_two_reports(self):
        before = self.root / "before.json"
        after = self.root / "after.json"
        before.write_text(self.invoke("lint").stdout, encoding="utf-8")
        self.page("wiki/topics/alone.md", "No links here.")
        self.edit(TOPIC, "../../raw/decision.md", "../../raw/gone.md")
        after.write_text(self.invoke("lint").stdout, encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(PACKAGE / "scripts/verify_chain.py"),
                                 "compare", str(before), str(after)],
                                text=True, encoding="utf-8", capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["numbers"]["pages"], {"before": 2, "after": 3})
        self.assertEqual(report["numbers"]["orphan_pages"], {"before": 0, "after": 1})
        self.assertIn("broken_links", report["changed"])
        self.assertEqual(report["entries"]["orphan_pages"], {"resolved": [], "new": ["wiki/topics/alone.md"]})
        self.assertIn("0 → 2", report["row"])

    def test_non_ascii_paths(self):
        self.page("wiki/topics/标签.md", "[原话](../../raw/decision.md)")
        self.edit("wiki/index.md", "inspection status.", "inspection status.\n- [标签](topics/标签.md)")
        code, report = self.lint()
        self.assertEqual(code, 0)
        self.assertFalse(report["warnings"]["unreachable_pages"])


class ObsidianStyleTests(CheckerTests):
    """Wikilinks, and provenance carried in front matter by one source page per raw file."""

    SHA = "be03d668468fbbb16a440dda806557c4164000d7eb3c74768b3974ce5e9da511"

    def setUp(self):
        super().setUp()
        self.page("wiki/sources/src-decision.md",
                  f"---\ntype: source\nraw_path: raw/decision.md\nraw_sha256: {self.SHA}\n"
                  "supports: [scope-rule]\n---\n\n# Decision record\n")
        self.page("wiki/concepts/scope-rule.md",
                  "---\ntype: concept\nsources: [src-decision]\nrelated: [[label-trial]]\n---\n\n"
                  "Approval covers only the named bed. See [[label-trial|the trial]] and ![[photo.png]].\n")
        self.edit("wiki/index.md", "inspection status.",
                  "inspection status.\n- [[scope-rule]]\n- [[src-decision|decision record]]")
        self.edit(TOPIC, "## History", "The scope rule is in [[concepts/scope-rule]].\n\n## History")

    def test_graph_and_grounding(self):
        code, report = self.lint()
        self.assertEqual(code, 0, report["errors"])
        self.assertFalse(any(report["warnings"].values()), report["warnings"])
        stats = report["stats"]
        self.assertEqual((stats["pages"], stats["source_pages"], stats["knowledge_pages"]), (4, 1, 2))
        self.assertEqual(stats["knowledge_links"], 2)

    def test_weakly_linked_page(self):
        self.edit(TOPIC, "[[concepts/scope-rule]]", "the scope rule page")
        code, report = self.lint()
        self.assertEqual(report["warnings"]["weakly_linked_pages"], ["wiki/concepts/scope-rule.md"])
        self.assertEqual(report["warnings"]["orphan_pages"], [])

    def test_broken_wikilink_and_slug(self):
        self.edit("wiki/concepts/scope-rule.md", "sources: [src-decision]", "sources: [src-missing]")
        self.edit("wiki/concepts/scope-rule.md", "[[label-trial|the trial]]", "[[no-such-page|the trial]]")
        code, report = self.lint()
        self.assertEqual(code, 1)
        self.assertEqual({row["link"] for row in report["errors"]["broken_links"]},
                         {"sources: src-missing", "[[no-such-page]]"})

    def test_front_matter_digest(self):
        (self.root / "raw/decision.md").write_text("a different decision")
        (self.root / "manifest.json").unlink()
        code, report = self.lint()
        self.assertEqual(code, 1)
        self.assertEqual(report["errors"]["raw_changed"], ["raw/decision.md"])
        self.assertEqual(len(report["warnings"]["raw_unsealed"]), 2)

    def test_citation_through_a_source_page(self):
        record = {"page": "wiki/concepts/scope-rule.md", "raw": "raw/decision.md", "sha256": self.SHA,
                  "quote": "Use waterproof labels on the north bed only."}
        self.receipt.write_text(json.dumps({"version": 2, "records": [record]}))
        self.assertEqual(self.verify().returncode, 0, self.verify().stderr)
        record["raw"] = "raw/installation.md"
        record["sha256"] = "d12292324c6d0609d45e58312260e56d29fd978531c435bc83aa12c9e83086a4"
        del record["quote"]
        self.receipt.write_text(json.dumps({"version": 2, "records": [record]}))
        self.assertIn("does not link", self.verify().stderr)


if __name__ == "__main__":
    unittest.main()
