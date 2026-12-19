#!/usr/bin/env python3
"""Phase 14: native QNX porter readiness gate (evidence only).

MDeck-native QNX payload is 0/15: no licensed SDP 6.5, no HU
framework pair, no Go toolchain on this box (blocked items
1-6, docs/phase13-native-blockers.md).  Nothing here builds
anything, downloads anything, or claims a route is licensed
-- SDP cost/entitlement stay UNVERIFIED and the maintainer owns that
decision.  What this gate does is make the *porter evidence*
machine-checkable before anyone starts a native build, so a
future porter session fails closed on the wrong toolchain
instead of producing a payload that cannot load on
NBTevo_W20204I:

    python3 -m release_core.porter_readiness --template
    python3 -m release_core.porter_readiness --check ev.json
    python3 -m release_core.porter_readiness --host

--host probes this machine and reports blocked items; it is
expected to report NOT READY here.  Presence alone is never
READY (Phase 15 D-M5): qcc must report 4.4.2, Go must report
1.27.3, and the framework pair must hash to the pinned
W20204I pair; present-but-unverified/wrong is not ready.  --check validates a
porter evidence JSON against the pinned expectations below
(all cited in docs/phase13-native-blockers.md /
framework/QNX-PORT.md): SDP 6.5, qcc 4.4.2
gcc_ntoarmv7le(+_gpp), framework pair hashes = the pinned
W20204I (= V20153I) pair, runtime sonames, PIC libgcc.a
(Phase 19; OwlDrive tools/build.sh:32-33,85 only -- CalgonDD/
iDriveDeck main builds link no libgcc), Go 1.27.3,
Python+Pillow for RHMI resources.  Evidence that bundles or
redistributes the framework pair refuses outright: the pair
is a link input from the maintainer's HU, never shipped.  The qcc -V
licence probe retries a nonzero exit up to 3 attempts
(Phase 19, adapted/narrowed to the probe from CalgonDD
mtools build_mtools.sh:23; OwlDrive tools/build.sh:132 is
the licence-exit basis).  Evidence is attestation, not
proof; --host checks what it can on the porter machine.
Phase 20: forbidden-source wording (bundled/downloaded/
shared/public/...) matches case-insensitively -- capitalised
"Downloaded copy from the maintainer's HU" previously passed -- and the
host Go version is a bounded token like qcc 4.4.2
(go1.27.3.1 no longer reads as go1.27.3).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

MAX_EVIDENCE_BYTES = 65536

# Phase 16 R-L1: qcc version is a bounded token, never a
# substring.  "14.4.20", "4.4.20", "4.4.2.1" and "1.4.4.2"
# must not read as 4.4.2; "gcc_ntoarmv7le 4.4.2" and
# "4.4.2,gcc_ntoarmv7le" must.  Same rule in the Makefile
# qnx-check python parse and the CMake mirror.
QCC_442_RE = re.compile(r"(?<![0-9.])4\.4\.2(?![0-9]|\.[0-9])")


def _qcc_reports_442(out):
    return bool(QCC_442_RE.search(out or ""))

# Pinned W20204I (= V20153I) framework pair, as pinned in
# installer.EXPECTED_FRAMEWORK_PAIR / upstream profiles.
EXPECTED_PAIR = {
    "libAppFramework.A.so":
        "085b7f2a9f96734be51621a70a04c24d01525eb"
        "5e9852f45c845a7d2f4ae4c67",
    "libCoreFramework.A.so":
        "56705e56c349d9ae57a7782bd39b795cfc01391"
        "ba8ff155046f32fbe8ffad2cb",
}
EXPECTED_SONAMES = ("libm.so.2", "libsocket.so.3",
                    "libstdc++.so.6")
EVIDENCE_KEYS = frozenset({
    "kind", "version", "sdp_version", "qcc_version",
    "qcc_targets", "framework_pair_sha256", "pair_source",
    "pair_bundled_or_redistributed", "runtime_sonames",
    "pic_libgcc", "libscreen", "go_version", "python_version",
    "pillow_version", "porter", "date"})
# OwlDrive tools/build.sh:32-33 default PIC libgcc path shape.
PIC_LIBGCC_SUFFIX = ("usr/lib/gcc/arm-unknown-nto-qnx6.5.0eabi/"
                     "4.4.2/pic/libgcc.a")
TEMPLATE = {
    "kind": "mdeck-porter-evidence", "version": 1,
    "sdp_version": "6.5",
    "qcc_version": "4.4.2",
    "qcc_targets": ["gcc_ntoarmv7le", "gcc_ntoarmv7le_gpp"],
    "framework_pair_sha256": dict(EXPECTED_PAIR),
    "pair_source": "porter copy from the maintainer's HU (parked, "
                   "read-only)",
    "pair_bundled_or_redistributed": False,
    "runtime_sonames": list(EXPECTED_SONAMES),
    "pic_libgcc": "$QNX_HOST/" + PIC_LIBGCC_SUFFIX,
    "libscreen": "absent (only needed for full-screen "
                 "renderer)",
    "go_version": "1.27.3",
    "python_version": "3.x",
    "pillow_version": "x.y",
    "porter": "name",
    "date": "YYYY-MM-DD",
    "_note": "Template only. Fill from the actual porter "
             "machine; hashes must be measured there, not "
             "copied from this template. SDP licensing/cost "
             "remain UNVERIFIED until QNX confirms.",
}


def validate_evidence(ev):
    """(ok, problems) for a porter evidence dict."""
    problems = []
    if not isinstance(ev, dict):
        return False, ["evidence is not a JSON object"]
    unknown = sorted(set(ev) - EVIDENCE_KEYS)
    if unknown:
        problems.append("unknown evidence keys %s" % unknown)
    if ev.get("kind") != "mdeck-porter-evidence":
        problems.append("kind must be mdeck-porter-evidence")
    if type(ev.get("version")) is not int \
            or ev.get("version") != 1:
        problems.append("version must be int 1")
    if ev.get("sdp_version") != "6.5":
        problems.append(
            "sdp_version %r != 6.5 (SDP 8.0 evaluation does "
            "not establish 6.5 entitlement/compatibility)"
            % (ev.get("sdp_version"),))
    if ev.get("qcc_version") != "4.4.2":
        problems.append("qcc_version must be 4.4.2")
    targets = ev.get("qcc_targets")
    if not isinstance(targets, list) or not all(
            isinstance(x, str) and x for x in targets) \
            or len(set(targets)) != len(targets) or not {
            "gcc_ntoarmv7le", "gcc_ntoarmv7le_gpp"} <= set(
                targets):
        problems.append(
            "qcc_targets must include gcc_ntoarmv7le and "
            "gcc_ntoarmv7le_gpp (strings, no duplicates)")
    if ev.get("framework_pair_sha256") != EXPECTED_PAIR:
        problems.append(
            "framework pair hashes != pinned W20204I "
            "(= V20153I) pair; mismatch = stop, do not build "
            "against an unknown pair")
    if ev.get("pair_bundled_or_redistributed") is not False:
        problems.append(
            "framework pair must never be bundled or "
            "redistributed (link input only); evidence must "
            "state false")
    pair_source = ev.get("pair_source")
    if not isinstance(pair_source, str) \
            or not pair_source.strip():
        problems.append("pair_source must be named")
    elif re.search(r"download|forum|bundl|redistribut|shared|"
                   r"public",
                   re.sub(r"(?i)never (bundled|redistributed)|"
                          r"not (bundled|redistributed)", "",
                          pair_source), re.I) \
            or not re.search(r"hu\b|head unit", pair_source, re.I):
        problems.append(
            "pair_source must name a porter copy from the maintainer's HU "
            "(parked, read-only); downloaded/forum/bundled/"
            "redistributed pair sources refuse")
    sonames = ev.get("runtime_sonames")
    if not isinstance(sonames, list) or not all(
            isinstance(x, str) and x for x in sonames) \
            or len(set(sonames)) != len(sonames) or not set(
            EXPECTED_SONAMES) <= set(sonames):
        problems.append(
            "runtime_sonames must include %s "
            "(strings, no duplicates)"
            % (", ".join(EXPECTED_SONAMES),))
    pic = ev.get("pic_libgcc")
    if not isinstance(pic, str) or not pic.strip():
        problems.append(
            "pic_libgcc must name the PIC libgcc.a path "
            "(OwlDrive tools/build.sh:32-33 QNX_LIBGCC/"
            "default; Phase 19 evidence key)")
    else:
        pic_norm = pic.strip().replace("\\", "/")
        if re.search(r"bundl|redistribut|download|forum|shared|"
                     r"shipped",
                     re.sub(r"(?i)never (bundled|redistributed)|"
                            r"not (bundled|redistributed)", "",
                            pic), re.I) \
                or not (pic_norm.endswith("/" + PIC_LIBGCC_SUFFIX)
                        or (pic_norm.startswith("QNX_LIBGCC=")
                            and pic_norm.endswith(
                                "/pic/libgcc.a")
                            and "4.4.2" in pic_norm)):
            problems.append(
                "pic_libgcc must be the SDP PIC libgcc.a "
                "($QNX_HOST/%s, or QNX_LIBGCC=<path with "
                "4.4.2>/pic/libgcc.a); bundled/downloaded "
                "libgcc refuses" % PIC_LIBGCC_SUFFIX)
    if ev.get("go_version") != "1.27.3":
        problems.append(
            "go_version must be 1.27.3 (both upstream "
            "desktop installers pin it)")
    libscreen = ev.get("libscreen")
    if not isinstance(libscreen, str) or not libscreen.strip():
        problems.append(
            "libscreen must be stated: absent, or an HU-dump "
            "link input (never bundled/redistributed)")
    elif re.search(r"bundl|redistribut|download|forum|shared|"
                   r"shipped",
                   re.sub(r"(?i)never (bundled|redistributed)|"
                          r"not (bundled|redistributed)", "",
                          libscreen), re.I) \
            or not re.match(
                r"(?i)(absent\b.*|.*(hu[- ]dump|porter copy "
                r"from moe's hu).*link input.*)",
                libscreen.strip()):
        problems.append(
            "libscreen must be absent-or-HU-dump-link-input "
            "wording; bundled/redistributed/downloaded "
            "libscreen refuses")
    if not isinstance(ev.get("python_version"), str) \
            or not re.fullmatch(r"3\.\d+(\.\d+)?",
                                ev["python_version"]):
        problems.append(
            "python_version must be a measured 3.x.y version, "
            "not a placeholder")
    if not isinstance(ev.get("pillow_version"), str) \
            or not re.fullmatch(r"\d+\.\d+(\.\d+)?",
                                ev["pillow_version"]):
        problems.append(
            "pillow_version must be a measured x.y[.z] "
            "version, not a placeholder")
    if not isinstance(ev.get("porter"), str) \
            or not ev["porter"].strip() \
            or ev["porter"] == "name":
        problems.append(
            "porter must be named, not template placeholder")
    date = ev.get("date")
    if not isinstance(date, str) or not re.fullmatch(
            r"\d{4}-\d{2}-\d{2}", date):
        problems.append("date must be YYYY-MM-DD")
    else:
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            problems.append(
                "date %s is not a real calendar date" % date)
    return not problems, problems


def _run_version(argv, run):
    out, _rc = _run_version_rc(argv, run)
    return out


def _run_version_rc(argv, run):
    """(output, returncode); Phase 17 D16-02: a qcc that
    prints 4.4.2 but exits nonzero is unlicensed (OwlDrive
    tools/build.sh:132), never ready.  Exception = rc None."""
    try:
        r = run(argv, capture_output=True, text=True, timeout=10)
    except Exception:
        return "", None
    return ((getattr(r, "stdout", "") or "") +
            (getattr(r, "stderr", "") or ""),
            getattr(r, "returncode", None))


def _find_qcc(which, env=None):
    """PATH first, then $QNX_HOST/usr/bin/qcc -- upstream
    prepends that dir to PATH (CalgonDD/iDriveDeck
    native/build.sh:12, OwlDrive tools/build.sh:19), so a
    porter with QNX_HOST set but PATH not yet exported is
    found, not refused (Phase 17 D16-04)."""
    qcc = which("qcc")
    if qcc:
        return qcc
    env = os.environ if env is None else env
    host = env.get("QNX_HOST") or "/opt/qnx650/host/linux/x86"
    cand = Path(host) / "usr" / "bin" / "qcc"
    return str(cand) if cand.is_file() and os.access(cand, os.X_OK) else None


def host_probe(frameworks_dir=None, which=None, run=None, env=None):
    """Blocked-item probe of this machine.  Expected NOT
    READY on the build box; that is the correct state.
    Phase 15 D-M5: presence is present-unverified, never
    ready -- qcc/Go versions are parsed and the pair is
    hashed against the pinned W20204I pair."""
    which = which or shutil.which
    run = run or subprocess.run
    items = []
    qcc = _find_qcc(which, env)
    if not qcc:
        items.append({
            "id": "sdp-qcc", "ready": False, "verified": False,
            "detail": "no qcc (licensed SDP 6.5 absent; "
                      "cost/entitlement UNVERIFIED, "
                      "the maintainer decision)"})
    else:
        # Licence-flake retry, probe only (Phase 19): retry
        # nonzero qcc -V exits up to 3 attempts total,
        # adapted/narrowed from CalgonDD mtools
        # build_mtools.sh:23; exit-0 wrong version is final.
        out, rc, attempts = "", None, 0
        for attempts in (1, 2, 3):
            out, rc = _run_version_rc([qcc, "-V"], run)
            if rc == 0:
                break
        ok = rc == 0 and _qcc_reports_442(out)
        items.append({
            "id": "sdp-qcc", "ready": ok, "verified": ok,
            "detail": (f"qcc at {qcc} reports 4.4.2 "
                       f"(attempt {attempts}/3; licence/"
                       "entitlement still the maintainer/QNX evidence, "
                       "not proven here)") if ok else
            (f"qcc present at {qcc} but qcc -V exited {rc} "
             "after 3 attempts (unlicensed; OwlDrive "
             "tools/build.sh:132 licence check; "
             "present-unverified, not ready)")
            if rc != 0 else
            f"qcc present at {qcc} but version unverified/"
            "not 4.4.2 (present-unverified, not ready; SDP "
            "8.0 evaluation does not establish 6.5)"})
    pair_dir = Path(frameworks_dir) if frameworks_dir else (
        Path(__file__).resolve().parents[2]
        / "native" / "frameworks")
    pair = [pair_dir / name for name in EXPECTED_PAIR]
    if not all(p.is_file() and not p.is_symlink() for p in pair):
        items.append({
            "id": "framework-pair", "ready": False,
            "verified": False,
            "detail": "no porter framework pair in %s (by "
                      "design; never bundled, copy from the maintainer's "
                      "HU parked/read-only)" % pair_dir})
    else:
        digests = {}
        for name, path in zip(EXPECTED_PAIR, pair):
            h = hashlib.sha256()
            with open(path, "rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    h.update(chunk)
            digests[name] = h.hexdigest()
        ok = digests == EXPECTED_PAIR
        items.append({
            "id": "framework-pair", "ready": ok,
            "verified": ok,
            "detail": ("pair present in %s and hashes match "
                       "the pinned W20204I pair (link input "
                       "only, never bundled)" % pair_dir) if ok
            else ("pair present in %s but hashes do NOT match "
                  "the pinned W20204I pair (present-"
                  "unverified, not ready; stop)" % pair_dir)})
    env_map = os.environ if env is None else env
    libgcc_env = env_map.get("QNX_LIBGCC") or ""
    if libgcc_env.strip():
        libgcc = Path(libgcc_env)
    else:
        host_dir = env_map.get("QNX_HOST") or \
            "/opt/qnx650/host/linux/x86"
        libgcc = Path(host_dir) / PIC_LIBGCC_SUFFIX
    libgcc_ok = libgcc.is_file()
    items.append({
        "id": "pic-libgcc", "ready": libgcc_ok,
        "verified": libgcc_ok,
        "detail": (f"PIC libgcc.a present at {libgcc} "
                   "(OwlDrive tools/build.sh:32-33,85; "
                   "linked into stub, __aeabi_* gated)")
        if libgcc_ok else
        (f"no PIC libgcc.a at {libgcc} (OwlDrive "
         "tools/build.sh:32-33 QNX_LIBGCC/default; stub "
         "refuses without it, native remains 0/15)")})
    go = which("go")
    if not go:
        items.append({
            "id": "go", "ready": False, "verified": False,
            "detail": "no Go (1.27.3 pinned upstream)"})
    else:
        out, rc = _run_version_rc([go, "version"], run)
        ok = rc == 0 and bool(re.search(
            r"(?<![0-9.])go1\.27\.3(?![0-9]|\.[0-9])", out))
        items.append({
            "id": "go", "ready": ok, "verified": ok,
            "detail": f"go at {go} reports 1.27.3" if ok else
            f"go present at {go} but version unverified/not "
            "1.27.3 (present-unverified, not ready)"})
    try:
        import PIL
        pillow = PIL.__version__
    except ImportError:
        pillow = None
    pillow_ok = bool(pillow) and bool(
        re.fullmatch(r"\d+\.\d+(\.\d+)?", str(pillow)))
    items.append({
        "id": "pillow", "ready": pillow_ok,
        "verified": pillow_ok,
        "detail": ("Pillow " + str(pillow)) if pillow_ok else
        ("Pillow present but version unverified: %r"
         % (pillow,)) if pillow else
        "no Pillow (RHMI resource generation)"})
    return {"kind": "mdeck-porter-host-probe",
            "ready": all(i["ready"] for i in items),
            "items": items,
            "tier": "host probe only; MDeck-native QNX "
                    "remains 0/15, car-proven 0/11"}


def read_evidence(path):
    """Capped, regular-file, no-follow, duplicate-refusing
    evidence read (Phase 15 D-M5).  Raises ValueError."""
    flags = os.O_RDONLY
    for _flag in ("O_NOFOLLOW", "O_NONBLOCK"):
        if hasattr(os, _flag):
            flags |= getattr(os, _flag)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise ValueError("evidence unreadable/symlink: %s (%s)"
                         % (path, exc.__class__.__name__))
    try:
        st = os.fstat(fd)
        if (st.st_mode & 0o170000) != 0o100000:
            raise ValueError("evidence is not a regular file: "
                             "%s" % path)
        chunks, total = [], 0
        while total <= MAX_EVIDENCE_BYTES:
            chunk = os.read(
                fd, min(65536, MAX_EVIDENCE_BYTES + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        if total > MAX_EVIDENCE_BYTES:
            raise ValueError("evidence over %d-byte cap: %s"
                             % (MAX_EVIDENCE_BYTES, path))
        raw = b"".join(chunks)
    finally:
        os.close(fd)

    def hook(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError(
                    "duplicate JSON key %r in evidence" % k)
            out[k] = v
        return out
    try:
        return json.loads(raw, object_pairs_hook=hook)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("malformed evidence (%s)"
                         % exc.__class__.__name__)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="porter_readiness",
        description="Native QNX porter readiness gate: "
                    "validates porter evidence / probes this "
                    "host. Builds nothing; SDP licensing "
                    "stays UNVERIFIED.")
    ap.add_argument("--template", action="store_true")
    ap.add_argument("--check", metavar="EVIDENCE_JSON")
    ap.add_argument("--host", action="store_true")
    ap.add_argument("--frameworks-dir")
    args = ap.parse_args(argv)
    if args.template:
        print(json.dumps(TEMPLATE, indent=1, sort_keys=True))
        return 0
    if args.host:
        report = host_probe(args.frameworks_dir)
        print(json.dumps(report, indent=1, sort_keys=True))
        return 0 if report["ready"] else 2
    if args.check:
        try:
            ev = read_evidence(args.check)
        except (OSError, ValueError) as exc:
            print("REFUSED: cannot read evidence: %s" % exc,
                  file=sys.stderr)
            return 2
        ok, problems = validate_evidence(ev)
        if not ok:
            for problem in problems:
                print("REFUSED: " + problem, file=sys.stderr)
            return 2
        print("porter evidence OK: toolchain/pair/sonames/"
              "pic-libgcc match pinned W20204I expectations "
              "(build "
              "order in docs/phase13-native-blockers.md; "
              "native remains 0/15 until built + parked "
              "proof)")
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
