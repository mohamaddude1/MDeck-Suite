#!/usr/bin/env python3
"""Prepare a public-safe, text-only GitHub export of MDeck Suite.

Source : ~/workspace/id6-f90-suite/
Output : ~/workspace/mdeck-github-export/repo/  (+ this script copied in)

Public-safety rules (repo will be PUBLIC):
- Text/code/docs/design-source only. Snapshot push is UTF-8 only,
  max 2000 files / 16 MiB, so no PNGs or other binaries at all.
- Excluded entirely: inputs/ (uploaded installers + extractions),
  repos/ (upstream clones), framework/installable-routes/ and
  framework/installable/ (bundle builders that carve/repackage
  third-party payloads; personal-only/GPL/conditional contents),
  all dist bundles, .so/.exe/.zip/.pak/.o/.pyc and other binaries,
  design render rounds/states/gallery PNGs, payload preview PNGs.
- Borderline docs excluded (detailed gated/personal-only contents or
  step-by-step gated-bundle construction): see EXCLUDED_DOCS.
- Sanitized: maintainer first name / GitHub handle, employer name,
  home paths, fake test VIN -- except the intentional MIT
  copyright name, which remains in LICENSE and in LICENSE_TEXT
  below (the audit's maintainer-name hits are exactly those).
  No real VIN/phone/email/Drive links or keys were found in the
  source audit; the audit below re-checks.  Audit patterns are
  split-concatenated so this script does not match itself.
- docs/installer-exe-research.md is intentionally INCLUDED
  (research notes only, no credential values) while
  framework/installer-exe/ code is excluded (B14-4 split).
- Re-prepare + full-tree re-audit after each phase lands and
  before any push; a snapshot predating the current phase
  must not be pushed as-is (B14-4).
- RB19-01 (Phase 19 Fix1): the audit is FAIL-CLOSED.
  Phase 19 audit docs are excluded as a class (below), and
  any audit hit outside the exact labelled false positives
  (sanitized fake VIN, QNX symbol email-shaped string,
  hero-artwork prose mentions with no source URL, MIT
  copyright name in LICENSE/prepare.py) -- or a file-count/
  size limit breach -- refuses: non-zero exit, no EXPORT.md
  success text, and the generated tree is removed so a
  leaked snapshot cannot be pushed by mistake.  Safety no
  longer rests on a human reading EXPORT.md hit counts.
- RB20-01 (Phase 20 Fix1): Phase 20 audit + re-audit docs
  are denylisted by explicit name AND by phase-generic
  patterns for every future phase (phase20-99 and
  phase100-999 audit/reaudit), so the per-phase denylist
  gap cannot recur: a future audit doc is excluded by
  default and including one needs a deliberate pattern
  change after review.  Established pre-Phase-20 inclusions
  are decided explicitly and preserved (Phase 11-15 A/C/D
  audits and AB/CD re-audits already in the export stay
  included; every B-licence audit stays excluded by name;
  Phase 16-19 audit/re-audit classes stay excluded).
  The fail-closed audit above does not catch audit docs
  (they carry hashes/counts, not personal-data hits), so
  this denylist is the control, not the audit.
- Nothing here executes source-tree code; files are read as text.
"""
import fnmatch
import hashlib
import os
import re
import shutil
import sys

SRC = os.path.expanduser("~/workspace/id6-f90-suite")
OUT = os.path.expanduser("~/workspace/mdeck-github-export/repo")
SELF = os.path.abspath(__file__)

TEXT_EXT = {".md", ".txt", ".json", ".py", ".c", ".h", ".sh",
            ".css", ".html", ".manifest"}
TEXT_NAMES = {"Makefile", "CMakeLists.txt"}

# Docs excluded as borderline for a public repo: detailed enumeration
# of personal-only/conditional bundle contents, or instructions for
# constructing gated bundles from third-party payloads.
EXCLUDED_DOCS = {
    "docs/installable-routes.md",
    "docs/installable-candidate.md",
    "docs/payload-map.md",
    "docs/audit-phase10-B-licence.md",
    "docs/phase11-audit-B-licence.md",
    "docs/phase12-audit-b-licence.md",
    "docs/phase13-audit-B-licence.md",
    "docs/phase14-audit-B-licence.md",
    # Phase 15 audit B15-02: B-licence audits are gated-
    # contents detail and stay excluded (explicit list --
    # phase15 was missing, so a naive re-prepare would
    # have published it).  A/C/D audits and AB re-audits
    # remain included per the established pattern
    # (phase11/12 AB re-audits are in the export); a
    # B-only re-audit would be excluded like the B audit.
    "docs/phase15-audit-B-licence.md",
    "docs/phase15-reaudit-B.md",
    "docs/phase15-reaudit-B-licence.md",
    # Phase 16 Team 2 licence doc is the same B-licence
    # class (gated-contents census/provenance detail);
    # excluded by explicit name, checked at integration.
    "docs/phase16-team2-licence.md",
    # RB16-02 (Phase 16 fix2): the Phase 16 re-audit docs
    # are excluded as a class -- B-licence is gated-
    # contents detail like the Phase 15 B re-audit, and
    # A/C/D are excluded with it so a naive re-prepare
    # cannot publish any of them.  Team 1/3 docs and the
    # integration doc remain included per pattern.
    "docs/phase16-reaudit-A-installer.md",
    "docs/phase16-reaudit-B-licence.md",
    "docs/phase16-reaudit-C-ui.md",
    "docs/phase16-reaudit-D-logic.md",
    # RB17-04 (Phase 17 Fix2): same class as Phase 16 --
    # Team 2 licence doc + audit B are gated-contents
    # detail, and audits A/C/D are excluded with them so
    # a naive re-prepare cannot publish any Phase 17
    # audit.  Team 1/3 docs remain included per pattern.
    # The Fix2 licence doc itself is the same B-licence
    # class and is excluded with them.
    "docs/phase17-team2-licence.md",
    "docs/phase17-audit-A-installer.md",
    "docs/phase17-audit-B-licence.md",
    "docs/phase17-audit-C-ui.md",
    "docs/phase17-audit-D-logic.md",
    "docs/phase17-fix2-licence.md",
    # RA17AB-01 (Phase 17 re-audit fix): Phase 17 re-audit
    # docs are the same gated-contents class (conditional
    # residuals, exe handoff, export internals) and are
    # excluded as a class, like Phase 16 re-audits above,
    # so a naive re-prepare cannot publish any of them.
    "docs/phase17-reaudit-AB.md",
    "docs/phase17-reaudit-CD.md",
    # Phase 18 INTEGRATION: audit docs excluded as a class
    # (same pattern as Phase 16/17; only audit D was in the
    # tree, A/B/C named so a naive re-prepare cannot publish
    # them if they land).  Team/fix/integration docs remain
    # included per pattern.
    "docs/phase18-audit-A-installer.md",
    "docs/phase18-audit-B-licence.md",
    "docs/phase18-audit-C-ui.md",
    "docs/phase18-audit-D-logic.md",
    # RB19-01 (Phase 19 Fix1): Phase 19 audit docs excluded
    # as a class, same pattern as Phase 16/17/18 -- audit B
    # is gated-contents detail and A/C/D are excluded with
    # it, so a naive re-prepare cannot publish any of them
    # (before this, none were named and all four would have
    # been included).  Team/fix/integration docs remain
    # included per pattern.
    "docs/phase19-audit-A-installer.md",
    "docs/phase19-audit-B-licence.md",
    "docs/phase19-audit-C-ui.md",
    "docs/phase19-audit-D-logic.md",
    # R19AB-01 (Phase 19 Fix2-cycle): Phase 19 re-audit
    # docs are the same gated-contents class and are
    # excluded by explicit name AND by the
    # EXCLUDED_DOC_PATTERNS glob below, so a naive
    # re-prepare cannot publish AB/CD or any later
    # phase19-reaudit-*.md (e.g. a reaudit-fix doc).
    # Team/fix/integration docs remain included.
    "docs/phase19-reaudit-AB.md",
    "docs/phase19-reaudit-CD.md",
    # RB20-01 (Phase 20 Fix1): Phase 20 audit docs excluded
    # as a class, same pattern as Phase 16/17/18/19, plus
    # the Phase 20 re-audit names -- and the phase-generic
    # EXCLUDED_DOC_PATTERNS below cover phase20-99 /
    # phase100-999 audit+reaudit so this gap stops
    # recurring each phase.  Team/fix/integration docs
    # remain included per pattern.
    "docs/phase20-audit-A-installer.md",
    "docs/phase20-audit-B-licence.md",
    "docs/phase20-audit-C-ui.md",
    "docs/phase20-audit-D-logic.md",
    "docs/phase20-reaudit-AB.md",
    "docs/phase20-reaudit-CD.md",
    "docs/delivery-summary.md",  # personal delivery note, stale counts
    # Names direct PNGWing source URLs/hashes for reference-only
    # hero artwork (no redistribution licence); same class as
    # design/HERO-LICENCE.md + design/NOTICES.md below.
    "docs/phase12-hero-artwork.md",
}
# R19AB-01 + RB20-01: doc globs excluded as a class,
# matched in included() in addition to the explicit
# EXCLUDED_DOCS names above (explicit names stay so
# EXPORT.md lists the known docs; the globs catch later
# siblings and future phases).  RB20-01 phase-generic:
# every audit/re-audit doc from Phase 20 on is excluded
# by default (phase20-99, phase100-999), so a naive
# re-prepare in a future phase cannot publish that
# phase's audit class before anyone updates this list --
# including one then needs a deliberate pattern change
# after review.  Pre-Phase-20 inclusions are preserved
# as decided explicitly above: Phase 11-15 A/C/D audits
# and AB/CD re-audits already in the export remain
# included, B-licence audits remain excluded by name,
# Phase 16-19 classes remain excluded by name/pattern.
EXCLUDED_DOC_PATTERNS = (
    "docs/phase19-reaudit-*.md",
    "docs/phase[2-9][0-9]-audit-*.md",
    "docs/phase[2-9][0-9]-reaudit-*.md",
    "docs/phase[1-9][0-9][0-9]-audit-*.md",
    "docs/phase[1-9][0-9][0-9]-reaudit-*.md",
)
# Tests that load the excluded bundle-builder/installer code.
EXCLUDED_TESTS = {
    "framework/tests/test_qa_phase9_installable.py",
    "framework/tests/test_phase9_framework.py",
    "framework/tests/test_phase10_framework.py",
}
EXCLUDED_DIRS = (
    "inputs/", "repos/",
    "framework/installable-routes/", "framework/installable/",
    # Phase 13 audit B13-5: Windows installer-exe work is not
    # cleared for the public export; exclude until the
    # maintainer/coordinator deliberately includes it.  The
    # research doc docs/installer-exe-research.md stays
    # included on purpose (notes only, B14-4).
    "framework/installer-exe/",
    "framework/native/out-host/",
    "design/rounds/", "design/states/", "design/emulator-phase9/",
    "design/phase1/", "design/phase2/", "design/hero-judgement/",
    # Phase 12 FIX2: PNGWing hero artwork is reference-only /
    # personal-use with no redistribution licence -- source,
    # derived art and the generator/licence text naming its
    # URLs/hashes stay out of the public export entirely.
    "design/hero-src/", "design/hero-art/",
    "design/payload-resources/previews/",
)
EXCLUDED_FILES = {
    "design/HERO-LICENCE.md",
    "design/HERO-JUDGEMENT.md",
    "design/src/hero_art.py",
    "design/NOTICES.md",  # names PNGWing source ids/terms
}
INCLUDE_TOP = ("README.md", "CHANGELOG.md", "docs/", "framework/", "design/")

# Tokens are split-concatenated so this script, which is
# copied into the public export, does not itself contain the
# maintainer handle/employer/home-path/fake-VIN strings it
# sanitizes (Phase 13 audit B13-4); the audit below therefore
# includes prepare.py.  The MIT copyright name in
# LICENSE_TEXT is intentional and is the only maintainer-name
# hit, in LICENSE and here.
SANITIZE = [
    (r"moha" r"maddude1?", "maintainer"),
    (r"\bMo" r"e's\b", "the maintainer's"),
    (r"\bMo" r"e\b", "the maintainer"),
    (r"\bKai" r"zen\b", "employer"),
    (r"/home/" r"hatch", "~"),
    (r"WBS1234" r"5678901234", "WBS" "00000000000000"),
]

def canonical_bundles():
    """Canonical bundle pins DERIVED from the tree (Phase 12
    FIX2: hardcoded 9.3.3 pins went stale at 9.3.7).  Version
    is read as text from build_bundle.py (never executed);
    size/sha256 are measured from dist/ and must match the
    sidecars, else the export refuses rather than publishing
    stale pins.  Integration version bumps self-update."""
    builder = os.path.join(
        SRC, "framework/installable-routes/build_bundle.py")
    text = open(builder, encoding="utf-8").read()
    m = re.search(r'^VERSION = "([0-9]+\.[0-9]+\.[0-9]+-rc[0-9]+)"',
                  text, re.M)
    if not m:
        raise SystemExit("prepare: VERSION not found in "
                         "build_bundle.py; refusing stale pins")
    out = []
    for suffix in ("-slim", ""):
        name = "mdeck-suite-%s%s.zip" % (m.group(1), suffix)
        path = os.path.join(
            SRC, "framework/installable-routes/dist", name)
        if not os.path.isfile(path):
            raise SystemExit("prepare: canonical bundle "
                             "missing: " + path)
        digest = hashlib.sha256(
            open(path, "rb").read()).hexdigest()
        sidecar = open(path + ".sha256",
                       encoding="utf-8").read().split()
        if not sidecar or sidecar[0].lower() != digest:
            raise SystemExit("prepare: sidecar mismatch for "
                             + name + "; refusing stale pins")
        out.append((name, os.path.getsize(path), digest))
    return out

THIRD_PARTY = """# Third-party notices and attribution

MDeck Suite is a merge/upgrade study built on three open-source
iDrive 6 projects. No upstream binaries, payloads, artwork or
proprietary data are included in this repository; the items below
are design/code references, and any future build must preserve the
upstream copyright and licence notices in full.

| Project | Pin studied | Licence |
| --- | --- | --- |
| CalgonDD/Custom-ID6-Apps | clone `e1c34a20`; installer exe asserted v1.8.9 (carved files are not claimed built from that commit) | MIT core. Its AirPlay receiver is GPL-3.0 (separate program) and is **excluded** from this export and from any public bundle. |
| inotbarnacle/iDriveDeck | `9c947a55` (v0.7.20) | MIT in `source/`; no root LICENSE upstream. Prebuilt `packages/*.zip` payloads are **conditional / not cleared for public redistribution** and are excluded; rebuild from source or ask upstream. |
| mygse/dds-owldrive-mg1 (OwlDrive, DDS Performance) | `13c2ecd0` = v2.34 | MIT, with inotbarnacle attribution; Barlow font OFL (font not included here). |

Also referenced, never included or modified by MDeck tooling:
Sq00ky NBT-AAD Android Auto (PolyForm Noncommercial; installed and
updated via NBTApps, detection-only coexistence), BMW/QNX framework
libraries (proprietary, never redistributed), and BMW workshop/DTC
texts (proprietary, never included; fault descriptions must be
generated by each user from their own licensed sources).

Conditional / personal-only items (excluded from this public export):
GPL AirPlay receiver, tune-vendor binaries and logos, MCodes
embedded BMW DTC titles, carved third-party payloads, and any
bundle built from them. This repository contains no instructions
for redistributing those items.

MDeck Suite's own original code and docs are MIT-licensed
(see LICENSE in this repository); that grant covers MDeck's
own material only, not the upstream/conditional/personal-only
items above, which are excluded from this export.
"""

LICENSE_TEXT = 'MIT License\n\nCopyright (c) 2026 Moe Ali\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the "Software"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n'


NATIVE_STATUS = """# MDeck native apps — status 2026-12-19

Native NBTFoundry SDK apps (1440x540, bridge 1.20, 30 fps cap,
heartbeat before render) developed alongside this suite. Source
lives in each app's own repository; this repo carries status/docs.

| App | Catalogue beta | Current source | Notes |
| --- | --- | --- | --- |
| MDeck Gauges | 0.8.14 | 0.8.16 | Twin/single-DME dials, banks never averaged. Crash fix car-tested; 0.8.16 SaveWriter saves off main thread, car test pending, catalogue pin after car test. |
| MDeck Shift | 0.3.9 | 0.3.12 | SHIFT/LAUNCH/WARM-UP, car-data RPM primary, diag fallback. Crash fix car-tested; newer builds car test pending. |
| MDeck Engine Codes | 0.6.4 | 0.6.5 | Bridge-only 12 ECUs, fail-closed parked clear, Service beta read-only, no bundled fault catalogue. 0.6.5 car test pending. |
| MDeck MStrobe | — | 0.4.7 | Personal only, not in the catalogue. Sanitized source in its own repo; no personal logo/keys. |
| MDeck MRadar | — | personal | Personal only, not published here. |

Catalogue: Gauges 0.8.14, Shift 0.3.9 and Engine Codes 0.6.4 were
merged and released as beta (0.x) catalogue builds on 2026-12-19
(NBTFoundry/community-apps PR #24). Newer source versions above are
not catalogue builds until car-tested and submitted.

Manager contributions: diag tunnel 16 -> 64 bytes approved
(NBTFoundry/manager PR #11), awaiting a car log of a 28-byte
lighting routine via a maintainer test kit before stable release;
phone connection-mode setting (Automatic/Wi-Fi only/USB only/Off)
open as PR #16.

Excluded from every public repo: VIN/personal data, personal logo
artwork, fault catalogue, private head-unit framework libraries,
signing keys, CAFD/PSdZData and third-party payloads.
"""

README_BANNER = """# MDeck Suite

> **2026-12-19 update:** native NBTFoundry SDK apps are now the
> active line — Gauges/Shift/Engine Codes are catalogue beta
> releases, MStrobe/MRadar stay personal. See
> `docs/native-apps.md` for current versions and status. The
> Phase 19 suite material below is the historical design/framework
> record.

"""

CHANGELOG_ENTRY = """# Changelog

## 2026-12-19 — native apps status
- Gauges 0.8.14 / Shift 0.3.9 / Engine Codes 0.6.4 merged and
  released as NBTFoundry catalogue beta builds (PR #24).
- Current source: Gauges 0.8.16, Shift 0.3.12, Engine Codes 0.6.5,
  MStrobe 0.4.7 (personal, not catalogue); car tests pending for
  the newer builds, catalogue pins update after car test.
- Manager diag-tunnel PR #11 approved, car log pending test kit;
  connection-mode PR #16 open.
- Added docs/native-apps.md. Sanitized export re-audited
  (no VIN/logo/catalogue/private libs/keys).

"""

# RB19-01: audit patterns + the exact labelled false
# positives.  Patterns/tokens are split-concatenated so
# this script does not match itself (see SANITIZE note).
AUDIT_PATTERNS = {
    "VIN-like (17 char)": r"\b[A-HJ-NPR-Z0-9]{17}\b",
    "email": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "phone": r"\b\d{3}[- ]\d{3}[- ]\d{4}\b",
    "Drive link": r"drive\.google|docs\.google",
    "home path": r"/home/[a-z]+",
    "private key": r"BEGIN (?:RSA |EC |OPENSSH )?PRIVATE "
                   r"KEY|sec_" r"security",
    "hero artwork": r"PNG" r"Wing|hero-" r"src|hero-" r"art|"
                    r"HERO-" r"LICENCE",
    # Direct hero source URL (not prose mentions of the
    # site/pattern name, which are the labelled false
    # positive above): a URL or free-png-<id> source slug.
    "hero source URL": r"https?://\S*png" r"wing|"
                       r"png" r"wing\.com/\S+|"
                       r"free-" r"png-[a-z0-9]+",
    "maintainer name/handle":
        r"\bMo" r"e\b|moha" r"maddude|Kai" r"zen",
}
# The only hits allowed to pass, by exact matched value
# (and, for the maintainer name, exact file): everything
# else refuses.  Hero-artwork word mentions are prose
# stating the exclusion; a direct source URL is the
# separate zero-tolerance pattern above.
_AUDIT_ALLOWED_VALUES = {
    "VIN-like (17 char)": {"WBS" + "0" * 14},
    "email": {"getpeername@libsocket" ".so.2"},
    "hero artwork": {"PNG" "Wing", "hero-" "src",
                     "hero-" "art", "HERO-" "LICENCE"},
}


def unexpected_audit_hits(audit):
    """[(label, relpath)] audit hits outside the labelled
    false positives (RB19-01).  Matched values are not
    returned, so a refusal message never re-prints the
    leaked VIN/phone/email it caught."""
    unexpected = []
    for label, hits in audit.items():
        for rel, match in hits:
            if match in _AUDIT_ALLOWED_VALUES.get(label, ()):
                continue
            if label == "maintainer name/handle" \
                    and match == "Mo" "e" \
                    and rel in ("LICENSE", "prepare.py"):
                # Intentional MIT copyright name, exactly
                # those two files; the handle/employer
                # spellings are allowed nowhere.
                continue
            unexpected.append((label, rel))
    return unexpected


def included(rel):
    if rel in EXCLUDED_DOCS or rel in EXCLUDED_TESTS \
            or rel in EXCLUDED_FILES:
        return False
    if any(fnmatch.fnmatchcase(rel, pat)
           for pat in EXCLUDED_DOC_PATTERNS):
        return False
    if any(rel.startswith(d) for d in EXCLUDED_DIRS):
        return False
    if "__pycache__" in rel.split("/"):
        return False
    if not any(rel == t or rel.startswith(t) for t in INCLUDE_TOP):
        return False
    name = os.path.basename(rel)
    return os.path.splitext(name)[1].lower() in TEXT_EXT or name in TEXT_NAMES


def sanitize(text):
    for pat, repl in SANITIZE:
        text = re.sub(pat, repl, text)
    return text


def main():
    # RB19-01: canonical pins are verified BEFORE the
    # previous prepared tree is deleted, so a stale-pin
    # refusal leaves it untouched.
    bundles = canonical_bundles()
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    copied, excluded = [], []
    for dp, dn, fn in os.walk(SRC):
        dn.sort()
        for f in sorted(fn):
            src = os.path.join(dp, f)
            rel = os.path.relpath(src, SRC)
            if not included(rel):
                excluded.append(rel)
                continue
            try:
                text = open(src, encoding="utf-8").read()
            except (UnicodeDecodeError, OSError):
                excluded.append(rel + " (non-UTF8)")
                continue
            dst = os.path.join(OUT, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(sanitize(text))
            copied.append(rel)

    # Generated files.  LICENSE is generated here (MIT, chosen
    # by the maintainer 2026-12-14) so rerunning prepare.py,
    # which rebuilds OUT from scratch, cannot delete it.
    with open(os.path.join(OUT, "LICENSE"), "w") as fh:
        fh.write(LICENSE_TEXT)
    with open(os.path.join(OUT, "THIRD-PARTY-NOTICES.md"), "w") as fh:
        fh.write(THIRD_PARTY)
    os.makedirs(os.path.join(OUT, "docs"), exist_ok=True)
    with open(os.path.join(OUT, "docs/native-apps.md"), "w") as fh:
        fh.write(NATIVE_STATUS)
    # Current-status banner/entry on the historical README/CHANGELOG
    for rel, prefix in (("README.md", README_BANNER),
                        ("CHANGELOG.md", CHANGELOG_ENTRY)):
        path = os.path.join(OUT, rel)
        body = open(path, encoding="utf-8").read()
        if rel == "README.md" and body.startswith("# MDeck Suite"):
            body = body.split("\n", 1)[1].lstrip("\n")
        if rel == "CHANGELOG.md" and body.startswith("# Changelog"):
            body = body.split("\n", 1)[1].lstrip("\n")
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(prefix + body)
    shutil.copyfile(SELF, os.path.join(OUT, "prepare.py"))
    copied += ["LICENSE", "THIRD-PARTY-NOTICES.md",
               "prepare.py", "EXPORT.md", "docs/native-apps.md"]

    total = sum(os.path.getsize(os.path.join(OUT, r)) for r in copied
                if r != "EXPORT.md")
    by_top = {}
    for r in copied:
        by_top[r.split("/")[0]] = by_top.get(r.split("/")[0], 0) + 1

    # Audit the export tree, including prepare.py itself
    # (B13-4: its sanitize tokens are split-concatenated, so
    # only the intentional MIT copyright name should hit).
    # EXPORT.md is excluded: it is generated from this audit
    # and lists the hits, so auditing it is self-referential.
    audit = {}
    for label, pat in AUDIT_PATTERNS.items():
        hits = []
        for r in copied:
            if r == "EXPORT.md":
                continue
            t = open(os.path.join(OUT, r), encoding="utf-8").read()
            for m in re.findall(pat, t):
                hits.append((r, m))
        audit[label] = hits

    # RB19-01 fail-closed: any hit outside the exact
    # labelled false positives, or a snapshot limit breach,
    # refuses -- non-zero, no EXPORT.md success text, and
    # the generated tree is removed so the leaked snapshot
    # cannot be pushed by mistake.  (Before this, hits were
    # only recorded in EXPORT.md and main returned 0.)
    unexpected = unexpected_audit_hits(audit)
    over_limit = len(copied) > 2000 or total > 16 * 1048576
    if unexpected or over_limit:
        if over_limit:
            print("REFUSED: export over snapshot limits "
                  "(%d files, %d bytes excl. EXPORT.md; "
                  "limits 2000 / 16 MiB); prepared tree "
                  "removed, nothing to push"
                  % (len(copied), total), file=sys.stderr)
        for label, rel in unexpected:
            print("REFUSED: export audit hit outside the "
                  "labelled false positives: %s in %s; "
                  "prepared tree removed, nothing to push "
                  "(fix/exclude the source, or label the "
                  "false positive exactly in prepare.py "
                  "after review)" % (label, rel),
                  file=sys.stderr)
        shutil.rmtree(OUT)
        return 1

    lines = [
        "# Export notes — MDeck Suite (public-safe snapshot)",
        "",
        "Generated by `prepare.py` from the private working tree.",
        "Text/code/docs/design-source only (snapshot push is UTF-8",
        "only, max 2000 files / 16 MiB). No binaries or PNGs.",
        "",
        f"- Files: {len(copied)} (limit 2000)",
        f"- Size: {total} bytes excl. this file "
        f"({total/1048576:.2f} MiB, limit 16 MiB)",
        "- By top level: " + ", ".join(
            f"{k} {v}" for k, v in sorted(by_top.items())),
        "",
        "## Canonical installable bundles (excluded, hashes only)",
        "",
        "Built privately from upstream payloads; **not** in this repo.",
        "Slim is conditional (see THIRD-PARTY-NOTICES.md); full is",
        "personal-only, do not redistribute.",
        "",
    ]
    for name, size, sha in bundles:
        lines.append(f"- `{name}` — {size} bytes — sha256 `{sha}`")
    lines += [
        "",
        "## Excluded categories",
        "",
        "- `inputs/` — uploaded third-party installers and extractions",
        "- `repos/` — upstream clones (CalgonDD, iDriveDeck, OwlDrive)",
        "- `framework/installable-routes/`, `framework/installable/` —",
        "  bundle builders/installers for gated third-party payloads,",
        "  incl. dist bundles, assets and their tests",
        "- `framework/installer-exe/` — Windows installer work,",
        "  not cleared for public export (Phase 13 audit B13-5).",
        "  `docs/installer-exe-research.md` is included on",
        "  purpose: research notes only, no installer-exe code",
        "  or binaries (Phase 14 audit B14-4 split confirmed)",
        "- All binaries: .zip/.so/.exe/.pak/.o/.pyc, native out-host",
        "- All PNGs: design screens/states/rounds/gallery/hero,",
        "  payload previews (UTF-8 snapshot limit; regenerate from",
        "  `design/src/`)",
        "- Borderline docs (gated-contents detail / gated-bundle",
        "  construction / personal delivery note):",
    ]
    lines += [f"  - `{d}`" for d in sorted(EXCLUDED_DOCS)]
    lines += [f"  - `{d}` (pattern)"
              for d in EXCLUDED_DOC_PATTERNS]
    lines += ["- Tests loading excluded builder code:"]
    lines += [f"  - `{d}`" for d in sorted(EXCLUDED_TESTS)]
    lines += [
        "",
        "## Sanitization",
        "",
        "Maintainer first name/GitHub handle, employer name, home",
        "paths and a fake sequential test VIN replaced -- except",
        "the intentional MIT copyright name, which remains in",
        "`LICENSE` and in `prepare.py`'s generated `LICENSE_TEXT`;",
        "the maintainer-name audit hits below are exactly those,",
        "not leaks. Source audit",
        "found no real VIN, phone, email, Drive links/IDs, secrets",
        "or keys. BMW proprietary data (PSdZData/CAFD/DTC texts,",
        "framework libs) was never in the working tree export set.",
        "",
        "## Audit of this export",
        "",
        "Hit counts below exclude EXPORT.md itself (it is",
        "generated from this audit and quotes the hits, so",
        "auditing it would be self-referential; B15-02).",
        "The audit is fail-closed (RB19-01): prepare.py",
        "refuses (non-zero, tree removed) on any hit outside",
        "the labelled false positives below, so this file",
        "existing at all means no unexpected hit was found.",
        "",
    ]
    # B14-4: label known false positives on the audit line
    # itself, not only in the paragraph below, so a hit count
    # never reads as an unexamined finding.
    known_fp = {
        "VIN-like (17 char)": "known false positive: the "
            "sanitized fake VIN only",
        "email": "known false positive: QNX symbol name, not "
            "an email address",
        "hero artwork": "known false positive: prose mentions "
            "stating the exclusion; no artwork files included",
        "maintainer name/handle": "intentional: MIT copyright "
            "name in LICENSE + prepare.py LICENSE_TEXT only",
    }
    for label, hits in audit.items():
        if hits:
            uniq = sorted({m for _, m in hits})
            note = (" (" + known_fp[label] + ")"
                    if label in known_fp else "")
            lines.append(f"- {label}: {len(hits)} hit(s) "
                         f"(excl. EXPORT.md itself) {uniq} "
                         f"in {sorted({r for r, _ in hits})}"
                         + note)
        else:
            lines.append(f"- {label}: clean "
                         f"(excl. EXPORT.md itself)")
    lines += [
        "",
        "Known false positives are labelled on each audit line",
        "above. `getpeername@libsocket" ".so.2` is a QNX symbol",
        "name, not an email address. Audit patterns in",
        "prepare.py are split-concatenated so it does not match",
        "itself; its only maintainer-name hit is the intentional",
        "MIT copyright name in LICENSE_TEXT. Hash strings are",
        "not Drive IDs. Licence/attribution: THIRD-PARTY-NOTICES.md;",
        "MDeck's own material is MIT-licensed (LICENSE, generated",
        "by prepare.py so a rerun cannot delete it).",
        "",
    ]
    with open(os.path.join(OUT, "EXPORT.md"), "w") as fh:
        fh.write("\n".join(lines))

    print(f"copied {len(copied)} files, {total} bytes excl EXPORT.md")
    print("by top:", by_top)
    for label, hits in audit.items():
        print(label, len(hits), sorted({m for _, m in hits})[:5])
    return 0


if __name__ == "__main__":
    sys.exit(main())
