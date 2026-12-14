"""Independent QA Phase 5 cycle 2 regressions.

Bugs found by adversarial execution after the cycle-2 claims
(rehearsal/DID/fuzz, state-focus/walkthrough, C parity/installer/
release/journal/lease) and fixed in the same pass. Host only:
no car, no push, --apply refused, NBT-AAD untouched, AirPlay GPL
separate. Note: later phases (6-8) landed in this tree before this
QA section was appended; these tests pin the cycle-2 surfaces as
they stand now and must not regress them.
"""
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
ROOT = FW.parent
sys.path.insert(0, str(FW))
sys.path.insert(0, str(FW / "installer-core"))
sys.path.insert(0, str(FW / "release"))
sys.path.insert(0, str(ROOT / "design" / "src"))

from mdeck import installer, rehearsal  # noqa: E402
from mdeck.installer import Refusal  # noqa: E402
from installer_core import InstallerCore, Result, screen_state  # noqa: E402
from release_core import build_bundle, verify_bundle  # noqa: E402
import check_ui  # noqa: E402
import layout  # noqa: E402


class RehearsalEvidenceTests(unittest.TestCase):
    def test_22_steps_8_deviations_exact(self):
        rows = rehearsal.run_tabletop()
        self.assertEqual(len(rows), 22)
        self.assertTrue(all(r.ok for r in rows))
        dev = rehearsal.run_deviation_cases()
        self.assertEqual(len(dev), 8)
        self.assertTrue(all(d.ok for d in dev), dev)

    def test_truthy_string_evidence_refused(self):
        # Was: every manual abort gate passed on truthy strings.
        bad = {
            "setup": {"voltage_v": "banana", "charger_on": "no"},
            "connector-block": {"block_260_274_free": "false"},
            "bundle": {"checklist_complete": "no",
                       "vin_masked_only": "no"},
            "rollback": {"diff_reviewed": "no",
                         "synthetic_outcome": "failed",
                         "foreign_byte_identical": "no"},
            "did-state-a": {"capture_validates": "no"},
            "baseline": {"symptom_sheet": "x", "odometer_photo": "x",
                         "tamper_dot": "maybe", "nbt_aad_state": "x"},
        }
        for key, evidence in bad.items():
            ok, missing = rehearsal.validate_evidence(key, evidence)
            self.assertFalse(ok, (key, evidence))
            self.assertTrue(missing)
        for volts in (float("nan"), float("inf"), 7.9, 17.1, True):
            ok, _ = rehearsal.validate_evidence(
                "setup", {"voltage_v": volts, "charger_on": True})
            self.assertFalse(ok, volts)
        # Synthetic bundle and cannot-show note still pass.
        for key, evidence in rehearsal.SYNTHETIC_EVIDENCE.items():
            self.assertTrue(
                rehearsal.validate_evidence(key, evidence)[0], key)
        self.assertTrue(rehearsal.validate_evidence(
            "mileages", {"tool_cannot_show": True})[0])
        # Unknown field is missing evidence, not extra credit.
        self.assertFalse(rehearsal.validate_evidence(
            "setup", {"voltage_v": 13.2, "charger_on": True,
                      "chargerr_on": True})[0])


class DidCaptureValidatorTests(unittest.TestCase):
    def setUp(self):
        self.doc = rehearsal.synthetic_capture()
        verdict = rehearsal.validate_capture(self.doc)
        self.assertTrue(verdict.ok and verdict.label == "COMPLETE-SYNTHETIC")
        self.assertEqual(verdict.counts["records"], 84)

    def mutated(self, fn):
        doc = copy.deepcopy(self.doc)
        fn(doc)
        return rehearsal.validate_capture(doc)

    def test_rounds_must_match_record_states(self):
        for rounds in (self.doc["rounds"][:1],
                       [self.doc["rounds"][0]] * 2):
            v = self.mutated(lambda d, r=rounds: d.update(rounds=r))
            self.assertFalse(v.ok, v)

    def test_forged_candidate_decode_refused(self):
        def forge(d):
            for r in d["records"]:
                if r["did"] == "4205":
                    r["candidate_decodes"] = {"verified_boost_kpa": 99999}
        self.assertFalse(self.mutated(forge).ok)

    def test_copied_bank_refused(self):
        def copy_bank(d):
            right = {(r["state"], r["did"]): r for r in d["records"]
                     if r["bank"] == "0x12"}
            for r in d["records"]:
                if r["bank"] == "0x13":
                    src = right[(r["state"], r["did"])]
                    r["raw_hex"], r["reply_len"] = \
                        src["raw_hex"], src["reply_len"]
                    r["candidate_decodes"] = \
                        dict(src["candidate_decodes"])
        v = self.mutated(copy_bank)
        self.assertFalse(v.ok, v)
        self.assertTrue(any("copied bank" in e for e in v.errors))

    def test_da2e_identical_and_4300_trap_are_partial(self):
        v = self.mutated(lambda d: [e.update(raw_hex="10")
                                    for e in d["da2e"]])
        self.assertTrue(v.ok and v.label == "PARTIAL-SYNTHETIC", v)

        def trap(d):
            for r in d["records"]:
                if r["did"] == "4300":
                    r["raw_hex"], r["reply_len"] = "AB", 4
                    r["candidate_decodes"] = {}
        v = self.mutated(trap)
        self.assertTrue(v.ok and v.label == "PARTIAL-SYNTHETIC", v)

    def test_ok_nrc_and_refused_decodes_refused(self):
        self.assertFalse(self.mutated(
            lambda d: d["records"][0].update(nrc="31")).ok)

        def refused(d):
            d["records"][0].update(status="refused", raw_hex="",
                                   reply_len=3, nrc="31",
                                   candidate_decodes={"x": 1})
        self.assertFalse(self.mutated(refused).ok)

    def test_parse_empty_payload_refused(self):
        with self.assertRaises(ValueError):
            rehearsal.parse_did_reply(0x12, 0x4205, b"\x62\x42\x05")

    def test_fuzz_new_seed_invariants(self):
        s = rehearsal.fuzz_scenarios(seed=999983, cases=50)
        self.assertEqual(s.violations, [])
        self.assertEqual(s.partial_cases, 50)
        self.assertEqual(sum(s.status_totals.values()), 50 * 36)


class DesignStateFocusTests(unittest.TestCase):
    def test_census_and_walkthrough_recount(self):
        _, counts, issues = check_ui.state_focus_issues()
        self.assertEqual(counts, {"focus": 99, "redirect": 6, "na": 20})
        self.assertEqual(issues, [])
        text = (ROOT / "design" / "EMULATOR-WALKTHROUGH.md").read_text()
        rows = re.findall(r"^\| \d+ \| \(\d+,\d+\) \|", text, re.M)
        self.assertEqual(len(rows), 106)  # Phase 11: 13/16 disabled-only
        self.assertEqual(
            sum(len(f["order"]) for f in layout.FOCUS.values()), 106)

    def test_write_arm_variant_defaults_flagged(self):
        # Was: only Clear/Service/Restore were never-default; a
        # gate-state default on Start install etc. passed.
        for screen, default in (
                ("16-installer-backup", "Start install"),
                ("15-installer-dryrun", "Make backup"),
                ("10-launch", "Arm timer"),
                ("05-settings", "Apply")):
            m = copy.deepcopy(layout.STATE_FOCUS)
            m[screen]["gate"]["default"] = default
            m[screen]["gate"]["disabled"].pop(default, None)
            _, _, issues = check_ui.state_focus_issues(m)
            self.assertTrue(
                any("destructive default" in i for i in issues),
                (screen, issues))

    def test_hero_band_grey_flagged(self):
        self.assertTrue(check_ui.band_issues((140, 140, 140),
                                             (140, 140, 140)))
        self.assertEqual(check_ui.band_issues((63, 81, 102),
                                              (59, 77, 99)), [])


class InstallerContractQaTests(unittest.TestCase):
    def test_tune_confirmation_must_be_true(self):
        core = InstallerCore()
        r = core.gate(selection=["MDeckTune"],
                      tune_vendor_confirmed="no")
        self.assertFalse(r.ok)
        self.assertFalse(r.data["tune_vendor_confirmed"])
        with self.assertRaises(Refusal):
            installer.build_plan([], "NBTevo_W20204I", ["MDeckTune"],
                                 tune_vendor_confirmed="no")

    def test_screen_state_forged_nested_data_no_crash(self):
        for result in (
                Result("inventory", True,
                       data={"android_auto": "x",
                             "legacy_apps": [1, "MTools"]}),
                Result("progress", True,
                       data={"progress": {"steps": [{}],
                                          "step_index": "x"}}),
                Result("rollback", True,
                       data={"apps_out": "x", "legacy_back": [1]}),
                Result("plan", True, data={"table": [{}]})):
            st = screen_state(result)
            json.dumps(st)

    def test_default_focus_never_disabled(self):
        st = screen_state(Result(
            "progress", True, data={"progress": {"steps": []}}))
        # cancel-safely is a disabled gap; nothing on 17 is focusable.
        self.assertIsNone(st["default_focus"])
        self.assertEqual(st["contract_default_focus"], "cancel-safely")
        self.assertFalse(any(b["default_focus"] for b in st["buttons"]))


class ReleaseExtraQaTests(unittest.TestCase):
    def test_code_and_excluded_name_extras_refused(self):
        with tempfile.TemporaryDirectory() as td:
            for name in ("tools/evil.py", "nbt_aad.txt",
                         "airplay/evil.txt", "docs/run.sh"):
                with self.assertRaises(Refusal, msg=name):
                    build_bundle("1.0.0", Path(td) / "a.zip",
                                 extra_files={name: b"x\n"})
            built = build_bundle(
                "1.0.0", Path(td) / "ok.zip",
                extra_files={"docs/notes.txt": b"hi\n"})
            self.assertEqual(verify_bundle(built["path"]), [])

    def test_build_never_deletes_foreign_tmp(self):
        with tempfile.TemporaryDirectory() as td:
            precious = Path(td) / "b.zip.tmp"
            precious.write_text("precious")
            build_bundle("1.0.0", Path(td) / "b.zip")
            self.assertEqual(precious.read_text(), "precious")


class JournalQaTests(unittest.TestCase):
    def _tree(self, td):
        root = Path(td)
        plugins, staging, backup = (root / "Plugins",
                                    root / "staging", root / "backup")
        for d in (plugins, staging, backup):
            d.mkdir()
        return plugins, staging, backup

    def test_recover_missing_folders_not_false_success(self):
        with tempfile.TemporaryDirectory() as td:
            plugins, staging, backup = self._tree(td)
            journal = {"phase": "publishing",
                       "backup_dir": "MDeck-Backup-X",
                       "retire": ["MTools"], "add": ["MDeckTools"],
                       "retired_done": ["MTools"],
                       "published_done": ["MDeckTools"]}
            (backup / installer.JOURNAL_NAME).write_text(
                json.dumps(journal))
            with self.assertRaises(Refusal):
                installer.recover_transaction(staging, plugins, backup)
            self.assertTrue((backup / installer.JOURNAL_NAME).exists())

    def test_recover_backup_dir_symlink_refused(self):
        with tempfile.TemporaryDirectory() as td:
            plugins, staging, backup = self._tree(td)
            outside = Path(td) / "outside"
            (outside / "MTools").mkdir(parents=True)
            (outside / "MTools" / "x").write_text("x")
            (backup / "MDeck-Backup-X").symlink_to(
                outside, target_is_directory=True)
            journal = {"phase": "publishing",
                       "backup_dir": "MDeck-Backup-X",
                       "retire": ["MTools"], "add": [],
                       "retired_done": ["MTools"],
                       "published_done": []}
            (backup / installer.JOURNAL_NAME).write_text(
                json.dumps(journal))
            with self.assertRaises(Refusal):
                installer.recover_transaction(staging, plugins, backup)
            self.assertTrue((outside / "MTools").exists())
            self.assertFalse((plugins / "MTools").exists())

    def test_journal_duplicate_keys_and_tmp_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            plugins, staging, backup = self._tree(td)
            (backup / installer.JOURNAL_NAME).write_text(
                '{"phase":"published","phase":"publishing",'
                '"backup_dir":"MDeck-Backup-X","retire":[],"add":[],'
                '"retired_done":[],"published_done":[]}')
            with self.assertRaises(Refusal):
                installer._read_journal(backup)
            precious = backup / (installer.JOURNAL_NAME + ".tmp")
            precious.write_text("precious")
            journal = {"phase": "publishing",
                       "backup_dir": "MDeck-Backup-X", "retire": [],
                       "add": [], "retired_done": [],
                       "published_done": []}
            installer._write_journal(backup, journal)
            self.assertEqual(precious.read_text(), "precious")
            self.assertEqual(installer._read_journal(backup), journal)


class NativeQaTests(unittest.TestCase):
    def test_voltage_nan_config_and_balance_overflow(self):
        cc = shutil.which("gcc") or shutil.which("cc")
        if not cc:
            self.skipTest("no C compiler")
        src = r"""
#include "mdeck_logic.h"
#include <stdio.h>
#include <math.h>
#include <limits.h>
int main(void) {
    mdeck_voltage_guard v;
    mdeck_voltage_config cfg = {NAN, NAN, NAN};
    int reason = -1, ok;
    mdeck_voltage_guard_init(&v, &cfg);
    ok = mdeck_voltage_check(&v, 11.0, 0, 100000, &reason);
    printf("volt_ok=%d reason=%d\n", ok, reason);
    mdeck_balance_monitor mon;
    mdeck_balance_config bc;
    mdeck_balance_config_default(&bc);
    bc.alert_enabled = 1; bc.debounce_on = INT_MAX;
    mdeck_balance_monitor_init(&mon, &bc);
    mon.on_count = INT_MAX;
    mdeck_bank_sample r = {1, 0x12, 0, 200, 100, 90};
    mdeck_bank_sample l = {1, 0x13, 0, 100, 100, 90};
    mdeck_balance_reading out;
    mdeck_balance_evaluate(&mon, &r, &l, 0, &out);
    printf("warning=%d status=%d\n", mon.warning, out.status);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as td:
            c = Path(td) / "probe.c"
            c.write_text(src)
            exe = Path(td) / "probe"
            cmd = [cc, "-std=c99", "-Wall", "-Wextra", "-Werror",
                   "-I", str(FW / "native" / "include"),
                   "-fsanitize=address,undefined",
                   "-o", str(exe), str(c),
                   str(FW / "native" / "src" / "mdeck_logic.c"), "-lm"]
            build = subprocess.run(cmd, capture_output=True, text=True)
            if build.returncode != 0:  # sanitizers unavailable: plain
                cmd = [x for x in cmd
                       if not x.startswith("-fsanitize")]
                build = subprocess.run(cmd, capture_output=True,
                                       text=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            run = subprocess.run([str(exe)], capture_output=True,
                                 text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("volt_ok=0", run.stdout)
            self.assertIn("warning=1", run.stdout)
            self.assertNotIn("runtime error", run.stderr)


if __name__ == "__main__":
    unittest.main()
