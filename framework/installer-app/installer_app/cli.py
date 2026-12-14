"""CLI: run screens 14-20 flow on a synthetic HU and render proof.
--apply is refused (exit 2) on every command; dry-run only."""
import argparse
import json
import sys

from .app import render_all, run_flow
from mdeck.installer import Refusal  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(prog="mdeck-installer-app")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("flow", "render"):
        p = sub.add_parser(name)
        p.add_argument("--inventory", required=True)
        p.add_argument("--workdir", required=True)
        p.add_argument("--out", help="render output dir (render)")
        p.add_argument("--apply", action="store_true",
                       help="REFUSED: no car connection exists")
    args = ap.parse_args(argv)
    if args.apply:
        print("REFUSED: --apply to a real HU does not exist; "
              "dry-run and local synthetic rehearsal only, "
              "parked-car gate first", file=sys.stderr)
        return 2
    try:
        flow = run_flow(args.inventory, args.workdir)
        out = {"flow": flow["flow"],
               "live_connectors": flow["live_connectors"],
               "prestate_restored": flow["prestate_restored"]}
        if args.cmd == "render":
            if not args.out:
                print("ERROR: --out required", file=sys.stderr)
                return 2
            written, png = render_all(flow, args.out)
            out["html"] = written
            out["png"] = png or "Pillow unavailable; HTML only"
    except (Refusal, OSError, ValueError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
