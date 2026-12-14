"""Phase 7 RC rehearsal: install/rollback FROM the packaged bundle.

The phase-4 demo stages payloads generated from the source tree
(mdeck.payload.stage_payloads). This rehearsal proves the packaged
artifact itself: the staging tree is extracted byte-for-byte from a
verified bundle zip (every staged file hash-checked against
bundle-manifest.json), never regenerated from source. Only the
planner/allocation logic and the synthetic-HU fixture materialiser
are shared with the demo -- no payload byte comes from the tree.

Sequence (synthetic filesystem only, nothing connects to a car):
verify bundle -> inventory synthetic HU (foreign NBT-AAD/NBTApps
with nested binaries) -> plan -> stage FROM bundle -> verify staging
-> publish -> verify -> rollback -> exact pre-state -> crash
mid-publish -> journal recovery -> exact pre-state -> republish ->
final rollback -> exact pre-state, foreign byte-identical
throughout. The bundle is UNSIGNED (hash-chain only); this
rehearsal proves internal consistency and install mechanics, not
authenticity and not on-car behaviour.
"""
import hashlib
import json
import zipfile
from pathlib import Path

from . import bundle as _bundle
from mdeck import demo, installer  # noqa: E402  (bundle inserts path)
from mdeck.installer import Refusal, SimulatedCrash  # noqa: E402


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def stage_from_bundle(bundle_path, staging_root, plan):
    """Extract plan.add app folders from a verified bundle into a
    staging tree + staging-manifest.json. Refuses (nothing staged
    beyond a possibly-created empty root is removed by caller
    contract: validation happens before any write) on a tampered
    bundle, a plan app absent from the bundle, or any staged byte
    whose hash differs from the bundle manifest."""
    problems = _bundle.verify_bundle(bundle_path)
    if problems:
        raise Refusal("bundle failed verification, refusing to stage "
                      "from it: " + "; ".join(problems[:5]))
    staging_root = Path(staging_root)
    installer._check_local(staging_root, staging_root)
    if staging_root.is_symlink():
        raise Refusal("staging root is a symlink; refusing")
    if staging_root.exists() and (not staging_root.is_dir()
                                  or any(staging_root.iterdir())):
        raise Refusal(f"staging root {staging_root} not empty; "
                      "refusing to stage over unknown content")
    add = getattr(plan, "add", None)
    if not isinstance(add, (list, tuple)) or not add:
        raise Refusal("plan adds nothing; refusing empty staging")
    names = []
    for entry in add:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            raise Refusal(f"plan entry {entry!r} malformed")
        name, connector = entry
        app = installer.BY_NAME.get(name) \
            if isinstance(name, str) else None
        if app is None or connector != app.connector:
            raise Refusal(f"plan app {name!r}/{connector!r} not in "
                          "allocation; refusing")
        if name in names:
            raise Refusal(f"plan duplicate app {name}")
        names.append(name)
    if getattr(plan, "train", None) not in installer.ACCEPTED_TRAINS:
        raise Refusal(f"plan train {getattr(plan, 'train', None)!r} "
                      "not in F90 profile; refusing")
    # Read + hash-check every byte in memory before writing anything.
    with zipfile.ZipFile(bundle_path) as z:
        manifest = json.loads(z.read(_bundle.MANIFEST_NAME))
        entries = manifest["files"]
        tables = {}
        for name in names:
            prefix = name + "/"
            rels = sorted(n for n in entries if n.startswith(prefix))
            if not rels:
                raise Refusal(f"bundle contains no {name}/ folder; "
                              "refusing (bundle/plan mismatch)")
            table = {}
            for arc in rels:
                rel = arc[len(prefix):]
                parts = rel.split("/")
                if not rel or "\\" in rel or ":" in rel \
                        or any(p in ("", ".", "..") for p in parts):
                    raise Refusal(f"bundle entry {arc!r} not a safe "
                                  "relative path; refusing")
                data = z.read(arc)
                if _sha256(data) != entries[arc]["sha256"] \
                        or len(data) != entries[arc]["size"]:
                    raise Refusal(f"bundle entry {arc} hash/size "
                                  "mismatch vs bundle manifest; "
                                  "refusing")
                table[rel] = data
            tables[name] = table
    policy = [e for e in manifest["payload_policy"]
              if e.get("name") in names]
    if [e["name"] for e in policy] != sorted(
            names, key=lambda n: installer.BY_NAME[n].connector):
        raise Refusal("bundle payload policy does not cover exactly "
                      "the staged apps; refusing")
    staging_root.mkdir(parents=True, exist_ok=True)
    file_entries = {}
    for name in names:
        d = staging_root / name
        d.mkdir()
        for rel, data in sorted(tables[name].items()):
            f = d / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
            file_entries[f"{name}/{rel}"] = {
                "sha256": _sha256(data), "size": len(data)}
    staging_manifest = {
        "format": 1, "train": plan.train,
        "apps": [{"name": n,
                  "connector": installer.BY_NAME[n].connector,
                  "weight": installer.BY_NAME[n].weight}
                 for n in names],
        "files": file_entries,
        "payload_policy": policy}
    (staging_root / installer.STAGING_MANIFEST).write_text(
        json.dumps(staging_manifest, indent=1, sort_keys=True) + "\n")
    problems = installer.verify_staging_tree(staging_root)
    if problems:
        raise Refusal("staging extracted from bundle failed verify: "
                      + "; ".join(problems[:5]))
    return {"bundle_version": manifest["version"],
            "chain_root": manifest["chain_root"],
            "signed": manifest["signed"],
            "staged_apps": names,
            "staged_files": len(file_entries),
            "staging_manifest": staging_manifest}


def run_rc_rehearsal(bundle_path, inventory_path, workdir,
                     train="NBTevo_W20204I", with_airplay=True,
                     crash_after=None, log=print):
    """Full RC install/rollback rehearsal from the packaged bundle
    on a synthetic HU. Returns a report dict; raises Refusal on any
    failed check (pre-state restored wherever a transaction ran)."""
    workdir = Path(workdir)
    installer._check_local(workdir, workdir)
    if workdir.is_symlink():
        raise Refusal(f"rehearsal workdir {workdir} is a symlink; "
                      "refusing")
    if workdir.exists() and (not workdir.is_dir()
                             or any(workdir.iterdir())):
        raise Refusal(f"rehearsal workdir {workdir} not empty; "
                      "refusing to write over unknown content")
    problems = _bundle.verify_bundle(bundle_path)
    if problems:
        raise Refusal("bundle failed verification: "
                      + "; ".join(problems[:5]))
    bundle_bytes = Path(bundle_path).read_bytes()
    inv_path = Path(inventory_path)
    if not inv_path.exists():
        raise Refusal(f"inventory {inv_path} does not exist")
    report = {"bundle": str(bundle_path),
              "bundle_sha256": _sha256(bundle_bytes),
              "bundle_size": len(bundle_bytes),
              "train": train, "steps": []}

    def check(step, ok, detail):
        report["steps"].append({"step": step, "ok": bool(ok),
                                "detail": detail})
        if not ok:
            raise Refusal(f"RC rehearsal step {step} failed: {detail}")
        log(f"[{step}] {detail}")
        return detail

    fixture = (installer.inventory_from_dir(inv_path)
               if inv_path.is_dir()
               else installer.inventory_from_json(inv_path))
    plugins = workdir / "Plugins"
    staging = workdir / "staging"
    backup = workdir / "backup"
    workdir.mkdir(parents=True, exist_ok=True)
    backup.mkdir()
    demo.materialise_hu(fixture, plugins)
    inventory = installer.inventory_from_dir(plugins)
    check("inventory", len(inventory) == len(fixture),
          f"{len(inventory)} plugins on synthetic HU "
          f"({inv_path.name})")
    selection = installer.DEFAULT_SELECTION
    if with_airplay:
        selection = selection + ("MDeckAirplay",)
    plan = installer.build_plan(inventory, train, selection,
                                timestamp="RC")
    pre = installer.snapshot_tree(plugins)
    foreign_names = [p.folder for p in plan.not_touch
                     if p.kind == "foreign"]
    foreign_pre = installer.snapshot_tree(plugins, foreign_names)
    report["plan"] = {"add": plan.add,
                      "retire": [p.folder for p in plan.retire],
                      "keep": [p.folder for p in plan.keep],
                      "not_touch": [p.folder for p in plan.not_touch],
                      "foreign": foreign_names}
    check("plan", bool(plan.add),
          f"add {len(plan.add)}, retire {len(plan.retire)} to "
          f"backup, not-touch {len(plan.not_touch)} "
          f"(foreign {foreign_names})")
    total_moves = len(plan.retire) + len(plan.add)
    k = crash_after if crash_after is not None \
        else len(plan.retire) + 2
    if isinstance(k, bool) or not isinstance(k, int) \
            or not 0 <= k < total_moves:
        raise Refusal(f"crash_after {k!r} outside "
                      f"0..{total_moves - 1}")
    staged = stage_from_bundle(bundle_path, staging, plan)
    report["bundle_version"] = staged["bundle_version"]
    report["chain_root"] = staged["chain_root"]
    report["signed"] = staged["signed"]
    check("stage-from-bundle",
          installer.snapshot_tree(plugins) == pre,
          f"staged {len(staged['staged_apps'])} apps / "
          f"{staged['staged_files']} files extracted from bundle "
          f"{staged['bundle_version']} (UNSIGNED), hashes vs bundle "
          "manifest + staging verify clean; HU untouched so far")

    def foreign_ok():
        return installer.snapshot_tree(
            plugins, foreign_names) == foreign_pre

    def verify_published(label):
        live = installer.inventory_from_dir(plugins)
        mdeck = {p.name: p.connector for p in live
                 if p.kind == "mdeck"}
        want = {p.name: p.connector for p in plan.keep}
        want.update({p.name: p.connector for p in plan.not_touch
                     if p.kind == "mdeck"})
        want.update(dict(plan.add))
        check(label, mdeck == want and foreign_ok()
              and all((backup / plan.backup_dir / p.folder).is_dir()
                      for p in plan.retire),
              f"live MDeck connectors {sorted(mdeck.values())}, "
              f"{len(plan.retire)} retired in backup, foreign "
              f"{foreign_names} byte-identical")

    def verify_prestate(label):
        check(label, installer.snapshot_tree(plugins) == pre
              and foreign_ok()
              and installer.verify_staging_tree(staging) == [],
              "synthetic HU byte-identical to pre-state, staging "
              "(from bundle) intact + re-verified")

    installer.publish_staging_local(plan, staging, plugins, backup)
    verify_published("publish+verify")
    result = installer.rollback_published(staging, plugins, backup)
    check("rollback", result == "rolled-back", f"rollback: {result}")
    verify_prestate("rollback-verify")
    try:
        installer.publish_staging_local(plan, staging, plugins,
                                        backup, crash_after=k)
        raise Refusal("crash rehearsal did not crash (bug)")
    except SimulatedCrash:
        pass
    journal = installer._read_journal(backup)
    check("crash", journal is not None
          and journal["phase"] == "publishing" and foreign_ok(),
          f"simulated crash after {k}/{total_moves} moves; journal "
          "phase=publishing, foreign byte-identical mid-crash")
    result = installer.recover_transaction(staging, plugins, backup)
    check("recover", result == "recovered"
          and installer.recover_transaction(
              staging, plugins, backup) == "nothing-to-recover",
          f"journal recovery: {result} (idempotent)")
    verify_prestate("recover-verify")
    installer.publish_staging_local(plan, staging, plugins, backup)
    verify_published("republish+verify")
    result = installer.rollback_published(staging, plugins, backup)
    check("final-rollback", result == "rolled-back",
          f"final rollback: {result}")
    verify_prestate("final-verify")
    report["crash_after"] = k
    report["ok"] = all(s["ok"] for s in report["steps"])
    log(f"RC REHEARSAL OK: {len(report['steps'])} checks, bundle "
        f"{report['bundle_version']} sha256 "
        f"{report['bundle_sha256']} UNSIGNED, synthetic HU back to "
        f"exact pre-state, foreign {foreign_names} untouched. "
        "No car was connected; --apply does not exist.")
    return report
