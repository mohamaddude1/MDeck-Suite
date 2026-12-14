"""CLI: build/verify a reproducible host-rehearsal bundle."""
import argparse
import json
import sys

from .bundle import (RC_VERSION, build_bundle,  # inserts framework path
                     verify_bundle)
from .rc_rehearsal import run_rc_rehearsal
from .pipeline import run_pipeline
from mdeck.installer import Refusal  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mdeck-release")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--version", default=RC_VERSION,
                   help=f"bundle version (default {RC_VERSION})")
    b.add_argument("--out", required=True)
    b.add_argument("--apply", action="store_true",
                   help="REFUSED: bundle installs nothing on a car")
    v = sub.add_parser("verify")
    v.add_argument("--bundle", required=True)
    v.add_argument("--apply", action="store_true",
                   help="REFUSED: bundle installs nothing on a car")
    r = sub.add_parser("rehearse")
    r.add_argument("--bundle", required=True)
    r.add_argument("--inventory", required=True)
    r.add_argument("--workdir", required=True)
    r.add_argument("--crash-after", type=int, default=None)
    r.add_argument("--apply", action="store_true",
                   help="REFUSED: rehearsal is synthetic-HU only")
    pl = sub.add_parser("pipeline")
    pl.add_argument("--inventory", required=True)
    pl.add_argument("--workdir", required=True)
    pl.add_argument("--version", default=RC_VERSION)
    pl.add_argument("--apply", action="store_true",
                    help="REFUSED: pipeline is synthetic-HU only")
    args = ap.parse_args(argv)
    if args.apply:
        print("REFUSED: --apply does not exist; host rehearsal only",
              file=sys.stderr)
        return 2
    if args.cmd == "build":
        try:
            r = build_bundle(args.version, args.out)
        except (Refusal, OSError, ValueError) as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 1
        print(json.dumps(r, indent=1, sort_keys=True))
        return 0
    if args.cmd == "rehearse":
        try:
            report = run_rc_rehearsal(
                args.bundle, args.inventory, args.workdir,
                crash_after=args.crash_after)
        except (Refusal, OSError, ValueError) as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 1
        print(json.dumps(
            {k: report[k] for k in
             ("bundle_version", "bundle_sha256", "bundle_size",
              "chain_root", "signed", "ok")},
            indent=1, sort_keys=True))
        return 0
    if args.cmd == "pipeline":
        try:
            report = run_pipeline(args.workdir, args.inventory,
                                  version=args.version)
        except (Refusal, OSError, ValueError) as e:
            print(f"REFUSED: {e}", file=sys.stderr)
            return 1
        print(json.dumps(
            {k: report[k] for k in
             ("version", "bundle_sha256", "bundle_size",
              "chain_root", "signed", "ok")},
            indent=1, sort_keys=True))
        return 0
    problems = verify_bundle(args.bundle)
    if problems:
        for p in problems:
            print(f"PROBLEM: {p}", file=sys.stderr)
        return 1
    print(f"bundle OK (UNSIGNED hash-chain, no authenticity): "
          f"{args.bundle} hashes + chain + licence exclusions "
          "verified; compare bundle sha256 out-of-band")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
