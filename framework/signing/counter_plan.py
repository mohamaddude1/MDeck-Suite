#!/usr/bin/env python3
"""Phase 14: release-counter allocation plan validator.

Ceremony checklist C02 (docs/phase13-signing-ceremony.md) is
blocking: slim+full envelopes cannot share one release
counter under one sign-side counter-state file, and an
installer that recorded the higher counter treats the
lower-counter sibling as a downgrade.  the maintainer owns the decision
(A13-A2); this tool does not decide it.  It validates a
written plan *before* any key exists, so the ceremony cannot
start on an allocation that the signer/installer will refuse
mid-release, and it prints the template the maintainer/coordinator fill
in.  No key is created, nothing is signed, canonical bundles
stay UNSIGNED; installer/signing semantics are unchanged.

Plan JSON shape (see --template):

    {"kind": "mdeck-counter-plan", "version": 1,
     "option": "distinct-counters" | "sign-one-form" |
               "format-change",
     "start_counter": <int >= 1>,
     "order": ["slim", "full"] | ["full", "slim"] |
              ["slim"] | ["full"],
     "sibling_rule": "floor" | "allow-downgrade" |
                     "not-applicable",
     "floor_counter": <int, required iff sibling_rule=floor>,
     "decided_by": "the maintainer", "date": "YYYY-MM-DD"}

Rules enforced (each mirrors a real refusal):
- distinct-counters: both forms, distinct monotonic counters
  start, start+1 in the written order; sibling_rule must be
  floor (floor_counter <= the lower allocated counter, so
  either sibling installs after the other) or explicit
  allow-downgrade.  "not-applicable" refuses: that is exactly
  the silent-downgrade trap C02 names.
- sign-one-form: exactly one form, sibling not-applicable.
- format-change: refuses as not-yet-implemented -- changing
  envelope semantics needs an integration phase + re-audit
  first (option 2 in the ceremony doc); a plan cannot wave
  it through.
- counters are bounded like the signer's
  (1..MAX_RELEASE_COUNTER = 999999999, start+1 and
  floor_counter in bound; Phase 15 D-M4 -- the old 2**31-1
  bound validated allocations the signer refuses); version is
  type-strict, the date is a real calendar date, unknown keys
  refuse, and the decision must be recorded as the maintainer's.
  --check reads the plan capped, no-follow, duplicate-key
  refusing, like every other signing-path read.
"""
import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

# Pin-equal to mdeck_sign.MAX_RELEASE_COUNTER (test asserts
# equality; not imported so this validator stays standalone).
MAX_COUNTER = 999999999
MAX_PLAN_BYTES = 65536
PLAN_KEYS = frozenset({
    "kind", "version", "option", "start_counter", "order",
    "sibling_rule", "floor_counter", "decided_by", "date"})
TEMPLATE = {
    "kind": "mdeck-counter-plan", "version": 1,
    "option": "distinct-counters",
    "start_counter": 1,
    "order": ["slim", "full"],
    "sibling_rule": "floor",
    "floor_counter": 1,
    "decided_by": "the maintainer",
    "date": "YYYY-MM-DD",
    "_note": "Template only -- not a decision. the maintainer picks the "
             "option (A13-A2); delete this note, set the real "
             "date, then validate with counter_plan.py "
             "--check <plan.json> before any keygen (C02).",
}


def validate_plan(plan):
    """Return (ok, problems, allocation).  allocation maps
    bundle form -> release_counter when the plan is usable."""
    problems = []
    if not isinstance(plan, dict):
        return False, ["plan is not a JSON object"], {}
    unknown = sorted(set(plan) - PLAN_KEYS)
    if unknown:
        problems.append("unknown plan keys %s" % unknown)
    if plan.get("kind") != "mdeck-counter-plan":
        problems.append("kind must be mdeck-counter-plan")
    if type(plan.get("version")) is not int \
            or plan.get("version") != 1:
        problems.append("version must be int 1")
    if plan.get("decided_by") != "the maintainer":
        problems.append(
            "decided_by must record the maintainer (A13-A2 is his call; "
            "a plan nobody decided refuses)")
    date = plan.get("date")
    if not isinstance(date, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}", date):
        problems.append("date must be YYYY-MM-DD")
    else:
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            problems.append(
                "date %s is not a real calendar date" % date)
    start = plan.get("start_counter")
    if not isinstance(start, int) or isinstance(start, bool) \
            or not 1 <= start <= MAX_COUNTER:
        problems.append(
            "start_counter must be an int in 1..%d"
            % MAX_COUNTER)
        start = None
    option = plan.get("option")
    order = plan.get("order")
    rule = plan.get("sibling_rule")
    allocation = {}
    if option == "format-change":
        problems.append(
            "format-change is not implemented: envelope/"
            "counter semantics must change in an integration "
            "phase and be re-audited before a plan can use it")
    elif option == "distinct-counters":
        if order not in (["slim", "full"], ["full", "slim"]):
            problems.append(
                "distinct-counters order must be "
                "[slim, full] or [full, slim]")
        elif start is not None:
            if start + 1 > MAX_COUNTER:
                problems.append(
                    "start_counter+1 exceeds counter bound")
            else:
                allocation = {order[0]: start,
                              order[1]: start + 1}
        if rule == "floor":
            floor = plan.get("floor_counter")
            if not isinstance(floor, int) \
                    or isinstance(floor, bool) \
                    or not 1 <= floor <= MAX_COUNTER:
                problems.append(
                    "floor_counter required (int in 1..%d) "
                    "when sibling_rule is floor" % MAX_COUNTER)
            elif allocation and floor > min(
                    allocation.values()):
                problems.append(
                    "floor_counter %d is above the lower "
                    "allocated counter %d: the lower-counter "
                    "sibling would still refuse as a downgrade"
                    % (floor, min(allocation.values())))
        elif rule == "allow-downgrade":
            if "floor_counter" in plan:
                problems.append(
                    "floor_counter must be absent when "
                    "sibling_rule is allow-downgrade")
        else:
            problems.append(
                "distinct-counters sibling_rule must be "
                "floor or allow-downgrade (not-applicable "
                "hides the sibling-downgrade trap, C02)")
    elif option == "sign-one-form":
        if order not in (["slim"], ["full"]):
            problems.append(
                "sign-one-form order must be [slim] or [full]")
        elif start is not None:
            allocation = {order[0]: start}
        if rule != "not-applicable":
            problems.append(
                "sign-one-form sibling_rule must be "
                "not-applicable")
        if "floor_counter" in plan:
            problems.append(
                "floor_counter must be absent for "
                "sign-one-form")
    else:
        problems.append(
            "option must be distinct-counters, sign-one-form "
            "or format-change")
    return not problems, problems, allocation


def read_plan(path):
    """Capped, regular-file, no-follow, duplicate-refusing
    plan read (Phase 15 D-M4): a symlinked/oversized plan or
    duplicate keys (last-win decided_by) refuse, exactly like
    the envelope read.  Raises ValueError."""
    flags = os.O_RDONLY
    for _flag in ("O_NOFOLLOW", "O_NONBLOCK"):
        if hasattr(os, _flag):
            flags |= getattr(os, _flag)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise ValueError("plan unreadable/symlink: %s (%s)"
                         % (path, exc.__class__.__name__))
    try:
        st = os.fstat(fd)
        if (st.st_mode & 0o170000) != 0o100000:
            raise ValueError("plan is not a regular file: %s"
                             % path)
        chunks, total = [], 0
        while total <= MAX_PLAN_BYTES:
            chunk = os.read(
                fd, min(65536, MAX_PLAN_BYTES + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        if total > MAX_PLAN_BYTES:
            raise ValueError("plan over %d-byte cap: %s"
                             % (MAX_PLAN_BYTES, path))
        raw = b"".join(chunks)
    finally:
        os.close(fd)

    def hook(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError("duplicate JSON key %r in plan"
                                 % k)
            out[k] = v
        return out
    try:
        return json.loads(raw, object_pairs_hook=hook)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("malformed plan (%s)"
                         % exc.__class__.__name__)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="counter_plan",
        description="Validate the maintainer's written release-counter "
                    "allocation plan (ceremony C02) before "
                    "any key exists. Creates nothing, signs "
                    "nothing; bundles stay UNSIGNED.")
    ap.add_argument("--template", action="store_true",
                    help="print the plan template (stdout only)")
    ap.add_argument("--check", metavar="PLAN_JSON",
                    help="validate a written plan file")
    args = ap.parse_args(argv)
    if args.template:
        print(json.dumps(TEMPLATE, indent=1, sort_keys=True))
        return 0
    if not args.check:
        ap.print_help()
        return 2
    try:
        plan = read_plan(args.check)
    except (OSError, ValueError) as exc:
        print("REFUSED: cannot read plan: %s" % exc,
              file=sys.stderr)
        return 2
    ok, problems, allocation = validate_plan(plan)
    if not ok:
        for problem in problems:
            print("REFUSED: " + problem, file=sys.stderr)
        return 2
    print("counter plan OK: allocation %s (C02 evidence; no "
          "key created, bundles remain UNSIGNED)"
          % json.dumps(allocation, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
