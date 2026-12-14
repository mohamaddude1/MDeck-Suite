"""CLI adapter over InstallerCore: renders structured results only.
A GUI would call the same core methods and bind screen_state().
--apply is refused (exit 2) on every command."""
import argparse
import sys
from pathlib import Path

from .core import APPLY_REFUSED, InstallerCore


def _print(result, as_json):
    print(result.to_json() if as_json else
          f"[{result.step}] {'OK' if result.ok else 'REFUSED'} "
          f"{result.summary}")
    return 0 if result.ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mdeck-installer-core")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("inventory", "plan", "gate", "stage", "verify",
                 "publish-local", "rollback", "recover"):
        p = sub.add_parser(name)
        p.add_argument("--inventory")
        p.add_argument("--train", default="NBTevo_W20204I")
        p.add_argument("--with-airplay", action="store_true")
        p.add_argument("--tune-vendor-confirmed", action="store_true")
        p.add_argument("--staging")
        p.add_argument("--plugins")
        p.add_argument("--backup")
        p.add_argument("--json", action="store_true")
        p.add_argument("--apply", action="store_true",
                       help="REFUSED: no car connection exists")
    args = ap.parse_args(argv)
    if args.apply:
        print(f"REFUSED: {APPLY_REFUSED}", file=sys.stderr)
        return 2
    core = InstallerCore()
    if args.cmd == "gate":
        return _print(core.gate(args.train,
                                tune_vendor_confirmed=
                                args.tune_vendor_confirmed), args.json)
    if args.cmd == "verify":
        if not args.staging:
            print("ERROR: --staging required", file=sys.stderr)
            return 2
        return _print(core.verify(args.staging), args.json)
    if args.cmd in ("rollback", "recover"):
        if not (args.staging and args.plugins and args.backup):
            print("ERROR: --staging/--plugins/--backup required",
                  file=sys.stderr)
            return 2
        fn = core.rollback if args.cmd == "rollback" else core.recover
        return _print(fn(args.staging, args.plugins, args.backup),
                      args.json)
    if args.cmd == "publish-local":
        # Validate before staging: no partial side effects on bad args
        # (QA p5: presence-only left a staged tree when publish then
        # refused a missing/symlinked/HU plugins or backup path).
        if not (args.plugins and args.backup and args.staging):
            print("ERROR: --staging/--plugins/--backup required",
                  file=sys.stderr)
            return 2
        for label, d in (("plugins", args.plugins),
                         ("backup", args.backup)):
            p = Path(d)
            if p.is_symlink() or not p.is_dir() or str(
                    p.resolve()).startswith(("/var/", "/opt/hmi/",
                                             "/fs/sda0/")):
                print(f"ERROR: --{label} {d} missing/symlink/HU path",
                      file=sys.stderr)
                return 2
    if not args.inventory:
        print("ERROR: --inventory required", file=sys.stderr)
        return 2
    r = core.load_inventory(args.inventory)
    if args.cmd == "inventory" or not r.ok:
        return _print(r, args.json)
    r = core.make_plan(args.train, with_airplay=args.with_airplay,
                       tune_vendor_confirmed=args.tune_vendor_confirmed)
    if args.cmd == "plan" or not r.ok:
        return _print(r, args.json)
    if not args.staging:
        print("ERROR: --staging required", file=sys.stderr)
        return 2
    r = core.stage(args.staging)
    if args.cmd == "stage" or not r.ok:
        return _print(r, args.json)
    if not (args.plugins and args.backup):
        print("ERROR: --plugins/--backup required", file=sys.stderr)
        return 2
    return _print(core.publish_local(args.staging, args.plugins,
                                     args.backup), args.json)


if __name__ == "__main__":
    raise SystemExit(main())
