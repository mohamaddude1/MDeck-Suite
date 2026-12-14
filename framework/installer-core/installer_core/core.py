"""Installer host-app core (phase 5): GUI-ready, toolkit-free.

Separation contract: this module owns every installer decision and
returns structured, JSON-serialisable results; a CLI, a future GUI, or
the phase-4 installer mocks (design 14-20) only render them. No GUI
toolkit is imported, no car is connected, and applying to a head unit
is refused in code (``apply_to_car`` / CLI ``--apply`` -> exit 2).
Local publish/rollback is the synthetic-filesystem rehearsal from
mdeck.installer, with the same head-unit-path and symlink refusals.

Screen binding (phase-4 mocks): inventory=14, dry-run=15, backup=16,
progress=17, verify=18, rollback=19, gate=20, plus state mocks
14-installer-nocar / 17-installer-error. Cycle 2: SCREEN_CONTRACTS
enumerates every mock element (shell, rows, buttons, focus, back
target) and ``screen_state(result)`` projects a Result onto those
fields. Elements the core cannot honestly supply (USB chooser, live
cancel, per-app answer check, accent/settings backup, NBT-AAD
version, panel/touch read) are returned in ``gaps`` with the row or
button disabled/unknown -- never filled with mock example values
(62%, a train, a size) as if measured.
"""
import json
import os
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mdeck import installer, payload  # noqa: E402
from mdeck.installer import Refusal  # noqa: E402

SCREENS = {
    "inventory": "14-installer-inventory",
    "plan": "15-installer-dryrun",
    "backup": "16-installer-backup",
    "progress": "17-installer-progress",
    "verify": "18-installer-verify",
    "rollback": "19-installer-rollback",
    "gate": "20-installer-gate",
}
APPLY_REFUSED = ("--apply to a real HU does not exist; dry-run and "
                 "local synthetic rehearsal only, parked-car gate first")

DISPLAY_NAMES = {
    "MDeckGauges": "Gauges", "MDeckShift": "Shift",
    "MDeckWarmup": "Warm-up", "MDeckLaunch": "Launch",
    "MDeckCodes": "Fault codes", "MDeckStrobe": "MStrobe",
    "MDeckTools": "MTools", "MDeckService": "MService",
    "MDeckSaveDiag": "Save diagnostics", "MDeckSport": "Sport",
    "MDeckRoadJet": "RoadJet", "MDeckAirplay": "AirPlay",
    "MDeckTune": "Tune", "MDeckUpdates": "Updates",
}
STEP_RAIL = ["Check car", "Review changes", "Backup", "Install",
             "Verify"]
_SHELL = ["brand", "installer-label", "chip", "step-rail",
          "android-auto-rail", "footer-note", "title", "subtitle"]


def _contract(step_index, title, subtitle, footer, buttons,
              default_focus, back_target, rows):
    return {"step_index": step_index, "title": title,
            "subtitle": subtitle, "footer": footer,
            "buttons": [{"id": b[0], "label": b[1], "role": b[2],
                         "action": b[3]} for b in buttons],
            "default_focus": default_focus, "back_target": back_target,
            "row_ids": rows,
            "elements": _SHELL + rows + [b[0] for b in buttons]}


# Every element in design render6.py (14-20) / render7.py (states),
# mirrored in design/src/layout.py INSTALLER_TARGETS + FOCUS.
SCREEN_CONTRACTS = {
    "14-installer-inventory": _contract(
        0, "Found your car", "Checked only. Nothing changed yet.",
        ["Nothing changes", "until you say so."],
        [("close", "Close", "back", "close"),
         ("check-again", "Check again", "secondary", "inventory"),
         ("review-changes", "Review changes", "primary", "plan")],
        "review-changes", "close",
        ["head-unit", "existing-legacy-apps", "android-auto",
         "other-plugins", "next-dry-run"]),
    "14-installer-nocar": _contract(
        0, "No car found yet", "Checked only. Nothing changed.",
        ["Nothing changes", "until you say so."],
        [("close", "Close", "back", "close"),
         ("save-report", "Save report", "secondary", "save-report"),
         ("check-again", "Check again", "primary", "inventory")],
        "check-again", "close",
        ["head-unit", "what-to-check", "your-current-apps",
         "never-guesses-note"]),
    "15-installer-dryrun": _contract(
        1, "Review changes",
        "Dry run \u2014 nothing changed yet.",
        ["Dry run only.", "Nothing written yet."],
        [("back", "Back", "back", "inventory"),
         ("save-plan", "Save plan", "secondary", "save-plan"),
         ("make-backup", "Make backup", "primary", "backup")],
        "make-backup", "14-installer-inventory",
        ["app-table", "not-in-default", "reserved-not-installed"]),
    "16-installer-backup": _contract(
        2, "Backup first",
        "If anything goes wrong, this puts the car back exactly.",
        ["Backup first.", "Rollback kept on USB."],
        [("back", "Back", "back", "plan"),
         ("change-usb", "Change USB", "secondary", "change-usb"),
         ("start-install", "Start install", "primary", "stage")],
        "start-install", "15-installer-dryrun",
        ["current-apps-settings", "backup-location", "rollback",
         "before-you-start"]),
    "17-installer-progress": _contract(
        3, "Installing\u2026",
        "Keep the head unit on. Do not unplug the USB drive.",
        ["Do not turn off", "the head unit."],
        [("back-locked", "Back locked", "disabled", "none"),
         ("cancel-safely", "Cancel safely", "primary", "cancel")],
        "cancel-safely", None,
        ["progress-summary", "step-backup-verified",
         "step-legacy-copied", "step-writing", "step-checking",
         "step-first-start"]),
    "17-installer-error": _contract(
        3, "Stopped safely",
        "A file did not verify. Nothing half-installed.",
        ["Stopped safely.", "Backup still kept."],
        [("close", "Close", "back", "close"),
         ("restore-backup", "Restore backup", "secondary", "rollback"),
         ("try-again", "Try again", "primary", "inventory")],
        "close", "close",
        ["backup", "mdeck-apps", "android-auto-other-plugins",
         "retry-note"]),
    "18-installer-verify": _contract(
        4, "All checks passed", "MDeck is in. Your backup is still kept.",
        ["Backup kept.", "Restore any time."],
        [("restore-backup", "Restore backup", "back", "rollback-preview"),
         ("save-report", "Save report", "secondary", "save-report"),
         ("done", "Done", "primary", "close")],
        "done", "done",
        ["mdeck-apps", "android-auto", "other-plugins",
         "backup-rollback", "in-the-car"]),
    "19-installer-rollback": _contract(
        4, "Put it back?",
        "Restores the backup. MDeck is removed, old apps return.",
        ["Backup kept.", "Restore any time."],
        [("keep-mdeck", "Keep MDeck", "back", "close"),
         ("restore-backup", "Restore backup", "primary", "rollback")],
        "keep-mdeck", "keep-mdeck",
        ["apps-go-back", "settings-go-back",
         "android-auto-other-plugins", "one-more-check"]),
    "20-installer-gate": _contract(
        -1, "Can't install on this car yet", "Nothing was changed.",
        ["Stopped safely.", "Nothing was changed."],
        [("save-report", "Save report", "secondary", "save-report"),
         ("close", "Close", "primary", "close")],
        "close", "close",
        ["found-train", "this-build-needs", "why-stopped",
         "what-to-do-next", "current-apps-still-work"]),
}
# Mock elements with no honest core source yet, per screen. Returned in
# screen_state()["gaps"]; the bound row/button says unknown/disabled.
SCREEN_GAPS = {
    "14-installer-inventory": [
        {"element": "head-unit", "gap": "panel resolution/touch and "
         "train are not read by inventory; train shown only if the "
         "caller supplies it"},
        {"element": "android-auto", "gap": "NBT-AAD version is not in "
         "inventory data; presence only, never a version claim"}],
    "14-installer-nocar": [
        {"element": "head-unit", "gap": "core has no head-unit probe; "
         "nocar means the inventory source was missing/unreadable, "
         "not a car-bus diagnosis"}],
    "15-installer-dryrun": [],
    "16-installer-backup": [
        {"element": "change-usb", "gap": "no USB/location chooser in "
         "core; publish backup_root is caller-supplied"},
        {"element": "current-apps-settings", "gap": "accent/saved "
         "values are not backed up by the rehearsal; only retired "
         "folders move"},
        {"element": "backup-location", "gap": "backup is not copied/"
         "verified before install in the rehearsal; folders move "
         "during publish, size measured-or-null"},
        {"element": "before-you-start", "gap": "park/head-unit/USB "
         "confirmations are presented, not collected by core"}],
    "17-installer-progress": [
        {"element": "cancel-safely", "gap": "publish/stage are "
         "synchronous; no live cancel exists, button disabled"},
        {"element": "progress-summary", "gap": "percent is derived "
         "from completed mock steps, not file-level progress"},
        {"element": "step-first-start", "gap": "first start in car "
         "cannot happen in the host rehearsal"}],
    "17-installer-error": [
        {"element": "backup", "gap": "backup-kept is asserted only "
         "when the session published; otherwise unknown"}],
    "18-installer-verify": [
        {"element": "mdeck-apps", "gap": "staging hashes/connectors "
         "verified; no per-app answer check exists in core"},
        {"element": "backup-rollback", "gap": "backup location kind "
         "(USB) is caller-supplied, not verified"}],
    "19-installer-rollback": [
        {"element": "settings-go-back", "gap": "accent/saved values "
         "are not in the rehearsal backup; folders only"}],
    "20-installer-gate": [],
}


@dataclass
class Result:
    step: str
    ok: bool
    code: str = "ok"            # ok | refused | problems | apply-refused
    summary: str = ""
    data: dict = field(default_factory=dict)
    warnings: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    next_actions: list = field(default_factory=list)
    events: list = field(default_factory=list)   # progress events
    variant: str = ""           # normal|nocar|error|confirm|done|...

    def to_dict(self):
        return {"step": self.step, "screen": SCREENS.get(self.step),
                "variant": self.variant,
                "ok": self.ok, "code": self.code, "summary": self.summary,
                "data": self.data, "warnings": self.warnings,
                "errors": self.errors, "next_actions": self.next_actions,
                "events": self.events}

    def to_json(self):
        return json.dumps(self.to_dict(), indent=1, sort_keys=True)


def _plugin(p):
    return {"folder": p.folder, "name": p.name, "connector": p.connector,
            "kind": p.kind, "weight": p.weight}


def _plan_data(plan):
    add_names = {n for n, _ in plan.add}
    keep_names = {p.name for p in plan.keep}
    table = []
    for app in installer.APPS:
        status = ("add" if app.name in add_names else
                  "keep" if app.name in keep_names else
                  "conditional" if app.name == "MDeckTune" else
                  # Phase 12: 273 Updates is ABSENT/reserved in
                  # canonical bundles; 274 launcher also reserved.
                  "optional-not-selected")
        table.append({"connector": app.connector, "name": app.name,
                      "display_name": DISPLAY_NAMES[app.name],
                      "replaces": list(app.supersedes),
                      "note": app.note, "status": status,
                      "weight": app.weight})
    return {"train": plan.train, "table": table,
            "selection": [n for n, _ in plan.add]
            + [p.name for p in plan.keep],
            "default_selection": list(installer.DEFAULT_SELECTION),
            "not_in_default": [t for t in table
                               if t["status"] not in ("add", "keep")],
            "reserved": [{"connector": 273, "name": "updates-absent"},
                         {"connector": 274, "name": "launcher"}],
            "dry_run": True, "nothing_changed": True,
            "framework": installer.ACCEPTED_TRAINS[plan.train],
            "add": [{"name": n, "connector": c,
                     "display_name": DISPLAY_NAMES[n],
                     "weight": installer.BY_NAME[n].weight}
                    for n, c in plan.add],
            "retire": [_plugin(p) for p in plan.retire],
            "keep": [_plugin(p) for p in plan.keep],
            "not_touch": [_plugin(p) for p in plan.not_touch],
            "backup_dir": plan.backup_dir,
            "rollback": list(plan.rollback),
            "counts": {"add": len(plan.add), "retire": len(plan.retire),
                       "keep": len(plan.keep),
                       "not_touch": len(plan.not_touch)}}


def _gate_data(train, selection, tune_vendor_confirmed):
    return {"found_train": train,
            "accepted_trains": sorted(installer.ACCEPTED_TRAINS),
            "needs": "W20204I / V20153I",
            "selection": list(selection),
            "tune_vendor_confirmed": tune_vendor_confirmed is True,
            "nothing_changed": True,
            "current_apps_still_work": True,
            "next_steps": [
                "Check the version in the car: Settings > Software "
                "update.",
                "Save a report and send it with a photo of that screen.",
                "Do not rename files to force it \u2014 wait for a "
                "build for your version."]}


_PROGRESS_STEPS = [("backup-verified", "Backup verified"),
                   ("legacy-copied", "Legacy apps copied to backup"),
                   ("writing", "Writing MDeck apps"),
                   ("checking", "Checking every app"),
                   ("first-start", "First start in car")]


def _progress_data(plan, phase):
    """Mock 17 steps/percent derived from rehearsal phase only.
    staged: writing done locally, checking next. published: legacy
    copied + writing done, checking/first-start not done on a car.
    Percent = completed steps / 5, labelled derived in gaps."""
    done = {"staged": 1, "published": 3, "error": 1}.get(phase, 0)
    steps = [{"id": sid, "label": label,
              "state": "done" if i < done else
              "now" if i == done else "next"}
             for i, (sid, label) in enumerate(_PROGRESS_STEPS)]
    conns = [c for _, c in plan.add] if plan else []
    return {"phase": phase, "steps": steps,
            "step_index": done, "step_total": 5,
            "current_step": steps[done]["label"] if done < 5 else None,
            "percent": done * 20, "percent_derived": True,
            "app_count": len(conns),
            "connector_range": [min(conns), max(conns)] if conns
            else None,
            "legacy_in_backup": [p.folder for p in plan.retire]
            if plan else [],
            "back_locked": True, "cancel_available": False}


class InstallerCore:
    """Stateful session: inventory -> plan -> stage -> verify ->
    publish-local -> rollback/recover. Out-of-order calls return a
    structured refusal instead of raising or guessing."""

    def __init__(self, on_event=None):
        self.on_event = on_event
        self.state = "idle"
        self.inventory = None
        self.plan = None
        self.paths = {}
        self.train = None

    # -- helpers ------------------------------------------------------
    def _emit(self, result, event, detail=""):
        entry = {"event": event, "detail": detail, "state": self.state}
        result.events.append(entry)
        if self.on_event is not None:
            self.on_event(entry)

    def _refused(self, step, exc):
        return Result(step, False, "refused", str(exc), errors=[str(exc)],
                      next_actions=["fix the named problem, then re-run "
                                    "from inventory"])

    def _need(self, step, *states):
        if self.state not in states:
            return Result(step, False, "refused",
                          f"step {step} needs state {'/'.join(states)}, "
                          f"session is {self.state}",
                          errors=["out-of-order installer step"],
                          next_actions=["run inventory, then plan"])
        return None

    # -- steps --------------------------------------------------------
    def load_inventory(self, source, train=None):
        """source: fixture JSON file or Plugins/ manifest directory.
        train is caller-supplied (inventory itself reads no car); an
        unknown train routes to the gate screen, fail-closed."""
        # Phase 6: Path(123) / unhashable train raised raw
        # TypeError out of the structured-result core.
        if not isinstance(source, (str, os.PathLike)):
            return self._refused("inventory", Refusal(
                f"inventory source {type(source).__name__} is not a path"))
        if train is not None and not isinstance(train, str):
            return self._refused("gate", Refusal(
                f"train {type(train).__name__} is not a string; "
                "fail-closed"))
        try:
            path = Path(source)
            if path.is_symlink():
                raise Refusal(f"inventory source {path} is a symlink; "
                              "refusing to follow it")
            if not path.exists():
                r = self._refused("inventory", Refusal(
                    f"inventory {path} does not exist"))
                r.variant = "nocar"
                r.data = {"variant": "nocar", "nothing_changed": True,
                          "checks": ["Cable seated", "head unit on",
                                     "same network"],
                          "current_apps": "untouched"}
                r.next_actions = ["inventory", "save-report", "close"]
                return r
            inv = (installer.inventory_from_dir(path) if path.is_dir()
                   else installer.inventory_from_json(path))
        except (Refusal, OSError, ValueError) as e:
            return self._refused("inventory", e)
        self.inventory, self.plan, self.state = inv, None, "inventoried"
        # Phase 6: a fresh inventory starts a new session; stale
        # publish paths from a previous session let rollback() act
        # on the old transaction while the session said inventoried.
        self.paths = {}
        self.train = train
        kinds = {}
        for p in inv:
            kinds[p.kind] = kinds.get(p.kind, 0) + 1
        names = {p.name for p in inv}
        collisions = [{"connector": c, "legacy": [a, b],
                       "resolution": res}
                      for c, a, b, res in installer.COLLISIONS
                      if a in names or b in names]
        aad = [p.folder for p in inv
               if "aad" in p.folder.lower()
               or "android" in p.folder.lower()]
        r = Result("inventory", True,
                   summary=f"{len(inv)} plugins inventoried",
                   data={"plugins": [_plugin(p) for p in inv],
                         "kinds": kinds,
                         "train": train,
                         "train_supported":
                             (train in installer.ACCEPTED_TRAINS)
                             if train is not None else None,
                         "checked_only": True, "nothing_changed": True,
                         "legacy_apps": [p.folder for p in inv
                                         if p.kind.startswith("legacy")],
                         "collisions_present": collisions,
                         "android_auto": {"present": bool(aad),
                                          "folders": aad,
                                          "version": None,
                                          "untouched": True},
                         "owldrive_present": any(
                             "owl" in p.folder.lower() for p in inv),
                         "foreign_untouchable":
                             [p.folder for p in inv if p.kind == "foreign"]},
                   next_actions=["plan"])
        if train is not None and train not in installer.ACCEPTED_TRAINS:
            gate = self.gate(train=train)
            gate.data["inventory"] = r.data
            return gate
        self._emit(r, "inventory-loaded", r.summary)
        return r

    def make_plan(self, train="NBTevo_W20204I", selection=None,
                  with_airplay=False, tune_vendor_confirmed=False,
                  timestamp="TIMESTAMP", touch_coded=None):
        bad = self._need("plan", "inventoried", "planned")
        if bad:
            return bad
        # QA p5: tuple("MDeckTune") char-split bypassed the tune gate.
        # Phase 6: selection=123 raised raw TypeError; sets/dicts
        # have no deterministic order. Structured refusal instead.
        if isinstance(selection, (dict, set, frozenset)):
            r = self._refused("gate", Refusal(
                "selection must be a list/tuple of app names"))
            r.data = _gate_data(train, (), tune_vendor_confirmed)
            r.next_actions = ["save-report", "close"]
            return r
        try:
            sel = (selection,) if isinstance(selection, str) else \
                tuple(selection) if selection is not None \
                else installer.DEFAULT_SELECTION
        except TypeError:
            r = self._refused("gate", Refusal(
                "selection must be a list/tuple of app names"))
            r.data = _gate_data(train, (), tune_vendor_confirmed)
            r.next_actions = ["save-report", "close"]
            return r
        if with_airplay is True and "MDeckAirplay" not in sel:
            sel = sel + ("MDeckAirplay",)
        try:
            plan = installer.build_plan(
                self.inventory, train, sel,
                tune_vendor_confirmed=tune_vendor_confirmed,
                timestamp=timestamp, touch_coded=touch_coded)
        except (Refusal, ValueError) as e:
            r = self._refused("gate", e)
            r.data = _gate_data(train, sel, tune_vendor_confirmed)
            r.next_actions = ["save-report", "close"]
            return r
        self.plan, self.state = plan, "planned"
        self.train = train
        r = Result("plan", True,
                   summary=(f"dry-run: add {len(plan.add)}, retire "
                            f"{len(plan.retire)} to backup, keep "
                            f"{len(plan.keep)}, not-touch "
                            f"{len(plan.not_touch)}"),
                   data=_plan_data(plan), warnings=list(plan.warnings),
                   next_actions=["backup", "stage"])
        self._emit(r, "plan-ready", r.summary)
        return r

    def backup_preview(self, plugins_dir=None):
        """Screen 16 data. Sizes are measured from a local tree or
        reported as null -- never invented (phase-4 mock size was
        illustrative and is not repeated as fact)."""
        bad = self._need("backup", "planned", "staged", "verified")
        if bad:
            return bad
        entries = []
        for p in self.plan.retire:
            size = None
            if plugins_dir is not None \
                    and isinstance(plugins_dir, (str, os.PathLike)) \
                    and not Path(plugins_dir).is_symlink() \
                    and "/" not in p.folder and "\\" not in p.folder \
                    and p.folder not in ("", ".", ".."):
                # QA p5: folder traversal / symlinked root leaked sizes
                d = Path(plugins_dir) / p.folder
                if d.is_dir() and not d.is_symlink():
                    try:
                        size = sum(f.stat().st_size for f in d.rglob("*")
                                   if f.is_file()
                                   and not f.is_symlink())
                    except OSError:
                        size = None  # vanished mid-measure: unknown
            entries.append({"folder": p.folder, "connector": p.connector,
                            "bytes": size})
        known = [e["bytes"] for e in entries if e["bytes"] is not None]
        return Result("backup", True,
                      summary=f"{len(entries)} folders to "
                              f"{self.plan.backup_dir} (moved, not deleted)",
                      data={"backup_dir": self.plan.backup_dir,
                            "entries": entries,
                            "total_bytes": sum(known)
                            if len(known) == len(entries) else None,
                            "measured": len(known) == len(entries),
                            "backup_verified": False,
                            "location": {"backup_dir":
                                         self.plan.backup_dir,
                                         "kind": "local-rehearsal",
                                         "usb": None},
                            "settings_backup": {"accent": None,
                                                "saved_values": None},
                            "confirmations": [
                                {"id": "park", "label": "Park the car",
                                 "confirmed": None},
                                {"id": "head-unit-on",
                                 "label": "Keep the head unit on",
                                 "confirmed": None},
                                {"id": "do-not-unplug",
                                 "label": "Do not unplug USB",
                                 "confirmed": None}],
                            "untouched": [_plugin(p)
                                          for p in self.plan.not_touch],
                            "rollback": list(self.plan.rollback)},
                      next_actions=["stage"])

    def stage(self, staging_root):
        bad = self._need("progress", "planned")
        if bad:
            return bad
        try:
            payloads, meta = payload.stage_payloads(self.plan)
            manifest = installer.build_staging_tree(
                self.plan, staging_root, payloads=payloads,
                payload_meta=meta)
        except (Refusal, OSError, ValueError) as e:
            r = self._refused("progress", e)
            r.variant = "error"
            r.data = {"variant": "error",
                      "backup_kept": self.state == "published"}
            r.next_actions = ["close", "rollback", "inventory"]
            return r
        self.paths["staging"] = str(staging_root)
        self.state = "staged"
        r = Result("progress", True,
                   summary=f"staged {len(manifest['apps'])} apps / "
                           f"{len(manifest['files'])} files locally",
                   data={"staging": str(staging_root),
                         "apps": manifest["apps"],
                         "files": sorted(manifest["files"]),
                         "payload_policy": meta,
                         "progress": _progress_data(self.plan, "staged")},
                   next_actions=["verify"])
        self._emit(r, "staged", r.summary)
        return r

    def verify(self, staging_root=None):
        root = staging_root or self.paths.get("staging")
        if root is None:
            return self._refused("verify", Refusal("nothing staged yet"))
        problems = installer.verify_staging_tree(root)
        if problems:
            return Result("verify", False, "problems",
                          f"{len(problems)} staging problem(s)",
                          data={"staging": str(root), "problems": problems,
                                "variant": "error", "backup_kept":
                                "backup" in self.paths},
                          errors=problems, variant="error",
                          next_actions=["close", "rollback",
                                        "inventory"])
        if self.state == "staged":
            self.state = "verified"
        apps = ([{"name": n, "connector": c} for n, c in self.plan.add]
                if self.plan else [])
        r = Result("verify", True, summary="staging hashes + connectors "
                                           "+ payload policy verified",
                   data={"staging": str(root), "problems": [],
                         "apps": apps, "app_count": len(apps) or None,
                         "per_app_answer_checked": False,
                         "android_auto_untouched": True,
                         "backup_kept": "backup" in self.paths
                         or self.state in ("published", "verified"),
                         "backup": self.paths.get("backup"),
                         "first_run": "open Gauges (260)"},
                   next_actions=["publish-local", "rollback"])
        self._emit(r, "verified", r.summary)
        return r

    def publish_local(self, staging_root, plugins_dir, backup_root):
        """Synthetic-filesystem publish rehearsal ONLY. Head-unit paths
        and symlinked roots are refused by mdeck.installer."""
        bad = self._need("progress", "staged", "verified")
        if bad:
            return bad
        r = Result("progress", False)
        self._emit(r, "publish-start", "local synthetic rehearsal")
        try:
            backup = installer.publish_staging_local(
                self.plan, staging_root, plugins_dir, backup_root)
        except (Refusal, OSError, ValueError) as e:
            out = self._refused("progress", e)
            out.variant = "error"
            out.data = {"variant": "error", "backup_kept": True,
                        "progress": _progress_data(self.plan, "error")}
            out.next_actions = ["close", "rollback", "inventory"]
            out.events = r.events
            return out
        self.paths.update(staging=str(staging_root),
                          plugins=str(plugins_dir), backup=str(backup_root))
        self.state = "published"
        r.ok, r.code = True, "ok"
        r.summary = f"published locally; backup at {backup}"
        r.data = {"backup": str(backup), "add": [n for n, _ in self.plan.add],
                  "retire": [p.folder for p in self.plan.retire],
                  "progress": _progress_data(self.plan, "published")}
        r.next_actions = ["rollback"]
        self._emit(r, "published", r.summary)
        return r

    def rollback(self, staging_root=None, plugins_dir=None, backup_root=None):
        root = staging_root or self.paths.get("staging")
        plugins = plugins_dir or self.paths.get("plugins")
        backup = backup_root or self.paths.get("backup")
        if not all((root, plugins, backup)):
            return self._refused("rollback",
                                 Refusal("rollback paths unknown; "
                                         "publish first or pass paths"))
        try:
            outcome = installer.rollback_published(root, plugins, backup)
        except (Refusal, OSError, ValueError) as e:
            return self._refused("rollback", e)
        if outcome == "rolled-back":
            self.state = "rolled-back"
        r = Result("rollback", outcome in ("rolled-back",
                                           "nothing-to-rollback"),
                   summary=f"rollback: {outcome}", variant="done",
                   data={"outcome": outcome, "backup_stays": True,
                         "apps_out": [n for n, _ in self.plan.add]
                         if self.plan else [],
                         "legacy_back": [p.folder
                                         for p in self.plan.retire]
                         if self.plan else []},
                   next_actions=["inventory"])
        self._emit(r, "rollback", outcome)
        return r

    def recover(self, staging_root, plugins_dir, backup_root):
        try:
            outcome = installer.recover_transaction(
                staging_root, plugins_dir, backup_root)
        except (Refusal, OSError, ValueError) as e:
            return self._refused("rollback", e)
        return Result("rollback",
                      outcome in ("recovered", "nothing-to-recover"),
                      summary=f"recovery: {outcome}",
                      data={"outcome": outcome},
                      next_actions=["rollback"] if outcome ==
                      "published-rollback-required" else
                      ["manual-lock-inspection"] if outcome ==
                      "lock-held-no-journal" else ["inventory"])

    def gate(self, train="NBTevo_W20204I", selection=None,
             tune_vendor_confirmed=False):
        """Screen 20: every pre-install gate, evaluated without writes."""
        checks = []
        if not isinstance(train, str):
            train = f"<{type(train).__name__}>"
        checks.append({"gate": "firmware-train",
                       "ok": train in installer.ACCEPTED_TRAINS,
                       "detail": train if train in installer.ACCEPTED_TRAINS
                       else f"{train} not in F90 profile (fail-closed, "
                            "no allow-other-framework)"})
        try:
            sel = (selection,) if isinstance(selection, str) else \
                tuple(selection) if selection is not None \
                else installer.DEFAULT_SELECTION
            if isinstance(selection, (dict, set, frozenset)):
                sel = ()
        except TypeError:
            sel = ()
        checks.append({"gate": "tune-vendor",
                       "ok": "MDeckTune" not in sel or tune_vendor_confirmed is True,
                       "detail": "exactly one tune app, only after "
                                 "identification"})
        checks.append({"gate": "airplay-gpl",
                       "ok": True,
                       "detail": "271 notice-only; GPL receiver excluded, "
                                 "separate program or dropped"})
        checks.append({"gate": "nbt-aad-polyform",
                       "ok": True,
                       "detail": "never staged/touched; HSFZ-only"})
        checks.append({"gate": "apply-to-car",
                       "ok": False,
                       "detail": APPLY_REFUSED})
        checks.append({"gate": "qnx-payload",
                       "ok": False,
                       "detail": "no QNX plugin/worker built (no SDP); "
                                 "staging is placeholder rehearsal, "
                                 "payload classes A=0 B=12 C=1 E=2 (273 ABSENT)"})
        ok = all(c["ok"] for c in checks[:4])
        data = _gate_data(train, sel, tune_vendor_confirmed)
        data["checks"] = checks
        return Result("gate", ok,
                      code="ok" if ok else "refused",
                      summary="pre-install gates evaluated; car apply and "
                              "QNX payload remain blocked by design",
                      data=data,
                      variant="gate-check" if ok else "gate-refused",
                      next_actions=["inventory", "plan"]
                      if ok else ["save-report", "close"])

    def rollback_preview(self):
        """Screen 19 confirm state: changes nothing. Restore is
        never default focus; rollback() is the confirmed action."""
        if self.plan is None:
            r = self._refused("rollback", Refusal(
                "no plan yet; inventory and plan first"))
            r.variant = "confirm"
            return r
        return Result(
            "rollback", True, variant="confirm",
            summary="confirm before anything is restored",
            data={"confirm_required": True, "nothing_changed": True,
                  "apps_out": [{"name": n, "connector": c,
                                "display_name": DISPLAY_NAMES[n]}
                               for n, c in self.plan.add],
                  "legacy_back": [p.folder for p in self.plan.retire],
                  "settings_back": {"accent": None,
                                    "saved_values": None},
                  "untouched": [_plugin(p)
                                for p in self.plan.not_touch],
                  "backup_dir": self.plan.backup_dir,
                  "backup_stays": True,
                  "confirmations": [
                      {"id": "park", "label": "Park the car",
                       "confirmed": None},
                      {"id": "head-unit-on",
                       "label": "Keep the head unit on",
                       "confirmed": None}]},
            next_actions=["close", "rollback"])

    def _save_local(self, step, path, text):
        """Save plan/report locally only (mock Save plan/report).
        Symlink and head-unit paths refused; atomic replace."""
        try:
            if not isinstance(path, (str, os.PathLike)):
                raise Refusal(f"save path {type(path).__name__} "
                              "is not a path")
            out = Path(path)
            if out.is_symlink():
                raise Refusal(f"save path {out} is a symlink; refusing")
            if out.parent.is_symlink():
                # Phase 6: writing through a symlinked parent dir
                # put the report wherever the link points.
                raise Refusal(f"save parent {out.parent} is a "
                              "symlink; refusing")
            installer._check_local(out, out)
            out.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp_name = tempfile.mkstemp(
                dir=str(out.parent), prefix=out.name + ".",
                suffix=".tmp")  # QA p5c2: never delete a foreign .tmp
            tmp = Path(tmp_name)
            try:
                view = memoryview(text.encode())
                while view:
                    view = view[os.write(fd, view):]
            finally:
                os.close(fd)
            try:
                os.replace(tmp, out)
            except BaseException:
                tmp.unlink(missing_ok=True)
                raise
        except (Refusal, OSError, ValueError) as e:
            return self._refused(step, e)
        return Result(step, True, summary=f"saved {out}",
                      data={"saved_path": str(out),
                            "bytes": len(text.encode())},
                      next_actions=["close"])

    def save_plan(self, path):
        if self.plan is None:
            return self._refused("plan", Refusal("no plan to save yet"))
        return self._save_local("plan", path, self.plan.render() + "\n")

    def save_report(self, result, path):
        if not isinstance(result, Result):
            return self._refused("plan", Refusal(
                "save_report needs a Result from this core"))
        return self._save_local(result.step, path,
                                result.to_json() + "\n")

    def apply_to_car(self, *args, **kwargs):
        return Result("gate", False, "apply-refused", APPLY_REFUSED,
                      errors=[APPLY_REFUSED], next_actions=["plan"])


def _row(rid, label, detail, state, tone="neutral"):
    return {"id": rid, "label": label, "detail": detail,
            "state": state, "tone": tone}


def _as_dict(v):
    return v if isinstance(v, dict) else {}

def _as_str_list(v):
    return [x for x in v if isinstance(x, str)] \
        if isinstance(v, (list, tuple)) else []

def _rows_for(screen, result):
    # QA p5c2: forged nested data (android_auto="x", progress steps
    # [{}], legacy_back=[1]) crashed screen_state with raw
    # AttributeError/KeyError/TypeError. A GUI binding must degrade
    # to unknown rows, never crash on a malformed Result.
    d, ok = _as_dict(result.data), result.ok
    if screen == "14-installer-inventory":
        train = d.get("train")
        aad = _as_dict(d.get("android_auto"))
        return [
            _row("head-unit", "Head unit",
                 f"{train} \u00b7 panel/touch not read" if train
                 else "train not supplied to core",
                 "Supported" if d.get("train_supported") else
                 "Unknown", "ok" if d.get("train_supported")
                 else "warn"),
            _row("existing-legacy-apps", "Existing legacy apps",
                 ", ".join(_as_str_list(d.get("legacy_apps"))) or "none found",
                 "Found" if _as_str_list(d.get("legacy_apps")) else "None"),
            _row("android-auto", "Android Auto",
                 "NBT-AAD runs alongside \u00b7 version not read"
                 if aad.get("present") else "not found in inventory",
                 "Untouched", "accent"),
            _row("other-plugins", "Other plugins",
                 ", ".join(_as_str_list(d.get("foreign_untouchable")))
                 or "none foreign", "Never touched", "accent"),
            _row("next-dry-run", "Next is a dry run",
                 "you see every change before anything is written",
                 "Dry run")]
    if screen == "14-installer-nocar":
        return [
            _row("head-unit", "Head unit",
                 "No answer on the cable / USB link", "Not found",
                 "warn"),
            _row("what-to-check", "What to check",
                 "Cable seated \u00b7 head unit on \u00b7 same "
                 "network", "Then retry"),
            _row("your-current-apps", "Your current apps",
                 "Untouched either way", "Untouched", "ok"),
            _row("never-guesses-note", "The installer never guesses "
                 "a car", "save a report and check the version in "
                 "the car", "Nothing changed")]
    if screen == "15-installer-dryrun":
        table = [x for x in d.get("table", []) if isinstance(x, dict)] if isinstance(d.get("table"), (list, tuple)) else []
        return [
            _row("app-table", "Connector / MDeck app / replaces",
                 "; ".join(f"{t.get('connector')} {t.get('display_name')} "
                           f"({t.get('status')})" for t in table),
                 f"{len(d['add']) if isinstance(d.get('add'), (list, tuple)) else 0} to add"),
            _row("not-in-default", "Not in default",
                 "; ".join(f"{t.get('connector')} {t.get('display_name')} "
                           f"({t.get('status')})"
                           for t in d.get("not_in_default", [])
                           if isinstance(t, dict))
                 if isinstance(d.get("not_in_default"), (list, tuple))
                 else "",
                 "Not installed"),
            _row("reserved-not-installed", "Reserved, not installed",
                 "273 Updates ABSENT + 274 launcher \u00b7 "
                 "NBT-AAD foreign via NBTApps, detection-only", "Reserved", "accent")]
    if screen == "16-installer-backup":
        total = d.get("total_bytes")
        return [
            _row("current-apps-settings", "Current apps + settings",
                 "Legacy apps MDeck replaces; accent/saved values "
                 "not backed up (gap)",
                 "Folders only", "warn"),
            _row("backup-location", "Backup location",
                 f"{d.get('backup_dir')} \u00b7 size "
                 + (f"{total} B measured" if total is not None
                    else "measured on copy, not yet known"),
                 "Not verified yet", "warn"),
            _row("rollback", "Rollback",
                 "Kept until you delete it", "Ready"),
            _row("before-you-start", "Before you start",
                 "Park the car \u00b7 keep head unit on \u00b7 do "
                 "not unplug USB (not collected by core)",
                 "Confirm", "warn")]
    if screen == "17-installer-progress":
        prog = _as_dict(d.get("progress"))
        rows = [_row("progress-summary",
                     f"Step {(prog.get('step_index') if isinstance(prog.get('step_index'), int) and not isinstance(prog.get('step_index'), bool) else 0) + 1} of 5",
                     f"{prog.get('app_count', 0)} apps \u00b7 "
                     f"connectors {prog.get('connector_range')} \u00b7 "
                     "legacy apps kept in backup",
                     f"{prog.get('percent', 0)}% (derived)", "accent")]
        steps = prog.get("steps") if isinstance(
            prog.get("steps"), (list, tuple)) else []
        for step in steps:
            if not isinstance(step, dict):
                continue
            rows.append(_row(f"step-{step.get('id')}",
                             str(step.get("label", "")), "",
                             str(step.get("state", "next")),
                             "ok" if step.get("state") == "done" else
                             "accent" if step.get("state") == "now"
                             else "neutral"))
        return rows
    if screen == "17-installer-error":
        kept = d.get("backup_kept")
        return [
            _row("backup", "Backup",
                 "Verified before writing \u00b7 still kept" if kept
                 else "backup state unknown in this session",
                 "Kept" if kept else "Unknown",
                 "ok" if kept else "warn"),
            _row("mdeck-apps", "MDeck apps",
                 result.summary or "publish did not complete",
                 "Not installed", "warn"),
            _row("android-auto-other-plugins",
                 "Android Auto + other plugins", "Never touched",
                 "Untouched", "ok"),
            _row("retry-note", "Retry when parked",
                 "or restore the backup to put everything back",
                 "Stopped safely")]
    if screen == "18-installer-verify":
        return [
            _row("mdeck-apps", "MDeck apps",
                 f"{d.get('app_count')} apps \u00b7 staging hashes/"
                 "connectors verified; per-app answer not checked "
                 "(gap)", "Passed" if ok else "Failed",
                 "ok" if ok else "fault"),
            _row("android-auto", "Android Auto",
                 "NBT-AAD unchanged", "Untouched", "accent"),
            _row("other-plugins", "Other plugins",
                 "OwlDrive + foreign: not moved or deleted",
                 "Untouched", "accent"),
            _row("backup-rollback", "Backup + rollback",
                 f"{d.get('backup') or 'location caller-supplied'} "
                 "\u00b7 restore any time", "Kept"),
            _row("in-the-car", "In the car",
                 "open Gauges (260) \u2014 first-run guide",
                 "Next")]
    if screen == "19-installer-rollback":
        return [
            _row("apps-go-back", "Apps go back",
                 f"{len(d['apps_out']) if isinstance(d.get('apps_out'), (list, tuple)) else 0} MDeck apps out; "
                 f"legacy back: {', '.join(_as_str_list(d.get('legacy_back')))}",
                 "From backup", "warn"),
            _row("settings-go-back", "Settings go back",
                 "accent/saved values not in rehearsal backup (gap)",
                 "Folders only", "warn"),
            _row("android-auto-other-plugins",
                 "Android Auto + other plugins",
                 "not in backup, not touched", "Untouched", "accent"),
            _row("one-more-check", "One more check after this",
                 "confirm before anything is restored; backup stays; "
                 "park + head unit on", "Confirm", "warn")]
    if screen == "20-installer-gate":
        return [
            _row("found-train", "Found", str(d.get("found_train")),
                 "Example" if result.variant == "gate-check" else
                 "Refused", "fault" if not ok else "ok"),
            _row("this-build-needs", "This build needs",
                 d.get("needs", "W20204I / V20153I"), "Known only",
                 "ok"),
            _row("why-stopped", "Why it stops",
                 "Installing on the wrong version can break apps",
                 "Fail-closed"),
            _row("what-to-do-next", "What to do next",
                 " ".join(_as_str_list(d.get("next_steps"))), "Next steps"),
            _row("current-apps-still-work", "Your current apps",
                 "still work exactly as before", "Unchanged", "ok")]
    return []


def screen_state(result):
    """Project a Result onto every phase-4 mock field (14-20 + nocar/
    error states). A GUI binds to this dict; no toolkit objects, no
    invented mock values: unknown stays unknown, gaps are named."""
    if not isinstance(getattr(result, "data", None), dict):
        result = Result(getattr(result, "step", "?"), False,
                        "refused", "malformed result object")
    variant = result.variant or result.data.get("variant", "")
    if variant == "nocar":
        screen = "14-installer-nocar"
    elif variant == "error" or (result.step == "verify"
                                 and not result.ok):
        screen = "17-installer-error"
    else:
        screen = SCREENS.get(result.step)
    contract = SCREEN_CONTRACTS.get(screen, {})
    rows = _rows_for(screen, result)
    buttons = []
    for b in contract.get("buttons", []):
        enabled = True
        sublabel = None
        if b["id"] in ("change-usb", "cancel-safely", "back-locked"):
            enabled = False          # gaps: see SCREEN_GAPS
        if b["id"] == "start-install":
            sublabel = "local rehearsal; backup moves at publish"
        if b["id"] == "cancel-safely":
            sublabel = "finishes current file first (not live)"
        if b["id"] == "restore-backup" and variant == "done":
            enabled = False
        if b["id"] == "review-changes" and not result.ok:
            enabled = False
        buttons.append({**b, "enabled": enabled, "sublabel": sublabel,
                        "default_focus": False})
    # QA p5c2: default_focus must never point at a disabled button
    # (17-progress: cancel-safely is a named gap, disabled, yet was
    # the declared default -- a GUI would ring a dead element).
    # Effective default = contract default if enabled, else first
    # enabled button, else None (17: nothing focusable, stated).
    _want = contract.get("default_focus")
    effective_default = _want if any(
        b["id"] == _want and b["enabled"] for b in buttons) else next(
        (b["id"] for b in buttons if b["enabled"]), None)
    for b in buttons:
        b["default_focus"] = b["id"] == effective_default
    step_index = contract.get("step_index")
    rail = [{"label": label,
             "state": "done" if step_index == 4 and
             result.step in ("verify", "rollback") and i < 4 else
             "done" if step_index is not None and 0 <= i < step_index
             else "active" if i == step_index else "next"}
            for i, label in enumerate(STEP_RAIL)]
    train = result.data.get("train") or result.data.get("found_train")
    chip = ("No head unit" if screen == "14-installer-nocar" else
            train or "train not read")
    return {"screen": screen, "variant": variant or "normal",
            "title_step": result.step, "ok": result.ok,
            "code": result.code, "headline": result.summary,
            "brand": "MDeck Suite", "installer_label": "Installer",
            "title": contract.get("title"),
            "subtitle": contract.get("subtitle"),
            "chip": {"label": chip,
                     "tone": "warn" if (screen or "").endswith("nocar")
                     or not result.ok else "ok"},
            "step_rail": rail, "step_index": step_index,
            "android_auto_rail": {"label": "Android Auto",
                                  "state": "Untouched"},
            "footer_note": contract.get("footer"),
            "rows": rows, "data": result.data,
            "warnings": result.warnings, "errors": result.errors,
            "buttons": buttons,
            "default_focus": effective_default,
            "contract_default_focus": contract.get("default_focus"),
            "back_target": contract.get("back_target"),
            "actions": result.next_actions,
            "progress": result.data.get("progress"),
            "progress_events": result.events,
            "elements": contract.get("elements", []),
            "gaps": SCREEN_GAPS.get(screen, [])}
