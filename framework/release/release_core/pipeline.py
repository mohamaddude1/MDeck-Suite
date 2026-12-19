"""Phase 9 payload build pipeline rehearsal (PC only, synthetic HU).

source -> staging -> bundle -> verify -> synthetic apply -> verify
-> write-sequence simulation -> rollback -> exact pre-state, plus
reproducibility (build twice, byte-identical) and tamper refusal.

Version: 18.0.0-rc1 (bundle.RC_VERSION).  7.0.0-rc1 (Phase 7),
9.0.0-rc1 (Phase 9), 10.0.0-rc1 (Phase 10), 12.0.0-rc1 and
12.0.1-rc1 (Phase 12), 13.0.0-rc1 (Phase 13), 14.0.0-rc1
(Phase 14), 15.0.0-rc1 (Phase 15) are superseded and never
reused for new content; Phase 17 Fix3 changed the writeops
manifest bytes (phase 17), hence the 17.0.0 bump (16 skipped:
no Phase 16 writeops change), and the Phase 17 re-audit
RD17-01 manifest-text change bumped 17.0.0-rc1 -> 18.0.0-rc1
(neither reused).  -rc1: no QNX payload exists (A=0), UNSIGNED hash-chain,
installable on a car = 0%.  Nothing connects to a car; --apply to a
real HU is refused by the CLI (exit 2).  Synthetic-HU apply/rollback
rehearses all 14 allocation connectors 260-273 as placeholders
(271 AirPlay notice-only GPL separate, 272 tune slot, 273 Updates
ABSENT from the canonical bundles -- placeholder rehearsal only,
not a shipped Updates app), foreign NBT-AAD / NBTApps
byte-identical throughout, detection-only, never staged or touched.
"""
import hashlib
import json
import zipfile
from pathlib import Path

from . import bundle as _bundle
from .rc_rehearsal import stage_from_bundle
from mdeck import demo, installer, writeops  # noqa: E402
from mdeck.installer import Refusal  # noqa: E402

PIPELINE_VERSION = _bundle.RC_VERSION      # 18.0.0-rc1
ALL_SELECTION = tuple(a.name for a in installer.APPS)   # 260-273


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def run_pipeline(workdir, inventory_path, version=PIPELINE_VERSION,
                 train="NBTevo_W20204I", log=print):
    """Full pipeline rehearsal in a fresh/empty workdir.  Returns a
    report dict; raises Refusal on any failed check."""
    if version in ("7.0.0-rc1", "9.0.0-rc1", "10.0.0-rc1",
                   "12.0.0-rc1", "12.0.1-rc1", "13.0.0-rc1",
                   "14.0.0-rc1"):
        raise Refusal(f"{version} is a superseded historical bundle; "
                      "never reuse it for new content (use "
                      f"{PIPELINE_VERSION})")
    workdir = Path(workdir)
    installer._check_local(workdir, workdir)
    if workdir.is_symlink():
        raise Refusal(f"pipeline workdir {workdir} is a symlink")
    if workdir.exists() and (not workdir.is_dir()
                             or any(workdir.iterdir())):
        raise Refusal(f"pipeline workdir {workdir} not empty; "
                      "refusing to write over unknown content")
    inv_path = Path(inventory_path)
    if not inv_path.exists():
        raise Refusal(f"inventory {inv_path} does not exist")
    workdir.mkdir(parents=True, exist_ok=True)
    report = {"version": version, "steps": []}

    def check(step, ok, detail):
        report["steps"].append({"step": step, "ok": bool(ok),
                                "detail": detail})
        if not ok:
            raise Refusal(f"pipeline step {step} failed: {detail}")
        log(f"[{step}] {detail}")

    # 1. source -> bundle (twice: reproducibility)
    b1 = workdir / f"mdeck-{version}.zip"
    b2 = workdir / f"mdeck-{version}-rebuild.zip"
    r1 = _bundle.build_bundle(version, b1)
    r2 = _bundle.build_bundle(version, b2)
    check("build-reproducible",
          r1["sha256"] == r2["sha256"] and r1["size"] == r2["size"]
          and b1.read_bytes() == b2.read_bytes(),
          f"bundle {version} {r1['size']} B sha256 {r1['sha256']} "
          f"chain_root {r1['chain_root']} UNSIGNED, byte-identical "
          "rebuild")
    report.update(bundle_sha256=r1["sha256"], bundle_size=r1["size"],
                  chain_root=r1["chain_root"], signed=False,
                  files=len(r1["files"]))

    # 2. verify + licence/NOTICE bundle + writeops manifest canonical
    problems = _bundle.verify_bundle(b1)
    with zipfile.ZipFile(b1) as z:
        names = z.namelist()
        manifest = json.loads(z.read(_bundle.MANIFEST_NAME))
        writeops_text = z.read("writeops-manifest.txt").decode()
        notice = z.read("NOTICE.txt").decode()
    licences = sorted(n for n in names if n.startswith("licenses/"))
    check("verify-licences-writeops",
          problems == [] and manifest["version"] == version
          and manifest["signed"] is False
          and licences == sorted(_bundle.LICENCE_FILES)
          and writeops_text == writeops.feature_manifest_text()
          and "AirPlay" in notice and "NBT-AAD" in notice
          and not any("nbt-aad" in n.lower() or n.endswith(".so")
                      for n in names),
          f"verify clean, {len(licences)} licence entries, "
          "writeops manifest canonical, AirPlay GPL notice-only, "
          "NBT-AAD absent, no binary payload")
    wm = json.loads(writeops_text)
    check("write-features-tiered",
          {f["connector"] for f in wm["features"]}
          == set(range(260, 271)) | {272, 273, 274}
          and len(wm["features"]) == 17
          and all("mock-tested" in f["tier"]
                  for f in wm["features"]
                  if f["connector"] not in (273, 274))
          and all("placeholder plan only" in f["tier"]
                  for f in wm["features"]
                  if f["connector"] in (263, 266, 270))
          and [f["tier"] for f in wm["features"]
               if f["connector"] == 273][0].startswith("ABSENT")
          and [f["tier"] for f in wm["features"]
               if f["connector"] == 274][0].startswith("ABSENT")
          and all(f["car_proven"] is False for f in wm["features"]),
          "write features 260-270+272 tiered per feature "
          "(263/266/270 placeholder-only), 273 ABSENT, 274 "
          "reserved, car_proven=False throughout (honest tier)")

    # 3. tamper refusal (byte flip + forged signed flag)
    raw = bytearray(b1.read_bytes())
    raw[len(raw) // 2] ^= 0xFF
    tampered = workdir / "tampered.zip"
    tampered.write_bytes(bytes(raw))
    check("tamper-refused", _bundle.verify_bundle(tampered) != [],
          "single-byte tamper refused by verify")

    # 4. synthetic HU -> plan (ALL 260-273) -> stage from bundle
    fixture = (installer.inventory_from_dir(inv_path)
               if inv_path.is_dir()
               else installer.inventory_from_json(inv_path))
    plugins, staging, backup = (workdir / "Plugins",
                               workdir / "staging",
                               workdir / "backup")
    backup.mkdir()
    demo.materialise_hu(fixture, plugins)
    inventory = installer.inventory_from_dir(plugins)
    plan = installer.build_plan(
        inventory, train, ALL_SELECTION, timestamp="P9",
        tune_vendor_confirmed=True)   # identification rehearsal
    pre = installer.snapshot_tree(plugins)
    foreign = [p.folder for p in plan.not_touch if p.kind == "foreign"]
    foreign_pre = installer.snapshot_tree(plugins, foreign)
    staged = stage_from_bundle(b1, staging, plan)
    check("stage-all-connectors",
          sorted(c for _n, c in plan.add) == list(range(260, 274))
          and len(staged["staged_apps"]) == 14
          and installer.verify_staging_tree(staging) == []
          and installer.snapshot_tree(plugins) == pre,
          f"staged 14 apps connectors 260-273 from bundle "
          f"({staged['staged_files']} files; 271 notice-only), "
          "staging verify clean, HU untouched")

    # 5. synthetic apply -> verify -> write simulation -> rollback
    installer.publish_staging_local(plan, staging, plugins, backup)
    live = {p.name: p.connector
            for p in installer.inventory_from_dir(plugins)
            if p.kind == "mdeck"}
    check("synthetic-apply-verify",
          sorted(live.values()) == list(range(260, 274))
          and installer.snapshot_tree(plugins, foreign)
          == foreign_pre,
          f"live connectors 260-273 on synthetic HU, foreign "
          f"{foreign} byte-identical (NBT-AAD untouched)")
    sim = writeops.simulate_all()
    check("write-sequences-simulated", sim["ok"],
          f"{len(sim['checks'])} write-sequence checks pass "
          "(fault clear, exhaust, xDrive, CBS, strobe, accent, "
          "launch, tune) with hand-back/restore; mock tier only")
    result = installer.rollback_published(staging, plugins, backup)
    check("rollback-exact-prestate",
          result == "rolled-back"
          and installer.snapshot_tree(plugins) == pre
          and installer.snapshot_tree(plugins, foreign)
          == foreign_pre,
          "rollback to exact pre-state, foreign byte-identical")
    report["ok"] = all(s["ok"] for s in report["steps"])
    report["foreign"] = foreign
    report["write_checks"] = len(sim["checks"])
    log(f"PIPELINE OK: {len(report['steps'])} steps, bundle "
        f"{version} sha256 {r1['sha256']} UNSIGNED, synthetic HU "
        "back to exact pre-state. No car connected; --apply "
        "refused; installable 0% (no QNX payload).")
    return report
