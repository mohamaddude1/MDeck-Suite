"""Guided end-to-end host installer demo (phase 4) against a SYNTHETIC
head unit materialised in a local workdir. One command sequence:

  inventory -> plan -> dry-run diff -> stage (payload policy) -> verify
  -> publish (synthetic FS) -> verify post-state -> rollback -> verify
  exact pre-state -> crash rehearsal (publish crash_after=k) -> journal
  recovery -> verify exact pre-state -> publish again -> verify ->
  final rollback -> verify exact pre-state, foreign byte-identical
  throughout (sha256 snapshot proof, NBT-AAD nested binary included).

Nothing connects to a car; head-unit paths are refused by the same
_check_local gate as every other local rehearsal, and the CLI refuses
--apply for this command exactly as for plan/stage. The workdir must
be absent or empty: the demo never writes over unknown content.
"""
import json
import xml.sax.saxutils
from pathlib import Path

from . import installer, payload
from .installer import Refusal, SimulatedCrash

def _manifest_text(plugin):
    cid = plugin.connector
    dep = ("" if cid is None else
           "<config><dependencies><pluginAppConnector><type>Etch</type>"
           f"<id>{cid}</id></pluginAppConnector></dependencies></config>")
    # Escape: a crafted inventory name must not inject a second
    # <name> into the materialised manifest (QA phase 4).
    return (f"<plugin><name>{xml.sax.saxutils.escape(plugin.name)}"
            f"</name>{dep}</plugin>")

def materialise_hu(inventory, plugins_dir):
    """Synthetic Plugins/ tree from an inventory: manifest + data.bin
    per folder, foreign folders get a nested binary (the byte-identical
    proof has something real to protect)."""
    plugins_dir.mkdir(parents=True)
    seen = set()
    for p in inventory:
        # QA phase 4: folder "../../evil" materialised OUTSIDE the
        # synthetic HU; folder is a single component or refusal.
        installer._component(p.folder, "demo inventory folder")
        if p.folder in seen:
            raise Refusal(f"demo inventory duplicate folder {p.folder}")
        seen.add(p.folder)
        d = plugins_dir / p.folder
        d.mkdir()
        (d / f"{p.folder}.manifest").write_text(_manifest_text(p))
        (d / "data.bin").write_bytes(bytes(range(256)) + p.folder.encode())
        if p.kind == "foreign":
            (d / "sub").mkdir()
            (d / "sub" / "foreign.bin").write_bytes(b"\x00\xff" * 500)

def _foreign_snapshot(plan, plugins_dir):
    names = [p.folder for p in plan.not_touch if p.kind == "foreign"]
    return installer.snapshot_tree(plugins_dir, names), names

def _check(step, ok, detail, report):
    report["steps"].append({"step": step, "ok": bool(ok),
                            "detail": detail})
    if not ok:
        raise Refusal(f"demo step {step} failed: {detail}")
    return detail

def run_demo(inventory_path, workdir, train="NBTevo_W20204I",
             with_airplay=True, crash_after=None, log=print):
    """Run the guided sequence; returns a report dict. Raises Refusal
    (nothing published / pre-state restored) on any failed check."""
    workdir = Path(workdir)
    installer._check_local(workdir, workdir)
    if workdir.is_symlink():
        raise Refusal(f"demo workdir {workdir} is a symlink; refusing")
    if workdir.exists() and not workdir.is_dir():
        raise Refusal(f"demo workdir {workdir} is not a directory")
    if workdir.exists() and any(workdir.iterdir()):
        raise Refusal(f"demo workdir {workdir} not empty; refusing to "
                      "write over unknown content (pick a fresh dir)")
    inv_path = Path(inventory_path)
    if not inv_path.exists():
        raise Refusal(f"inventory {inv_path} does not exist")
    report = {"workdir": str(workdir), "train": train, "steps": []}
    plugins = workdir / "Plugins"
    staging = workdir / "staging"
    backup = workdir / "backup"

    # 1. Inventory: parse fixture, materialise synthetic HU, read back.
    fixture = (installer.inventory_from_dir(inv_path) if inv_path.is_dir()
               else installer.inventory_from_json(inv_path))
    workdir.mkdir(parents=True, exist_ok=True)
    backup.mkdir()
    materialise_hu(fixture, plugins)
    inventory = installer.inventory_from_dir(plugins)
    _check("inventory", len(inventory) == len(fixture),
           f"{len(inventory)} plugins materialised + read back from "
           f"synthetic Plugins/ ({inv_path.name})", report)
    log(f"[1/9 inventory] {report['steps'][-1]['detail']}")

    # 2. Plan + 3. dry-run diff (no writes yet beyond the synthetic HU).
    selection = installer.DEFAULT_SELECTION
    if with_airplay:
        selection = selection + ("MDeckAirplay",)
    plan = installer.build_plan(inventory, train, selection,
                                timestamp="DEMO")
    pre_plugins = installer.snapshot_tree(plugins)
    foreign_pre, foreign_names = _foreign_snapshot(plan, plugins)
    diff = {"add": plan.add,
            "retire": [p.folder for p in plan.retire],
            "keep": [p.folder for p in plan.keep],
            "not_touch": [p.folder for p in plan.not_touch],
            "warnings": plan.warnings}
    report["plan"] = diff
    _check("plan", bool(plan.add),
           f"add {len(plan.add)} (connectors "
           f"{plan.add[0][1]}..{plan.add[-1][1]}), retire "
           f"{len(plan.retire)} to backup, keep {len(plan.keep)}, "
           f"not-touch {len(plan.not_touch)} "
           f"({', '.join(foreign_names)} foreign)", report)
    log(f"[2/9 plan] {report['steps'][-1]['detail']}")
    log("[3/9 dry-run diff] " + json.dumps(
        {k: diff[k] for k in ("add", "retire", "not_touch")}))
    _check("dry-run", installer.snapshot_tree(plugins) == pre_plugins,
           "dry-run changed nothing on the synthetic HU", report)
    if not plan.add:
        raise Refusal("demo plan adds nothing (selection already "
                      "installed); pick a fixture that needs staging")
    total_moves = len(plan.retire) + len(plan.add)
    k = crash_after if crash_after is not None else len(plan.retire) + 2
    if isinstance(k, bool) or not isinstance(k, int) \
            or not 0 <= k < total_moves:
        # Validated BEFORE publish (was after a publish+rollback).
        raise Refusal(f"crash_after {k!r} outside 0..{total_moves - 1}")

    # 4. Stage payloads per licence policy + verify hashes/policy.
    payloads, meta = payload.stage_payloads(plan)
    manifest = installer.build_staging_tree(
        plan, staging, payloads=payloads, payload_meta=meta)
    problems = installer.verify_staging_tree(staging)
    _check("stage+verify", not problems,
           f"staged {len(manifest['apps'])} apps / "
           f"{len(manifest['files'])} files, sha256 + payload policy "
           f"verified; AirPlay notice-only, no GPL/PolyForm payload",
           report)
    log(f"[4/9 stage] {report['steps'][-1]['detail']}")

    def verify_published(label):
        live = installer.inventory_from_dir(plugins)
        mdeck = {p.name: p.connector for p in live if p.kind == "mdeck"}
        # QA phase 4: already-installed (keep) and unselected MDeck
        # apps are live too; wanting only plan.add false-failed the
        # demo on a partially-installed car.
        want = {p.name: p.connector for p in plan.keep}
        want.update({p.name: p.connector for p in plan.not_touch
                     if p.kind == "mdeck"})
        want.update(dict(plan.add))
        ok = (mdeck == want
              and _foreign_snapshot(plan, plugins)[0] == foreign_pre
              and all((backup / plan.backup_dir / p.folder).is_dir()
                      for p in plan.retire))
        return _check(label, ok,
                      f"live MDeck connectors {sorted(mdeck.values())}, "
                      f"{len(plan.retire)} retired in backup, foreign "
                      f"{foreign_names} byte-identical", report)

    def verify_prestate(label):
        ok = (installer.snapshot_tree(plugins) == pre_plugins
              and installer.verify_staging_tree(staging) == [])
        return _check(label, ok,
                      "synthetic HU byte-identical to pre-state, "
                      "staging intact + re-verified", report)

    # 5. Publish (synthetic FS only) + 6. verify post-state.
    installer.publish_staging_local(plan, staging, plugins, backup)
    log("[5/9 publish] " + verify_published("publish+verify"))

    # 7. Rollback + verify exact pre-state.
    result = installer.rollback_published(staging, plugins, backup)
    _check("rollback", result == "rolled-back", f"rollback: {result}",
           report)
    log("[6/9 rollback] " + verify_prestate("rollback-verify"))

    # 8. Crash rehearsal: crash mid-publish, journal recovery.
    try:
        installer.publish_staging_local(plan, staging, plugins, backup,
                                        crash_after=k)
        raise Refusal("crash rehearsal did not crash (bug)")
    except SimulatedCrash:
        pass
    journal = installer._read_journal(backup)
    _check("crash", journal is not None
           and journal["phase"] == "publishing",
           f"simulated crash after {k}/{total_moves} moves; journal "
           f"phase=publishing, lock held for recovery", report)
    log(f"[7/9 crash] {report['steps'][-1]['detail']}")
    result = installer.recover_transaction(staging, plugins, backup)
    _check("recover", result == "recovered",
           f"journal recovery: {result} (idempotent: "
           f"{installer.recover_transaction(staging, plugins, backup)})",
           report)
    log("[8/9 recover] " + verify_prestate("recover-verify"))

    # 9. Publish again, verify, final rollback to exact pre-state.
    installer.publish_staging_local(plan, staging, plugins, backup)
    verify_published("republish+verify")
    result = installer.rollback_published(staging, plugins, backup)
    _check("final-rollback", result == "rolled-back",
           f"final rollback: {result}", report)
    log("[9/9 republish+rollback] " + verify_prestate("final-verify"))
    report["foreign"] = foreign_names
    report["crash_after"] = k
    report["ok"] = all(s["ok"] for s in report["steps"])
    log(f"DEMO OK: {len(report['steps'])} checks, synthetic HU back "
        f"to exact pre-state, foreign {foreign_names} untouched. "
        "No car was connected; --apply does not exist.")
    return report
