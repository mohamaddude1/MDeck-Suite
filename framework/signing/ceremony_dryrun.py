#!/usr/bin/env python3
"""Phase 13 signing-ceremony readiness: dry-run, host-side only.

What this is: a rehearsal of the maintainer's future release-key ceremony
(docs/phase13-signing-ceremony.md) that proves every mechanical
step works today, on a synthetic bundle, with a throwaway key
that is created in a temp directory OUTSIDE this project tree
and deleted before this script returns.

What this is NOT:
- No real/release key is created, pinned, published or kept.
  The throwaway fingerprint in the report must never be pinned
  or published; it authenticates nothing.
- The canonical 9.3.17-rc1 slim/full bundles are only read
  (hash + sidecar + "no signature beside them"). They stay
  UNSIGNED, their version is not bumped and they are not
  rebuilt or signed here. Signing a real bundle, embedding a
  pin in the installer and rebuilding are coordinator/the maintainer
  steps at ceremony time, not dry-run steps.
- Nothing touches a car, a network or an author. NBT-AAD is
  foreign/detection-only and is not involved at all.

Usage:
    python3 framework/signing/ceremony_dryrun.py --checklist
    python3 framework/signing/ceremony_dryrun.py [--json]
        [--no-canonical] [--workdir /tmp/<must-not-exist>]

--checklist creates nothing at all. A full dry-run creates its
workdir (0700, outside the project tree, must not already
exist) and always deletes it, seed first (best-effort zero
overwrite; SSD wear-levelling means overwrite is hygiene, not
proof of erasure -- the real seed belongs on encrypted/offline
storage, see the checklist).
"""
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parents[1]
# Phase 17: canonical identity is pinned here, not derived
# from the sidecar beside the zip (whoever replaces the zip
# can replace the sidecar; D03 must catch a swapped pair).
CANONICAL = (
    ("slim", "framework/installable-routes/dist/"
             "mdeck-suite-9.3.17-rc1-slim.zip",
     8913996,
     "c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5"
     "a2d3d0ce5f1803bb", 120),
    ("full", "framework/installable-routes/dist/"
             "mdeck-suite-9.3.17-rc1.zip",
     18689911,
     "51050b3099ed6e7da99ac83263758a25886d7285594ccd"
     "568b7dfb803ee9225e", 215),
)


def _load_sign():
    spec = importlib.util.spec_from_file_location(
        "mdeck_sign", HERE / "mdeck_sign.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------
# The ceremony checklist (data, so tests can pin its shape).
# owner: moe | coordinator | host. blocking=True means the real
# ceremony must not proceed past that item until it is done.
# ------------------------------------------------------------------
CEREMONY_CHECKLIST = (
    # decide
    {"id": "C01", "phase": "decide", "owner": "moe",
     "blocking": True,
     "action": "the maintainer says go for a real release key (until then "
               "bundles stay UNSIGNED, authenticity = "
               "sha256 verified out-of-band; the sidecar "
               "beside the zip is not out-of-band).",
     "evidence": "the maintainer's explicit go-ahead, recorded with date."},
    {"id": "C02", "phase": "decide", "owner": "coordinator",
     "blocking": True,
     "action": "Decide the release-counter allocation for the "
               "slim+full pair BEFORE generating anything: the "
               "sign-side counter-state refuses reuse, so slim "
               "and full envelopes cannot share one counter "
               "value under one state file, and an installer "
               "that recorded the higher counter will treat "
               "the lower-counter sibling as a downgrade. "
               "Allocate distinct monotonic counters per "
               "envelope (record which is which) or change the "
               "format in an integration phase first. Phase "
               "14: write the plan from counter_plan.py "
               "--template and validate it with --check "
               "before keygen; the validator refuses a shared "
               "counter, a missing sibling rule and an "
               "unimplemented format-change.",
     "evidence": "Written counter plan validated by "
                 "counter_plan.py --check (start value, "
                 "slim/full order, install-side floor/"
                 "allow-downgrade implication). Dry-run checks "
                 "D09 (reuse refuses) + D13 (pair allocation "
                 "rehearsal)."},
    {"id": "C03", "phase": "decide", "owner": "moe",
     "blocking": True,
     "action": "Choose seed storage: encrypted/offline medium "
               "the maintainer controls, plus a sealed offline backup. "
               "The tool writes a raw hex seed file (0600); "
               "encryption is the storage layer's job, the "
               "tool does not encrypt. Passphrase (if any) is "
               "the maintainer's alone, never in chat/repo/car.",
     "evidence": "Storage + backup locations named (not the "
                 "passphrase, never the seed)."},
    # prepare
    {"id": "C04", "phase": "prepare", "owner": "host",
     "blocking": True,
     "action": "Run this dry-run on the ceremony machine and "
               "require every check pass, including canonical "
               "bundle hashes matching their sidecars and no "
               "signature/pin/key material in the tree.",
     "evidence": "Dry-run report (throwaway fingerprint in it "
                 "is DO-NOT-PIN)."},
    {"id": "C05", "phase": "prepare", "owner": "coordinator",
     "blocking": True,
     "action": "Confirm the tree to be signed from is the "
               "canonical one: installer PINNED_PUBKEYS_HEX "
               "and REVOKED_KEY_IDS still empty, bundle "
               "version current (superseded bundles refuse to "
               "sign), ci/bundle suites green at exact counts.",
     "evidence": "Dry-run checks D01-D03 + suite counts."},
    # generate
    {"id": "C06", "phase": "generate", "owner": "moe",
     "blocking": True,
     "action": "Generate offline, outside the project tree, "
               "with the maintainer present: mdeck_sign.py keygen --out "
               "<encrypted/offline path> --pin-out <pin.json>. "
               "Refuses in-tree paths and overwrites; seed "
               "file is 0600. Abort on any refusal -- do not "
               "work around it.",
     "evidence": "key_id + grouped fingerprint from keygen; "
                 "seed path outside tree (path only)."},
    {"id": "C07", "phase": "generate", "owner": "moe",
     "blocking": True,
     "action": "Back the seed up sealed/offline immediately "
               "and verify the backup is readable before "
               "anything is published. Losing the seed = new "
               "key + manual re-trust, never silent rotation.",
     "evidence": "Backup verified by the maintainer (yes/no, no seed "
                 "material in the record)."},
    # publish
    {"id": "C08", "phase": "publish", "owner": "moe",
     "blocking": True,
     "action": "Publish the grouped fingerprint + pin JSON "
               "out-of-band through a channel the maintainer controls, "
               "and read the fingerprint back from that "
               "channel character-for-character against "
               "keygen's output. Publication is what makes "
               "later signatures authenticity.",
     "evidence": "Published fingerprint == keygen fingerprint "
                 "(two-channel readback)."},
    # integrate
    {"id": "C09", "phase": "integrate", "owner": "coordinator",
     "blocking": True,
     "action": "Version bump (never reuse a version): embed "
               "the public key hex in installer "
               "PINNED_PUBKEYS_HEX, rebuild slim+full "
               "byte-identical, builder verify 0 problems, "
               "fresh sidecars. From that build, destructive "
               "installer runs refuse unsigned/other-key "
               "bundles.",
     "evidence": "New version, both hashes/sizes/entry counts, "
                 "verify output."},
    # sign-release
    {"id": "C10", "phase": "sign-release", "owner": "moe",
     "blocking": True,
     "action": "Sign each release envelope with its allocated "
               "strictly-increasing --release-counter and the "
               "sign-side --counter-state file (C02 plan). A "
               "failed envelope write burns the counter; "
               "never reuse a burned value. Back up the "
               "counter-state file with the pin (it is public "
               "data, but losing it loses reuse protection).",
     "evidence": "Envelope per bundle + counter-state copy."},
    {"id": "C11", "phase": "sign-release", "owner": "host",
     "blocking": True,
     "action": "Verify each envelope against the published "
               "pin/fingerprint (not the envelope's embedded "
               "key alone) before it leaves the machine; a "
               "self-consistent signature with no pin proves "
               "nothing about authenticity.",
     "evidence": "verify OK with --pubkey pin / --fingerprint."},
    # verify-install
    {"id": "C12", "phase": "verify-install",
     "owner": "coordinator", "blocking": True,
     "action": "Installer dry-run with --signature + "
               "--pinned-fingerprint + --counter-state "
               "against a copy of the plugins tree; confirm "
               "unsigned and wrong-key bundles refuse and "
               "rollback (recovery) stays exempt from counter "
               "policy. Parked-car steps remain the maintainer-gated and "
               "are not part of the ceremony.",
     "evidence": "Dry-run transcript; car-proven stays 0/11 "
                 "until a parked session proves otherwise."},
    # rotation / revocation
    {"id": "C13", "phase": "rotation", "owner": "moe",
     "blocking": False,
     "action": "Rotation/compromise: generate the new key "
               "the same way (C06-C08), version-bump pinning "
               "both keys during transition, then move the old "
               "key_id to REVOKED_KEY_IDS. Honest limit: an "
               "installer that never receives the revocation "
               "build cannot know.",
     "evidence": "New fingerprint published out-of-band; "
                 "revocation build version."},
    # abort
    {"id": "C14", "phase": "abort", "owner": "moe",
     "blocking": True,
     "action": "Abort conditions: seed ever in repo/chat/"
               "car/bundle, seed file group/world-readable, "
               "fingerprint mismatch on readback, counter "
               "reuse attempted, signing a superseded or "
               "misnamed bundle, or any dry-run check failing. "
               "On abort after keygen, treat the seed as "
               "exposed: destroy it and restart from C01 with "
               "a fresh key.",
     "evidence": "Abort reason recorded; no pin published "
                 "from an aborted ceremony."},
)


def checklist_summary():
    counts = {}
    for item in CEREMONY_CHECKLIST:
        counts[item["phase"]] = counts.get(item["phase"], 0) + 1
    return {"total": len(CEREMONY_CHECKLIST),
            "blocking": sum(1 for i in CEREMONY_CHECKLIST
                            if i["blocking"]),
            "by_phase": dict(sorted(counts.items())),
            "ids": [i["id"] for i in CEREMONY_CHECKLIST]}


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _installer_pin_slots():
    """(pinned, revoked) via the sign tool's strict pin-slot
    parser (Phase 15 AB14-01: exactly one plain top-level
    assignment per slot; AugAssign/AnnAssign/conditional
    reassign refuse).  (None, None) when missing/unparseable,
    which fails D02 closed."""
    try:
        slots = _load_sign()._installer_pin_slots()
    except Exception:
        return (None, None)
    return slots if slots is not None else (None, None)


def _is_stray_material(path):
    """Phase 15 D-L6: key/seed/pin/signature material by any
    plausible name, including extensionless/symlink forms a
    seed saved as seed.txt or rehearsal would take."""
    name = path.name.lower()
    return (
        name in ("pin.json", "seed.txt", "rehearsal")
        or name.endswith((".key", ".seed", ".pem", ".sig.json"))
        or "seed" in name
        or name.startswith("rehearsal")
        or (name.endswith(".json") and "pin" in name))


def _stray_material(base, root):
    stray = []
    if base.is_dir():
        for p in sorted(base.rglob("*")):
            # lexists, not is_file: a broken-symlink envelope/
            # seed is still stray material.
            if os.path.lexists(p) \
                    and not (p.is_dir() and not p.is_symlink()) \
                    and _is_stray_material(p):
                try:
                    stray.append(str(p.relative_to(root)))
                except ValueError:
                    stray.append(str(p))
    return stray


def _signature_beside(bundle_path):
    """lexists: a broken-symlink envelope beside a canonical
    bundle still means not-unsigned (Phase 15 D-L6)."""
    return os.path.lexists(str(bundle_path) + ".sig.json")


def _synthetic_bundle(path, payload=b"ceremony dry-run payload\n"):
    manifest = json.dumps(
        {"bundle": "synthetic-ceremony-dryrun"},
        sort_keys=True).encode() + b"\n"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for name, data in (("bundle-manifest.json", manifest),
                           ("payload.txt", payload)):
            info = zipfile.ZipInfo(name, (2026, 12, 14, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    return path


def _run_cli(sign, argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), \
            contextlib.redirect_stderr(err):
        rc = sign.main(argv)
    return rc, out.getvalue(), err.getvalue()


def run_dry_run(workdir=None, check_canonical=True):
    """Full rehearsal. Returns the report dict; raises
    ValueError on a refused workdir (before creating anything
    the caller did not ask for)."""
    sign = _load_sign()
    checks = []

    def check(cid, ok, detail):
        checks.append({"id": cid,
                       "status": "pass" if ok else "FAIL",
                       "detail": detail})
        return ok

    # D01: no key/pin/signature material sitting in the tree.
    stray = []
    for base in (HERE, PROJECT_ROOT / "framework"
                 / "installable-routes" / "dist"):
        # Recursive (Phase 14) + widened names/lexists
        # (Phase 15 D-L6).
        stray += _stray_material(base, PROJECT_ROOT)
    check("D01", not stray,
          "no key/seed/pin/signature material in "
          "framework/signing or dist"
          if not stray else f"stray material: {stray}")

    # D02: installer pin slots still empty (no real key pinned).
    pinned, revoked = _installer_pin_slots()
    check("D02", pinned == () and revoked in ((), frozenset()),
          f"PINNED_PUBKEYS_HEX={pinned!r} "
          f"REVOKED_KEY_IDS={revoked!r} (empty = UNSIGNED era)")

    # D03: canonical bundles present, sidecar-true, unsigned.
    canonical = {}
    if check_canonical:
        for label, rel, want_bytes, want_sha, want_entries \
                in CANONICAL:
            path = PROJECT_ROOT / rel
            entry = {"path": rel, "present": path.is_file()}
            if entry["present"]:
                digest = _sha256_file(path)
                sidecar = Path(str(path) + ".sha256")
                # Exact sidecar parse (Phase 14): "<sha256>  "
                # "<filename>", not a substring search.
                sidecar_ok = False
                if sidecar.is_file():
                    parts = sidecar.read_text().split()
                    sidecar_ok = parts == [digest, path.name]
                try:
                    with zipfile.ZipFile(path) as z:
                        entries = len(z.namelist())
                except zipfile.BadZipFile:
                    entries = None
                entry.update(
                    bytes=path.stat().st_size, sha256=digest,
                    entries=entries,
                    pinned_ok=(digest == want_sha
                               and path.stat().st_size
                               == want_bytes
                               and entries == want_entries),
                    sidecar_ok=sidecar_ok,
                    signature_beside=_signature_beside(path))
            canonical[label] = entry
        check("D03", all(
            e["present"] and e.get("pinned_ok")
            and e.get("sidecar_ok")
            and not e.get("signature_beside")
            for e in canonical.values()),
            "; ".join(f"{k} {e.get('bytes')}B/"
                      f"{e.get('entries')} entries sha256="
                      f"{str(e.get('sha256'))[:12]}... "
                      f"pinned_ok={e.get('pinned_ok')} "
                      f"sidecar_ok={e.get('sidecar_ok')} "
                      f"unsigned={not e.get('signature_beside')}"
                      for k, e in canonical.items()))
    else:
        check("D03", True, "canonical check skipped by caller")

    # Workdir: outside the tree, must not exist, deleted after.
    if workdir is not None:
        work = Path(workdir).resolve()
        if work == PROJECT_ROOT or PROJECT_ROOT in work.parents \
                or len(work.parts) < 3:
            raise ValueError(
                f"workdir {work} refused: must be outside the "
                f"project tree and not a shallow path")
        if os.path.lexists(work):
            raise ValueError(
                f"workdir {work} exists; refusing to use or "
                f"delete a pre-existing directory")
        work.mkdir(parents=True, mode=0o700)
    else:
        work = Path(tempfile.mkdtemp(
            prefix="mdeck-ceremony-dryrun-"))
        os.chmod(work, 0o700)
    if PROJECT_ROOT in work.resolve().parents:
        shutil.rmtree(work, ignore_errors=True)
        raise ValueError("temp workdir landed inside project")

    throwaway = {}
    seed_hex = None
    try:
        key = work / "rehearsal.key"
        pin = work / "pin.json"
        rc, out, err = _run_cli(sign, [
            "keygen", "--out", str(key), "--pin-out", str(pin)])
        mode = key.stat().st_mode & 0o777 if key.is_file() else None
        check("D04", rc == 0 and mode == 0o600,
              f"throwaway keygen rc={rc} seed mode="
              f"{oct(mode) if mode is not None else None} "
              f"(outside tree, deleted after)")
        if rc != 0:
            raise RuntimeError(f"keygen failed: {err.strip()}")
        seed_hex = key.read_text().strip()
        pin_obj = json.loads(pin.read_text())
        pub = bytes.fromhex(pin_obj["public_key_hex"])
        throwaway = {
            "key_id": pin_obj["key_id"],
            "fingerprint": pin_obj["fingerprint"],
            "trust": "DO NOT PIN OR PUBLISH: throwaway "
                     "dry-run key, deleted before return",
        }
        check("D05", pin_obj.get("kind") == "mdeck-pubkey-pin"
              and pin_obj["key_id"] == sign.key_id(pub)
              and sign.normalise_fingerprint(
                  pin_obj["fingerprint"])
              == hashlib.sha256(pub).hexdigest()
              and seed_hex not in json.dumps(pin_obj),
              "pin JSON shape/key_id/fingerprint recompute; "
              "no seed material in pin")

        bundle = _synthetic_bundle(work / "synthetic.zip")
        envelope = work / "synthetic.sig.json"
        counter = work / "counter.json"
        rc, out, err = _run_cli(sign, [
            "sign", "--key", str(key), "--bundle", str(bundle),
            "--release-counter", "1", "--out", str(envelope),
            "--counter-state", str(counter)])
        check("D06", rc == 0 and envelope.is_file(),
              f"synthetic bundle signed rc={rc} counter=1 "
              f"(canonical bundles never signed here)")
        rc_pin, out_pin, _ = _run_cli(sign, [
            "verify", "--bundle", str(bundle),
            "--signature", str(envelope), "--pubkey", str(pin)])
        rc_fp, _, _ = _run_cli(sign, [
            "verify", "--bundle", str(bundle),
            "--signature", str(envelope),
            "--fingerprint", pin_obj["fingerprint"]])
        check("D07", rc_pin == 0 and rc_fp == 0
              and "authenticated by trusted key" in out_pin,
              f"verify vs pin rc={rc_pin}, vs fingerprint "
              f"rc={rc_fp}")

        tampered = _synthetic_bundle(
            work / "tampered.zip", payload=b"tampered\n")
        rc_t, _, _ = _run_cli(sign, [
            "verify", "--bundle", str(tampered),
            "--signature", str(envelope), "--pubkey", str(pin)])
        wrong_fp = " ".join(["0000"] * 16)
        rc_w, _, _ = _run_cli(sign, [
            "verify", "--bundle", str(bundle),
            "--signature", str(envelope),
            "--fingerprint", wrong_fp])
        check("D08", rc_t != 0 and rc_w != 0,
              f"tampered bundle refuses rc={rc_t}; wrong "
              f"fingerprint refuses rc={rc_w}")

        rc_reuse, _, err_reuse = _run_cli(sign, [
            "sign", "--key", str(key), "--bundle", str(bundle),
            "--release-counter", "1",
            "--out", str(work / "reuse.sig.json"),
            "--counter-state", str(counter)])
        check("D09", rc_reuse != 0,
              "counter reuse refuses (slim+full need distinct "
              f"counters, checklist C02) rc={rc_reuse}")

        rc_unsigned, out_u, _ = _run_cli(sign, [
            "verify", "--bundle", str(bundle),
            "--signature", str(work / "absent.sig.json")])
        check("D10", rc_unsigned == 3
              and out_u.startswith("UNSIGNED"),
              f"missing envelope reports UNSIGNED rc="
              f"{rc_unsigned} (authenticity = sidecar only)")

        # D13 (Phase 14): pair allocation rehearsal -- the
        # C02 distinct-counters option end to end on synthetic
        # slim/full stand-ins: counters 2 then 3 under one
        # counter-state (counter 1 was burned by D06), both
        # verify, and the state records the higher counter,
        # which is why the written plan needs a floor or an
        # explicit allow-downgrade for the lower sibling.
        pair_ok = True
        pair_detail = []
        for label, counter_value in (("slim", 2), ("full", 3)):
            standin = _synthetic_bundle(
                work / (label + "-standin.zip"),
                payload=(label + " stand-in\n").encode())
            env = work / (label + "-standin.sig.json")
            rc_s, _, err_s = _run_cli(sign, [
                "sign", "--key", str(key),
                "--bundle", str(standin),
                "--release-counter", str(counter_value),
                "--out", str(env),
                "--counter-state", str(counter)])
            rc_v, _, _ = _run_cli(sign, [
                "verify", "--bundle", str(standin),
                "--signature", str(env),
                "--pubkey", str(pin)])
            pair_ok = pair_ok and rc_s == 0 and rc_v == 0
            pair_detail.append(
                f"{label} counter={counter_value} "
                f"sign_rc={rc_s} verify_rc={rc_v}")
        state = json.loads(counter.read_text())
        highest = max(
            v["highest_release_counter"]
            for v in state["keys"].values())
        check("D13", pair_ok and highest == 3,
              "; ".join(pair_detail)
              + f"; counter-state highest={highest} (lower "
                "sibling needs plan floor/allow-downgrade, "
                "C02; validate with counter_plan.py)")
    finally:
        # Seed first, best-effort overwrite, then the tree.
        key_path = work / "rehearsal.key"
        try:
            if key_path.is_file():
                size = key_path.stat().st_size
                with open(key_path, "r+b") as fh:
                    fh.write(b"\x00" * size)
                    fh.flush()
                    os.fsync(fh.fileno())
        except OSError:
            pass
        shutil.rmtree(work, ignore_errors=True)

    deleted = not os.path.lexists(work)
    check("D11", deleted,
          "throwaway workdir (seed included) deleted; nothing "
          "kept, nothing pinned, nothing published")
    throwaway["deleted"] = deleted

    report = {
        "kind": "mdeck-signing-ceremony-dryrun",
        "phase": 19,
        "tier": "host rehearsal only; no real key created, "
                "canonical 9.3.17-rc1 slim/full remain UNSIGNED, "
                "car-proven 0/11, MDeck-native QNX 0/15",
        "ok": all(c["status"] == "pass" for c in checks),
        "checks": checks,
        "canonical": canonical,
        "throwaway": throwaway,
        "checklist": checklist_summary(),
    }
    if seed_hex and seed_hex in json.dumps(report):
        report["ok"] = False
        report["checks"].append({
            "id": "D12", "status": "FAIL",
            "detail": "seed material leaked into report"})
    else:
        report["checks"].append({
            "id": "D12", "status": "pass",
            "detail": "no seed material in report"})
    report["checks"].sort(key=lambda c: int(c["id"][1:]))
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="ceremony_dryrun",
        description="Signing-ceremony dry-run: rehearses the "
                    "ceremony on a synthetic bundle with a "
                    "throwaway key that is deleted before "
                    "return. No real key is created; canonical "
                    "bundles stay UNSIGNED.")
    ap.add_argument("--checklist", action="store_true",
                    help="print the ceremony checklist only; "
                         "creates nothing")
    ap.add_argument("--json", action="store_true",
                    help="machine-readable report")
    ap.add_argument("--no-canonical", action="store_true",
                    help="skip canonical bundle hash check")
    ap.add_argument("--workdir",
                    help="temp workdir to create outside the "
                         "project tree (must not exist; deleted "
                         "after)")
    args = ap.parse_args(argv)
    if args.checklist:
        if args.json:
            print(json.dumps(
                {"checklist": list(CEREMONY_CHECKLIST),
                 "summary": checklist_summary()},
                indent=1, sort_keys=True))
        else:
            for i in CEREMONY_CHECKLIST:
                print(f"{i['id']} [{i['phase']}/{i['owner']}"
                      f"{'/blocking' if i['blocking'] else ''}] "
                      f"{i['action']}")
                print(f"     evidence: {i['evidence']}")
            print(checklist_summary())
        return 0
    try:
        report = run_dry_run(
            workdir=args.workdir,
            check_canonical=not args.no_canonical)
    except (ValueError, RuntimeError) as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=1, sort_keys=True))
    else:
        for c in report["checks"]:
            print(f"{c['id']} {c['status']}: {c['detail']}")
        print(f"throwaway key {report['throwaway'].get('key_id')}"
              f" -- {report['throwaway'].get('trust')}")
        print("DRY-RUN " + ("OK" if report["ok"] else "FAILED")
              + ": no real key created; 9.3.17-rc1 slim/full "
                "remain UNSIGNED")
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
