"""Phase 13/14 ceremony dry-run tests. PC only: synthetic bundle,
throwaway key in a temp dir outside the tree, deleted after.
No real key, no canonical bundle signed, nothing pinned."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import ceremony_dryrun as cd  # noqa: E402


class TestChecklist(unittest.TestCase):
    def test_shape_ids_owners_blocking(self):
        items = cd.CEREMONY_CHECKLIST
        self.assertEqual([i["id"] for i in items],
                         [f"C{n:02d}" for n in range(1, 15)])
        self.assertEqual({i["owner"] for i in items},
                         {"moe", "coordinator", "host"})
        summary = cd.checklist_summary()
        self.assertEqual(summary["total"], 14)
        self.assertEqual(summary["blocking"], 13)
        for i in items:
            self.assertTrue(i["action"] and i["evidence"])

    def test_counter_pair_and_abort_items_present(self):
        by_id = {i["id"]: i for i in cd.CEREMONY_CHECKLIST}
        # Slim+full cannot share one counter under one state.
        self.assertIn("slim", by_id["C02"]["action"])
        self.assertIn("counter", by_id["C02"]["action"])
        self.assertIn("Abort", by_id["C14"]["action"])
        self.assertIn("never silent rotation",
                      by_id["C07"]["action"])

    def test_checklist_cli_creates_nothing(self):
        before = sorted(p.name for p in HERE.iterdir())
        self.assertEqual(cd.main(["--checklist"]), 0)
        self.assertEqual(sorted(p.name for p in HERE.iterdir()),
                         before)


class TestDryRun(unittest.TestCase):
    def test_full_dry_run_ok_and_cleaned(self):
        report = cd.run_dry_run(check_canonical=True)
        self.assertTrue(report["ok"], report["checks"])
        self.assertEqual([c["id"] for c in report["checks"]],
                         [f"D{n:02d}" for n in range(1, 14)])
        self.assertTrue(all(c["status"] == "pass"
                            for c in report["checks"]))
        self.assertTrue(report["throwaway"]["deleted"])
        self.assertIn("DO NOT PIN", report["throwaway"]["trust"])
        for label in ("slim", "full"):
            entry = report["canonical"][label]
            self.assertTrue(entry["present"])
            self.assertTrue(entry["sidecar_ok"])
            self.assertTrue(entry["pinned_ok"])
            self.assertFalse(entry["signature_beside"])
        # Report is JSON-safe and carries no seed-shaped secret
        # beyond the labelled throwaway fingerprint/key_id.
        text = json.dumps(report)
        self.assertIn("UNSIGNED", text)
        self.assertNotIn("rehearsal.key", text)

    def test_no_canonical_mode(self):
        report = cd.run_dry_run(check_canonical=False)
        self.assertTrue(report["ok"], report["checks"])
        self.assertEqual(report["canonical"], {})

    def test_workdir_inside_tree_refused(self):
        with self.assertRaises(ValueError):
            cd.run_dry_run(
                workdir=str(ROOT / "ceremony-tmp"),
                check_canonical=False)
        self.assertFalse((ROOT / "ceremony-tmp").exists())

    def test_existing_workdir_refused_and_kept(self):
        with tempfile.TemporaryDirectory() as td:
            keep = Path(td) / "keep.txt"
            keep.write_text("mine")
            with self.assertRaises(ValueError):
                cd.run_dry_run(workdir=td, check_canonical=False)
            self.assertEqual(keep.read_text(), "mine")

    def test_named_workdir_deleted_after(self):
        parent = Path(tempfile.mkdtemp())
        try:
            work = parent / "dryrun"
            report = cd.run_dry_run(workdir=str(work),
                                    check_canonical=False)
            self.assertTrue(report["ok"])
            self.assertFalse(os.path.lexists(work))
        finally:
            parent.rmdir()

    def test_cli_json_exit_zero(self):
        self.assertEqual(cd.main(["--json", "--no-canonical"]), 0)


if __name__ == "__main__":
    unittest.main()
