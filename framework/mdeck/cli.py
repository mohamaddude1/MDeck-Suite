"""MDeck framework CLI. Dry-run is the default and the only install mode:
this skeleton never connects to a car. --apply is refused explicitly."""
import argparse
import json
import sys
from pathlib import Path

from . import demo as demo_mod
from . import installer, payload, scan, sim, soak as soak_mod
from .installer import Refusal

def main(argv=None):
    ap = argparse.ArgumentParser(prog="mdeck", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan", help="inventory-first dry-run install plan")
    p.add_argument("--inventory", required=True,
                   help="fixture JSON file or Plugins/ manifest directory")
    p.add_argument("--train", default="NBTevo_W20204I")
    p.add_argument("--select", help="comma-separated MDeck apps (default set)")
    p.add_argument("--with-airplay", action="store_true")
    p.add_argument("--tune-vendor-confirmed", action="store_true")
    p.add_argument("--dry-run", action="store_true", default=True)
    p.add_argument("--apply", action="store_true",
                   help="REFUSED in skeleton: no car connection exists")
    p.add_argument("--json", action="store_true")
    sub.add_parser("allocation", help="final connector allocation + collisions")
    st = sub.add_parser("stage", help="build synthetic staging tree + sha256 manifest (local only)")
    st.add_argument("--inventory", required=True)
    st.add_argument("--staging", required=True, help="local staging dir (must be empty/absent)")
    st.add_argument("--train", default="NBTevo_W20204I")
    st.add_argument("--with-airplay", action="store_true")
    st.add_argument("--tune-vendor-confirmed", action="store_true")
    st.add_argument("--apply", action="store_true",
                    help="REFUSED: staging is local rehearsal, never a car")
    vf = sub.add_parser("verify-staging", help="verify staging hashes/connectors")
    vf.add_argument("--staging", required=True)
    s = sub.add_parser("scan-sim", help="36-ECU scan against simulated gateway")
    s.add_argument("--mode", default="full",
                   choices=["full", "quick", "group", "single"])
    s.add_argument("--group")
    s.add_argument("--address", type=lambda x: int(x, 0))
    s.add_argument("--mask", type=lambda x: int(x, 0), default=0x0C)
    s.add_argument("--ident", action="store_true")
    d = sub.add_parser("demo", aliases=["e2e"],
                       help="guided end-to-end installer rehearsal on a "
                            "synthetic HU (inventory->plan->diff->stage->"
                            "publish->verify->rollback->crash->recover)")
    d.add_argument("--inventory", default="fixtures/both-collisions.json")
    d.add_argument("--workdir", required=True,
                   help="fresh local dir for the synthetic HU")
    d.add_argument("--train", default="NBTevo_W20204I")
    d.add_argument("--no-airplay", action="store_true")
    d.add_argument("--crash-after", type=int, default=None,
                   help="crash rehearsal move count (default retire+2)")
    d.add_argument("--apply", action="store_true",
                   help="REFUSED: demo is synthetic-only, never a car")
    sub.add_parser("payload-policy",
                   help="per-connector payload licence policy 260-273")
    so = sub.add_parser("soak", help="scan/lease/fair-queue soak (sim)")
    so.add_argument("--scans", type=int, default=50)
    so.add_argument("--tcp-scans", type=int, default=5)
    so.add_argument("--threads", type=int, default=8)
    so.add_argument("--attempts", type=int, default=100)
    args = ap.parse_args(argv)

    if args.cmd in ("demo", "e2e"):
        if args.apply:
            print("REFUSED: --apply to a real HU does not exist; demo "
                  "is a synthetic rehearsal only.", file=sys.stderr)
            return 2
        try:
            demo_mod.run_demo(args.inventory, args.workdir,
                              train=args.train,
                              with_airplay=not args.no_airplay,
                              crash_after=args.crash_after)
        except (Refusal, OSError, ValueError) as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 1
        return 0

    if args.cmd == "payload-policy":
        for e in payload.payload_policy():
            print(f"{str(e['connector']):<6} {e['name']:<15} "
                  f"{e['kind']:<18} {e['licence']}")
        print("AirPlay GPL receiver: notice-only, excluded from staging. "
              "NBT-AAD PolyForm: never staged/touched. No iDriveDeck "
              "packages/*.zip or upstream binary is ever staged.")
        return 0

    if args.cmd == "soak":
        try:
            soak_mod.run_soak(scans=args.scans, tcp_scans=args.tcp_scans,
                              threads=args.threads,
                              attempts=args.attempts)
        except (ValueError, AssertionError) as e:
            print(f"SOAK FAILED: {e}", file=sys.stderr)
            return 1
        return 0

    if args.cmd == "allocation":
        print("connector  app            supersedes (legacy IDs retired)")
        for a in installer.APPS:
            print(f"{a.connector:<10} {a.name:<15} weight={a.weight} "
                  f"{', '.join(a.supersedes)}"
                  + (f"  [{a.note}]" if a.note else ""))
        for cid, what in installer.RESERVED_CONNECTORS.items():
            print(f"{cid:<10} {'(reserved)':<15} {what}")
        print("\ncollisions resolved:")
        for cid, c, i, how in installer.COLLISIONS:
            print(f"  {cid}: {c} vs {i} -> {how}")
        return 0

    if args.cmd == "scan-sim":
        try:
            engine = scan.ScanEngine(sim.SimTransport(), mask=args.mask,
                                     ident=args.ident)
            print(engine.scan(mode=args.mode, group=args.group,
                              address=args.address).render())
        except ValueError as e:
            print(f"ERROR: {e}", file=sys.stderr)
            return 2
        return 0

    if args.cmd == "verify-staging":
        problems = installer.verify_staging_tree(args.staging)
        if problems:
            for pr in problems:
                print(f"TAMPER/PROBLEM: {pr}", file=sys.stderr)
            return 1
        print(f"staging OK: {args.staging} hashes + connectors verified")
        return 0

    if args.cmd == "stage":
        if args.apply:
            print("REFUSED: --apply to a real HU does not exist; stage "
                  "is a local synthetic rehearsal only.", file=sys.stderr)
            return 2
        path = Path(args.inventory)
        if not path.exists():
            print(f"ERROR: inventory {path} does not exist", file=sys.stderr)
            return 2
        try:
            inventory = (installer.inventory_from_dir(path) if path.is_dir()
                         else installer.inventory_from_json(path))
            selection = installer.DEFAULT_SELECTION
            if args.with_airplay:
                selection = selection + ("MDeckAirplay",)
            plan = installer.build_plan(
                inventory, args.train, selection,
                tune_vendor_confirmed=args.tune_vendor_confirmed)
            payloads, meta = payload.stage_payloads(plan)
            manifest = installer.build_staging_tree(
                plan, args.staging, payloads=payloads, payload_meta=meta)
        except (Refusal, OSError, ValueError) as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 1
        print(f"staged {len(manifest['apps'])} apps, "
              f"{len(manifest['files'])} files, sha256 manifest at "
              f"{args.staging}/{installer.STAGING_MANIFEST}")
        return 0

    # plan
    if args.apply:
        print("REFUSED: skeleton has no car connection; --apply does not "
              "exist until the QNX/payload remainder is built and the "
              "parked-car gate passes. Dry-run only.", file=sys.stderr)
        return 2
    path = Path(args.inventory)
    if not path.exists():
        print(f"ERROR: inventory {path} does not exist", file=sys.stderr)
        return 2
    try:
        inventory = (installer.inventory_from_dir(path) if path.is_dir()
                     else installer.inventory_from_json(path))
    except (Refusal, OSError, ValueError) as e:
        print(f"REFUSED: corrupt inventory: {e}", file=sys.stderr)
        return 1
    selection = (tuple(s.strip() for s in args.select.split(","))
                 if args.select is not None
                 else installer.DEFAULT_SELECTION)
    if args.with_airplay and "MDeckAirplay" not in selection:
        selection = selection + ("MDeckAirplay",)
    try:
        plan = installer.build_plan(
            inventory, args.train, selection,
            tune_vendor_confirmed=args.tune_vendor_confirmed)
    except Refusal as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({
            "train": plan.train, "add": plan.add,
            "retire": [p.folder for p in plan.retire],
            "keep": [p.folder for p in plan.keep],
            "not_touch": [p.folder for p in plan.not_touch],
            "warnings": plan.warnings, "backup_dir": plan.backup_dir,
            "rollback": plan.rollback}, indent=1))
    else:
        print(plan.render())
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
