"""Release packaging rehearsal (phase 5): reproducible, licence-clean.

Builds a versioned host-rehearsal bundle (zip) from the payload policy
-- placeholders/notices + writeops manifest only, because payload
classes are A=0 B=12 C=1 D=0 E=2 (273 Updates + 274 launcher
reserved/ABSENT): no QNX binary exists to ship yet; write sequences
(except 273 ABSENT) are built+mock-tested host-side. The
builder therefore REFUSES binary payloads outright (.so, *-qnx,
packages/*.zip, AirPlay receiver, NBT-AAD anything) rather than
trusting callers, and verify_bundle re-checks a built zip for the
same exclusions plus hash-manifest integrity.

Reproducibility: sorted entries, fixed 1980-01-01 timestamps, fixed
external attrs, no extra fields, deterministic JSON. Building twice
from the same inputs yields byte-identical zips (proven in tests).

Integrity chain (cycle 2, manifest format 2): every file entry carries
a sha256 hash-chain link over the previous link + name/size/file-hash/
connector/staging-class, seeded from version+pins+policy+class counts,
ending in ``chain_root``. Mutating any file, entry, order or metadata
without recomputing the whole chain fails verification. UNSIGNED,
honestly: there is no signing key and none is invented -- anyone can
rebuild a self-consistent bundle, so the chain proves internal
consistency/tamper-evidence against the manifest, NOT authenticity.
Authenticity needs the bundle sha256 (or chain_root) compared through
a trusted out-of-band channel; a forged ``signed: true`` is refused.
Licences preserved: MIT notices for all three cores with pins,
GPL AirPlay separate/excluded notice, PolyForm NBT-AAD foreign
(via NBTApps, detection-only) excluded notice, iDriveDeck rebuild-from-source note. No BMW/QNX proprietary
library, data or text is included.
"""
import hashlib
import io
import json
import os
import re
import struct
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mdeck import installer, payload, writeops  # noqa: E402
from mdeck.installer import Refusal  # noqa: E402

PINS = {"CalgonDD/Custom-ID6-Apps": "v1.8.9 (e1c34a20)",
        "inotbarnacle/iDriveDeck": "9c947a55 (post-v0.7.20 main)",
        "mygse/dds-owldrive-mg1": "v2.34 (13c2ecd)"}
# Phase 12: A=0 B=12 C=1 D=0 E=2.  273 Updates is ABSENT from the
# canonical bundles (reserved, unsigned, anti-downgrade unwired;
# mdeck/writeops.py FEATURES tier ABSENT, docs/signed-updates.md
# design only) and 274 launcher is reserved/no-payload: both E.
# The host rehearsal placeholder folder for 273 is allocation/
# rollback rehearsal only, not a shipped Updates app.
STAGING_CLASS = {**{c: "B" for c in range(260, 271)},
                 271: "C", 272: "B", 273: "E", 274: "E"}
MANIFEST_NAME = "bundle-manifest.json"
NOTICE_NAME = "NOTICE.txt"
RESERVED_NAMES = {MANIFEST_NAME, NOTICE_NAME,
                  "README-RELEASE.txt", "writeops-manifest.txt"}

# Version history: 6.0.0 phase-6 rehearsal, 7.0.0-rc1 phase-7 RC
# (historical, RELEASE-RC.md), 9.0.0-rc1 Phase 9: write-capable
# payload sequences built+mock-tested and staged (writeops manifest
# in-bundle), installer GUI shell, pipeline rehearsal.  Major bump
# 7->9 because Phase 8 was hardening-only (no bundle) and Phase 9
# changes payload content/policy.  10.0.0-rc1 Phase 10: audit-D
# logic fixes changed the writeops manifest text.  12.0.0-rc1
# Phase 12: Fix3 writeops manifest (15 features, 273 ABSENT,
# simulate_all 48 checks) + staging class 273 B->E changed the
# bundle bytes, so the version bumps with them -- never reuse
# 7.0.0-rc1, 9.0.0-rc1 or 10.0.0-rc1 for new content.
# 12.0.1-rc1 Phase 12 FINAL INTEGRATION2: Fix2 F90 logic
# (FLM01 car-proven map baked, R1-R8) changed the writeops
# manifest bytes, so 12.0.0-rc1 is likewise never reused.
# 13.0.0-rc1 Phase 13 INTEGRATION: audit-D tier wording
# (17-entry writeops manifest, placeholder tiers) changed
# writeops-manifest bytes, so 12.0.1-rc1 is never reused.
# 14.0.0-rc1 Phase 14 INTEGRATION: Fix1 logic (manifest
# phase 14) changed writeops-manifest bytes, so 13.0.0-rc1
# is never reused (Fix1 hash cd4c02ba... was the unbumped
# 13.0.0-rc1 name; the bumped bundle is repinned in tests).
# 15.0.0-rc1 Phase 15 INTEGRATION: Team 1 logic (manifest
# phase 15) changed writeops-manifest bytes, so 14.0.0-rc1
# is never reused (unbumped hash 04f37f3b... under the
# 14.0.0-rc1 name at integration; bumped bundle repinned
# in tests).
# 17.0.0-rc1 Phase 17 INTEGRATION: Fix3 logic (manifest
# phase 17) changed writeops-manifest bytes, so 15.0.0-rc1
# is never reused (16.0.0 skipped: no Phase 16 writeops
# change; bumped bundle repinned in tests).
# 17.0.1-rc1 Phase 17 re-audit fix: RD17-01 verify-pending
# restore gate changed the xDrive handback manifest text,
# so 17.0.0-rc1 is likewise never reused for new bytes.
# 18.0.0-rc1 Phase 18 INTEGRATION: Team 1 logic (manifest
# phase 18) changed writeops-manifest bytes, so 17.0.1-rc1
# is never reused.
# 19.0.0-rc1 Phase 19 INTEGRATION: Team 1/Fix3 logic
# (manifest phase 19) changed writeops-manifest bytes, so
# 18.0.0-rc1 is never reused.
# 19.0.1-rc1 Phase 19 FINAL integration: Fix2-cycle
# RCD19-04/05 logic fixes (workers.release_condition
# forged-step crash, StrobeGate clock domain) changed
# host logic semantics, so 19.0.0-rc1 is never reused for
# the final bytes (patch bump; manifest phase stays 19).
# -rc1 load-bearing: no QNX binary exists (A=0), bundle
# UNSIGNED, nothing installs on a car, never present as
# final 19.0.1.
RC_VERSION = "19.0.1-rc1"

# Licence bundle (phase 7): full MIT texts for the three cores at
# their pinned copyright lines, the Barlow OFL 1.1 text (font itself
# is NOT included -- no font file ships in this bundle; the notice is
# retained because the full-screen design derives from Barlow
# Condensed bitmap work upstream), and excluded-component notices for
# the GPL AirPlay receiver and PolyForm NBT-AAD (notice-only: neither
# component, nor any of its code, is in the bundle). Texts are the
# upstream licence files verbatim for MIT/OFL.
_MIT_CALGONDD = 'MIT License\n\nCopyright (c) 2026 CalgonDD\nCopyright (c) 2026 ID6 Apps contributors (iDriveDeck, https://github.com/inotbarnacle/iDriveDeck)\nCopyright (c) 2026 cauliflowermossgrape\nCopyright (c) 2026 小白151 (GitHub: JackieZ123430), Chinese translation\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the "Software"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n'
_MIT_IDRIVEDECK = 'MIT License\n\nCopyright (c) 2026 ID6 Apps contributors\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the "Software"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n'
_MIT_OWLDRIVE = 'MIT License\n\nCopyright (c) 2026 DDS Performance (ddsperf.com)\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software and associated documentation files (the "Software"), to deal\nin the Software without restriction, including without limitation the rights\nto use, copy, modify, merge, publish, distribute, sublicense, and/or sell\ncopies of the Software, and to permit persons to whom the Software is\nfurnished to do so, subject to the following conditions:\n\nThe above copyright notice and this permission notice shall be included in all\ncopies or substantial portions of the Software.\n\nTHE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR\nIMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,\nFITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE\nAUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER\nLIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,\nOUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE\nSOFTWARE.\n'
_OFL_BARLOW = 'Copyright 2017 The Barlow Project Authors (https://github.com/jpt/barlow)\n\nThis Font Software is licensed under the SIL Open Font License, Version 1.1.\nThis license is copied below, and is also available with a FAQ at:\nhttp://scripts.sil.org/OFL\n\n\n-----------------------------------------------------------\nSIL OPEN FONT LICENSE Version 1.1 - 26 February 2007\n-----------------------------------------------------------\n\nPREAMBLE\nThe goals of the Open Font License (OFL) are to stimulate worldwide\ndevelopment of collaborative font projects, to support the font creation\nefforts of academic and linguistic communities, and to provide a free and\nopen framework in which fonts may be shared and improved in partnership\nwith others.\n\nThe OFL allows the licensed fonts to be used, studied, modified and\nredistributed freely as long as they are not sold by themselves. The\nfonts, including any derivative works, can be bundled, embedded,\nredistributed and/or sold with any software provided that any reserved\nnames are not used by derivative works. The fonts and derivatives,\nhowever, cannot be released under any other type of license. The\nrequirement for fonts to remain under this license does not apply\nto any document created using the fonts or their derivatives.\n\nDEFINITIONS\n"Font Software" refers to the set of files released by the Copyright\nHolder(s) under this license and clearly marked as such. This may\ninclude source files, build scripts and documentation.\n\n"Reserved Font Name" refers to any names specified as such after the\ncopyright statement(s).\n\n"Original Version" refers to the collection of Font Software components as\ndistributed by the Copyright Holder(s).\n\n"Modified Version" refers to any derivative made by adding to, deleting,\nor substituting -- in part or in whole -- any of the components of the\nOriginal Version, by changing formats or by porting the Font Software to a\nnew environment.\n\n"Author" refers to any designer, engineer, programmer, technical\nwriter or other person who contributed to the Font Software.\n\nPERMISSION & CONDITIONS\nPermission is hereby granted, free of charge, to any person obtaining\na copy of the Font Software, to use, study, copy, merge, embed, modify,\nredistribute, and sell modified and unmodified copies of the Font\nSoftware, subject to the following conditions:\n\n1) Neither the Font Software nor any of its individual components,\nin Original or Modified Versions, may be sold by itself.\n\n2) Original or Modified Versions of the Font Software may be bundled,\nredistributed and/or sold with any software, provided that each copy\ncontains the above copyright notice and this license. These can be\nincluded either as stand-alone text files, human-readable headers or\nin the appropriate machine-readable metadata fields within text or\nbinary files as long as those fields can be easily viewed by the user.\n\n3) No Modified Version of the Font Software may use the Reserved Font\nName(s) unless explicit written permission is granted by the corresponding\nCopyright Holder. This restriction only applies to the primary font name as\npresented to the users.\n\n4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font\nSoftware shall not be used to promote, endorse or advertise any\nModified Version, except to acknowledge the contribution(s) of the\nCopyright Holder(s) and the Author(s) or with their explicit written\npermission.\n\n5) The Font Software, modified or unmodified, in part or in whole,\nmust be distributed entirely under this license, and must not be\ndistributed under any other license. The requirement for fonts to\nremain under this license does not apply to any document created\nusing the Font Software.\n\nTERMINATION\nThis license becomes null and void if any of the above conditions are\nnot met.\n\nDISCLAIMER\nTHE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,\nEXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF\nMERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT\nOF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE\nCOPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,\nINCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL\nDAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING\nFROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM\nOTHER DEALINGS IN THE FONT SOFTWARE.\n'
_GPL_EXCLUDED_NOTICE = (
    "AirPlay receiver (connector 271 MDeckAirplay): EXCLUDED.\n"
    "The receiver is a separate GPL-3.0 program (UxPlay-derived;\n"
    "CalgonDD third-party/AirPlay-receiver-source.zip at the pinned\n"
    "revision). No GPL code, binary or source is included in this\n"
    "bundle; the MDeckAirplay folder is a connector reservation\n"
    "(manifest + DescFile + NOTICE-GPL.txt) only. If the receiver\n"
    "ever ships, it ships as a separate program with its\n"
    "corresponding source and the GPL-3.0 / LGPL-2.1 (libplist) /\n"
    "OpenSSL / llhttp notices, never linked into or bundled as an\n"
    "MDeck payload. Dropping connector 271 removes GPL from the\n"
    "suite entirely.\n")
_POLYFORM_EXCLUDED_NOTICE = (
    "NBT-AAD Android Auto via NBTApps: EXCLUDED, foreign,\n"
    "detection-only, untouched.\n"
    "Required Notice: Copyright (c) 2026 nanaisu - NBT-AAD\n"
    "(https://github.com/Sq00ky/Supra-iDrive6-Android-Auto)\n"
    "NBT-AAD is PolyForm Noncommercial 1.0.0. No NBT-AAD code,\n"
    "binary or asset is included in this bundle; MDeck never\n"
    "installs/updates/removes/renumbers it and the installer\n"
    "never touches it; coexistence is detection-only, HSFZ-only\n"
    "diagnostics, no second Android Auto path, no HUD/cluster\n"
    "senders, folder byte-identical through install/rollback.\n"
    "Personal use only; never commercialise.\n")
LICENCE_FILES = {
    "licenses/MIT-CalgonDD.txt": _MIT_CALGONDD.encode(),
    "licenses/MIT-iDriveDeck.txt": _MIT_IDRIVEDECK.encode(),
    "licenses/MIT-OwlDrive.txt": _MIT_OWLDRIVE.encode(),
    "licenses/OFL-Barlow.txt": _OFL_BARLOW.encode(),
    "licenses/NOTICE-GPL-AirPlay-excluded.txt":
        _GPL_EXCLUDED_NOTICE.encode(),
    "licenses/NOTICE-PolyForm-excluded.txt":
        _POLYFORM_EXCLUDED_NOTICE.encode(),
}

_FORBIDDEN_SUBSTRINGS = ("nbt-aad", "nbtaad", "airplay-receiver",
                         "packages/", "libappframework",
                         "libcoreframework", "libscreen", "psdzdata",
                         "cafd", ".sgbd")
_FORBIDDEN_SUFFIXES = (".so", ".zip", ".exe", ".dll", "-qnx")
_VERSION_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+"
                         r"(-[0-9A-Za-z.-]+)?$")
# QA p5: name checks alone let a renamed ELF/GPL binary in as
# tools/helper.txt (build + verify both passed). Content-sniff
# non-canonical entries; canonical entries are byte-exact already.
_BINARY_MAGIC = (b"\x7fELF", b"MZ", b"#!", b"PK\x03\x04",
                 b"\x1f\x8b", b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe",
                 b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe",
                 b"\xca\xfe\xba\xbe")
_MAX_ENTRY_BYTES = 64 * 1024 * 1024  # zip-bomb cap per entry
# Phase 6: per-entry cap alone allowed 1000 x 64 MiB entries
# (contents dict = unbounded allocation on verify).
_MAX_TOTAL_BYTES = 256 * 1024 * 1024
_MAX_ENTRIES = 10000

def _check_content(name, data):
    # Phase 6: BOM/whitespace-prefixed shebang and junk-prefixed
    # (self-extracting) zip slipped the prefix sniff. Strip a BOM /
    # leading whitespace for the magic check, and refuse zip local
    # -header / end-of-central-directory signatures anywhere: a
    # text notice has no business embedding an archive.
    body = data
    if body.startswith(b"\xef\xbb\xbf"):
        body = body[3:]
    body = body.lstrip(b" \t\r\n")
    if any(body.startswith(m) for m in _BINARY_MAGIC) \
            or b"PK\x03\x04" in data or b"PK\x05\x06" in data \
            or b"\x7fELF" in data[:4096]:
        raise Refusal(f"bundle entry {name!r} content is a binary/"
                      "archive/script payload (renamed?); refusing")


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def notice_bundle(version):
    """Deterministic NOTICE text generated from policy + pins."""
    lines = [
        f"MDeck Suite {version} -- host rehearsal bundle NOTICE",
        "=" * 60,
        "",
        "This bundle contains generated manifests, descriptors and",
        "notices only. It contains NO QNX plugin/worker binary (none",
        "has been built; payload classes A=0 B=12 C=1 D=0 E=2), NO BMW or",
        "QNX proprietary library/data/text, and nothing that installs",
        "on a car. --apply does not exist.",
        "",
        "MIT-licensed upstream cores this design derives from",
        "(copyright/licence notices preserved; full licence texts",
        "ship with the source repositories at the pinned revisions):",
    ]
    for repo, pin in PINS.items():
        lines.append(f"  - {repo} @ {pin} -- MIT")
    lines += [
        "    CalgonDD: MIT, Copyright (c) 2026 CalgonDD and ID6 Apps",
        "    contributors. iDriveDeck: MIT in source/LICENSE only,",
        "    Copyright (c) 2026 ID6 Apps contributors -- REBUILD FROM",
        "    SOURCE; upstream packages/*.zip must never be",
        "    redistributed and none is included here. OwlDrive: MIT,",
        "    Copyright (c) 2026 DDS Performance, with ID6 Apps",
        "    attribution (THIRD-PARTY-NOTICES.md upstream).",
        "",
        "Excluded components (NOT in this bundle):",
        "  - AirPlay receiver (connector 271): separate GPL-3.0",
        "    program, excluded. The MDeckAirplay folder is",
        "    notice-only (connector reservation). If it ever ships,",
        "    it ships separately with its corresponding source.",
        "  - NBT-AAD Android Auto via NBTApps: PolyForm",
        "    Noncommercial, foreign, detection-only; never",
        "    installed/updated/removed/renumbered, staged, touched",
        "    or redistributed by MDeck; HSFZ-only diagnostics, no",
        "    second Android Auto path, no HUD/cluster sender.",
        "  - Tune slot (272) placeholder is staged in this host",
        "    rehearsal: tune sequence built+mock-tested, vendor",
        "    wire bytes are profile data at identification.",
        "  - Updates (273) is ABSENT from the canonical bundles",
        "    (reserved, bundles unsigned, anti-downgrade unwired);",
        "    its folder here is a rehearsal placeholder only, not",
        "    a shipped Updates app; no unsigned update path exists.",
        "  - Barlow Condensed font: Copyright 2017 The Barlow",
        "    Project Authors, SIL Open Font License 1.1. No font",
        "    file ships in this bundle; the OFL text is retained in",
        "    licenses/OFL-Barlow.txt because the full-screen design",
        "    derives from upstream Barlow bitmap work.",
        "  - Go/x-crypto/x-sys notices apply only if a Go installer",
        "    ships; no Go binary ships here.",
        "",
        "Licence bundle (licenses/ in this zip): full MIT texts for",
        "CalgonDD, iDriveDeck and OwlDrive at their pinned copyright",
        "lines, Barlow OFL 1.1 text, and excluded-component notices",
        "for the GPL AirPlay receiver and PolyForm NBT-AAD",
        "(notice-only; neither component is included).",
        "",
        "Integrity: UNSIGNED sha256 hash-chain (manifest format 2).",
        "The chain detects tampering against the manifest; it does",
        "NOT prove authenticity (no signing key exists). Compare the",
        "bundle sha256 / chain_root out-of-band before trusting it.",
        "",
        "Per-connector payload policy:",
    ]
    for e in payload.payload_policy():
        conn = e["connector"]
        cls = STAGING_CLASS.get(conn, "D") if conn else "D"
        lines.append(f"  {str(conn):<6} {e['name']:<15} class {cls} "
                     f"{e['kind']:<18} {e['licence']} "
                     f"staged={e['staged']}")
    lines.append("  274    (reserved)      class E reserved/no payload")
    return ("\n".join(lines) + "\n").encode()


def _check_arcname(name):
    if not isinstance(name, str) or not name or name.startswith("/") \
            or "\\" in name or ":" in name or "\x00" in name:
        raise Refusal(f"bundle entry name {name!r} refused")
    parts = name.split("/")
    if any(p in ("", ".", "..") for p in parts):
        raise Refusal(f"bundle entry name {name!r} not normalised / "
                      "traverses")
    low = name.lower()
    if any(s in low for s in _FORBIDDEN_SUBSTRINGS) \
            or low.endswith(_FORBIDDEN_SUFFIXES):
        raise Refusal(f"bundle entry {name!r} is an excluded payload "
                      "(GPL/PolyForm/binary/framework); refusing")
    if name in RESERVED_NAMES:
        raise Refusal(f"bundle entry {name!r} is builder-reserved")
    return name


def _check_extra_name(name):
    """QA p5c2: extra files are documentation only. tools/evil.py,
    nbt_aad.txt and airplay/evil.txt previously built and verified
    clean (name rules only knew nbt-aad/airplay-receiver). Extra
    entries must be .txt/.md and must not name an excluded
    component; canonical licence/app names are builder-generated
    and never pass through here."""
    low = name.lower()
    if not low.endswith((".txt", ".md")):
        raise Refusal(f"extra bundle entry {name!r} is not a "
                      ".txt/.md document; code/payload extras refused")
    if any(s in low for s in ("nbt", "aad", "airplay", "polyform",
                              "gpl", "receiver")):
        raise Refusal(f"extra bundle entry {name!r} names an "
                      "excluded component (GPL/PolyForm); refusing")


def bundle_files(version, extra_files=None):
    """{arcname: bytes} for the whole bundle except the hash manifest
    (added by build_bundle). extra_files are validated like any other
    entry: no binaries, no excluded payloads, no traversal."""
    if not isinstance(version, str) or len(version) > 64 \
            or not _VERSION_RE.fullmatch(version):
        raise Refusal(f"bad bundle version {version!r} "
                      "(want MAJOR.MINOR.PATCH[-suffix])")
    files = {NOTICE_NAME: notice_bundle(version),
             "README-RELEASE.txt": (
                 f"MDeck Suite {version} host rehearsal bundle.\n"
                 "Generated manifests/descriptors/notices only; no QNX\n"
                 "binary exists yet (A=0 B=12 C=1 D=0 E=2; 273 ABSENT),\n"
                 "nothing here\n"
                 "installs on a car, --apply does not exist. Verify\n"
                 "with release_core verify before any use. UNSIGNED:\n"
                 "sha256 hash-chain only, no signing key; authenticity\n"
                 "needs an out-of-band bundle sha256 comparison.\n"
                 ).encode()}
    files.update(LICENCE_FILES)
    # Phase 9: write-feature manifest is canonical bundle content
    # (hash-chained, verify-exact), not an optional extra.
    files["writeops-manifest.txt"] = \
        writeops.feature_manifest_text().encode()
    for app in installer.APPS:
        files[f"{app.name}/{app.name}.manifest"] = \
            installer.manifest_xml(app).encode()
        files[f"{app.name}/{app.name}.xml"] = \
            installer.desc_xml(app).encode()
        for rel, data in payload.payload_files(app).items():
            files[f"{app.name}/{rel}"] = data
    if extra_files is not None and not isinstance(extra_files, dict):
        raise Refusal("extra_files must be {arcname: bytes} or None")
    # Phase 6: case-insensitive collisions -- "notice.txt" beside
    # NOTICE.txt, "mdeckgauges/evil" beside MDeckGauges/, and
    # Docs/a + docs/a all extract-collide on case-insensitive
    # filesystems (the Windows installer side) and bypassed the
    # reserved/app-folder checks, which were case-sensitive.
    taken_lower = {n.lower() for n in files}
    app_lower = {n.lower() for n in installer.BY_NAME}
    total = sum(len(d) for d in files.values())
    for name, data in (extra_files or {}).items():
        _check_arcname(name)
        _check_extra_name(name)
        if len(name) > 255:
            raise Refusal(f"bundle entry name too long ({len(name)})")
        if name.split("/", 1)[0].lower() == "licenses":
            raise Refusal(f"bundle entry {name!r} inside licenses/; "
                          "the licence bundle is builder-generated "
                          "and exact (no forged licence text)")
        if name.split("/", 1)[0].lower() in app_lower:
            raise Refusal(f"bundle entry {name!r} inside an app folder; "
                          "payload policy files are exact")
        if name.lower() in taken_lower:
            raise Refusal(f"bundle entry {name!r} duplicates a "
                          "generated file (case-insensitively)")
        taken_lower.add(name.lower())
        if not isinstance(data, (bytes, bytearray)):
            raise Refusal(f"bundle entry {name!r} is not bytes")
        if len(data) > _MAX_ENTRY_BYTES:
            raise Refusal(f"bundle entry {name!r} {len(data)}B over "
                          f"the {_MAX_ENTRY_BYTES}B entry cap "
                          "(build must not emit what verify refuses)")
        total += len(data)
        if total > _MAX_TOTAL_BYTES:
            raise Refusal("bundle total over the "
                          f"{_MAX_TOTAL_BYTES}B cap")
        _check_content(name, bytes(data))
        files[name] = bytes(data)
    return files


CHAIN_ALGORITHM = ("sha256-chain-v2: link=sha256(prev_link_bytes + "
                   "name + size + file_sha256 + connector + "
                   "staging_class); seed binds version/pins/policy/"
                   "class-counts; UNSIGNED, no key")
_MANIFEST_KEYS = {"format", "version", "pins", "staging_classes",
                  "payload_policy", "files", "chain_algorithm",
                  "chain_seed", "chain_root", "signed", "signature"}
_ENTRY_KEYS = {"sha256", "size", "connector", "staging_class", "chain"}


def _chain_seed(version):
    meta = json.dumps({"version": version, "pins": PINS,
                       "staging_classes": {"A": 0, "B": 12, "C": 1,
                                           "D": 0, "E": 2},
                       "payload_policy": payload.payload_policy()},
                      sort_keys=True, separators=(",", ":"))
    return _sha256(b"mdeck-bundle-chain-v2\0" + meta.encode())


def _chain_link(prev_hex, name, size, file_sha, connector, cls):
    h = hashlib.sha256()
    h.update(bytes.fromhex(prev_hex))
    for part in (name, str(size), file_sha, str(connector), str(cls)):
        h.update(b"\0")
        h.update(part.encode())
    return h.hexdigest()


def chain_root_for(version, entries):
    """Recompute (seed, {name: link}, root) from manifest entries.
    Entries need sha256/size/connector/staging_class; order is the
    sorted name order, so reordering/renaming breaks every link."""
    seed = _chain_seed(version)
    prev, links = seed, {}
    for name in sorted(entries):
        meta = entries[name]
        prev = _chain_link(prev, name, meta.get("size"),
                           meta.get("sha256"), meta.get("connector"),
                           meta.get("staging_class"))
        links[name] = prev
    return seed, links, prev


def _manifest(version, files):
    entries = {}
    for name in sorted(files):
        app = name.split("/", 1)[0]
        conn = installer.BY_NAME[app].connector \
            if app in installer.BY_NAME else None
        entries[name] = {
            "sha256": _sha256(files[name]), "size": len(files[name]),
            "connector": conn,
            "staging_class": STAGING_CLASS.get(conn) if conn else None}
    seed, links, root = chain_root_for(version, entries)
    for name, link in links.items():
        entries[name]["chain"] = link
    return {"format": 2, "version": version, "pins": PINS,
            "staging_classes": {"A": 0, "B": 12, "C": 1, "D": 0,
                                "E": 2},
            "payload_policy": payload.payload_policy(),
            "files": entries, "chain_algorithm": CHAIN_ALGORITHM,
            "chain_seed": seed, "chain_root": root,
            "signed": False, "signature": None}


def _zip_bytes(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=9) as z:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            # Phase 7: ZipFile(compresslevel=9) is ignored by
            # writestr(zinfo) -- entries were really level 6
            # (Z_DEFAULT). Pass it per-entry so the encoding is
            # the stated canonical level 9 verify recomputes.
            z.writestr(info, files[name], compresslevel=9)
    return buf.getvalue()


def build_bundle(version, out_path, extra_files=None):
    """Write the reproducible bundle; returns {path, sha256, size,
    files}. Refuses a symlinked output path; writes atomically."""
    files = bundle_files(version, extra_files)
    manifest = _manifest(version, files)
    files[MANIFEST_NAME] = (json.dumps(manifest, indent=1,
                                       sort_keys=True) + "\n").encode()
    data = _zip_bytes(files)
    if not isinstance(out_path, (str, os.PathLike)):
        raise Refusal(f"bundle output {type(out_path).__name__} "
                      "is not a path")
    out = Path(out_path)
    if out.is_symlink():
        raise Refusal(f"bundle output {out} is a symlink; refusing")
    if out.is_dir():
        raise Refusal(f"bundle output {out} is a directory; refusing")
    if out.parent.is_symlink():
        raise Refusal(f"bundle output parent {out.parent} is a "
                      "symlink; refusing")
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raise Refusal(f"bundle output parent {out.parent}: {e}")
    # QA p5c2: unique temp; never delete a pre-existing .tmp file.
    try:
        fd, tmp_name = tempfile.mkstemp(dir=str(out.parent),
                                        prefix=out.name + ".",
                                        suffix=".tmp")
    except OSError as e:
        raise Refusal(f"bundle output {out}: {e}")
    tmp = Path(tmp_name)
    try:
        try:
            view = memoryview(data)  # QA p5: os.write may write partial
            while view:
                view = view[os.write(fd, view):]
        finally:
            os.close(fd)
        os.replace(tmp, out)
    except OSError as e:
        # Phase 6: a failed build left the .tmp behind and raised
        # raw OSError; clean up and refuse structured.
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise Refusal(f"bundle output {out}: {e}")
    return {"path": str(out), "sha256": _sha256(data), "size": len(data),
            "files": sorted(files), "version": version,
            "chain_root": manifest["chain_root"], "signed": False,
            "signature": None}


def verify_bundle(path):
    """Problems list ([] = intact + licence-clean). Re-derives policy
    and hashes; a rehashed forbidden payload still fails by name/class
    rules, and the NOTICE must be the canonical generated text."""
    if not isinstance(path, (str, os.PathLike)):
        return [f"bundle path {type(path).__name__} is not a path"]
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        return [f"bundle {path} missing or symlink"]
    try:
        z = zipfile.ZipFile(p)
    except (zipfile.BadZipFile, OSError, EOFError, RuntimeError,
            NotImplementedError, zlib.error) as e:
        # Phase 7 fuzz: a mutated central-directory version field
        # raises NotImplementedError ("zip file version 22.5") from
        # the ZipFile constructor, escaping verify as a traceback.
        return [f"bundle unreadable: {e}"]
    problems = []
    # Phase 7 fuzz: single-byte flips in LOCAL headers (version,
    # flags, method, timestamps, CRC/sizes) verified clean because
    # zipfile reads the central directory. Walk the local headers
    # and require the canonical encoding the builder emits, plus a
    # comment-free EOCD ending exactly at EOF: no padding, prefix
    # junk or trailing bytes hide outside the hash manifest.
    try:
        raw = p.read_bytes()
    except OSError as e:
        return [f"bundle unreadable: {e}"]
    if z.comment:
        problems.append("bundle has a zip comment (non-canonical)")
    offset = 0
    for info in z.infolist():
        hdr = raw[offset:offset + 30]
        if len(hdr) < 30 or hdr[:4] != b"PK\x03\x04":
            problems.append(f"{info.filename}: local header missing/"
                            "misaligned (non-canonical zip layout)")
            break
        (_sig, version, flags, method, mtime, mdate, crc, csize,
         usize, nlen, elen) = struct.unpack("<IHHHHHIIIHH", hdr)
        name_bytes = raw[offset + 30:offset + 30 + nlen]
        if (version, flags, method, mtime, mdate) != (20, 0, 8, 0, 33) \
                or crc != info.CRC or csize != info.compress_size \
                or usize != info.file_size or elen != 0 \
                or name_bytes != info.filename.encode() \
                or info.header_offset != offset \
                or info.create_version != 20 \
                or info.extract_version != 20 or info.flag_bits != 0 \
                or info.internal_attr != 0 or info.comment:
            problems.append(f"{info.filename}: non-canonical local/"
                            "central header (tamper?)")
        offset += 30 + nlen + elen + info.compress_size
    else:
        if offset != z.start_dir:
            problems.append("zip local entries do not end where the "
                            "central directory starts (padding/"
                            "prefix junk?)")
    if len(raw) < 22 or raw[-22:-18] != b"PK\x05\x06" \
            or struct.unpack("<H", raw[-2:])[0] != 0:
        problems.append("bundle does not end with a comment-free "
                        "end-of-central-directory (trailing junk?)")
    else:
        # Central directory + EOCD raw fields zipfile ignores
        # (disk numbers, version-made-by high byte, external-attr
        # low bytes, entry counts) and deflate padding bits: a
        # single-byte flip anywhere must fail verification, so
        # require the exact canonical encoding, recompressing each
        # entry at the builder's level 9. (Same-zlib assumption is
        # the reproducibility contract already stated for builds.)
        infos = z.infolist()
        cd = z.start_dir
        for info in infos:
            hdr = raw[cd:cd + 46]
            if len(hdr) < 46 or hdr[:4] != b"PK\x01\x02":
                problems.append("central directory misaligned "
                                "(non-canonical zip layout)")
                break
            fields = struct.unpack("<IHHHHHHIIIHHHHHII", hdr)
            want = (0x02014B50, (3 << 8) | 20, 20, 0, 8, 0, 33,
                    info.CRC, info.compress_size, info.file_size,
                    len(info.filename.encode()), 0, 0, 0, 0,
                    0o100644 << 16, info.header_offset)
            if fields != want or raw[cd + 46:cd + 46 + fields[10]] \
                    != info.filename.encode():
                problems.append(f"{info.filename}: non-canonical "
                                "central-directory header (tamper?)")
            cd += 46 + fields[10]
            start = info.header_offset + 30 \
                + len(info.filename.encode())
            comp = raw[start:start + info.compress_size]
            try:
                data = z.read(info.filename)
            except Exception:
                data = None  # read errors reported in the loop below
            if data is not None:
                co = zlib.compressobj(9, zlib.DEFLATED, -15)
                if co.compress(data) + co.flush() != comp:
                    problems.append(
                        f"{info.filename}: compressed bytes are not "
                        "the canonical level-9 deflate encoding "
                        "(padding/encoding tamper?)")
        else:
            eocd = struct.unpack("<IHHHHIIH", raw[-22:])
            if cd != len(raw) - 22 or eocd != (
                    0x06054B50, 0, 0, len(infos), len(infos),
                    len(raw) - 22 - z.start_dir, z.start_dir, 0):
                problems.append("end-of-central-directory fields "
                                "non-canonical (tamper?)")
    names = z.namelist()
    if len(names) > _MAX_ENTRIES:
        return [f"bundle has {len(names)} entries over the "
                f"{_MAX_ENTRIES} cap (zip bomb?)"]
    if len(names) != len(set(names)):
        problems.append("duplicate entries in bundle")
    if len({n.lower() for n in names}) != len(names):
        problems.append("entries collide case-insensitively "
                        "(extract collision on Windows/macOS)")
    if names != sorted(names):
        problems.append("entries not in deterministic sorted order")
    contents = {}
    total_size = 0
    for info in z.infolist():
        name = info.filename
        if info.date_time != (1980, 1, 1, 0, 0, 0):
            problems.append(f"{name}: non-reproducible timestamp "
                            f"{info.date_time}")
        mode = info.external_attr >> 16
        if mode & 0o170000 == 0o120000:
            problems.append(f"{name}: symlink entry refused")
        # QA p5: forged format/connector/executable-extra verified []
        if mode != 0o100644 or info.create_system != 3 \
                or info.compress_type != zipfile.ZIP_DEFLATED \
                or info.extra:
            problems.append(f"{name}: non-canonical zip metadata "
                            f"(mode {oct(mode)}, system "
                            f"{info.create_system}, compress "
                            f"{info.compress_type})")
        if name.endswith("/"):
            problems.append(f"{name}: directory entry refused")
            continue
        total_size += info.file_size
        if info.file_size > _MAX_ENTRY_BYTES \
                or total_size > _MAX_TOTAL_BYTES:
            problems.append(f"{name}: entry/total too large "
                            f"({info.file_size} B entry, "
                            f"{total_size} B total, zip-bomb cap)")
            continue
        try:
            _check_arcname(name) if name not in RESERVED_NAMES else None
        except Refusal as e:
            problems.append(str(e))
        try:
            contents[name] = z.read(name)
        except (KeyError, zipfile.BadZipFile, OSError, EOFError,
                RuntimeError, NotImplementedError, zlib.error) as e:
            # Phase 6: corrupt deflate raised zlib.error and an
            # unsupported/encrypted method raised
            # NotImplementedError/RuntimeError straight out of
            # verify (and the CLI) instead of a problems list.
            problems.append(f"{name}: unreadable ({e})")
    if MANIFEST_NAME not in contents:
        return problems + ["bundle-manifest.json missing"]
    try:
        manifest = json.loads(contents[MANIFEST_NAME])
    except ValueError as e:
        return problems + [f"bundle manifest corrupt: {e}"]
    if not isinstance(manifest, dict) \
            or not isinstance(manifest.get("files"), dict):
        return problems + ["bundle manifest shape corrupt"]
    version = manifest.get("version")
    if not isinstance(version, str) or len(version) > 64 \
            or not _VERSION_RE.fullmatch(version):
        problems.append(f"bundle version {version!r} invalid")
        version = "0.0.0"
    if set(manifest) != _MANIFEST_KEYS:
        problems.append("bundle manifest keys != format-2 key set "
                        f"({sorted(set(manifest) ^ _MANIFEST_KEYS)}); "
                        "extra/missing keys are tamper")
    if manifest.get("format") != 2:
        problems.append(f"bundle format {manifest.get('format')!r} "
                        "!= 2 (format 1 had no hash chain; refused)")
    if manifest.get("signed") is not False \
            or manifest.get("signature") is not None:
        problems.append("bundle claims a signature; no signing key "
                        "exists and none may be invented (unsigned)")
    if manifest.get("chain_algorithm") != CHAIN_ALGORITHM:
        problems.append("chain algorithm statement drifted")
    if contents[MANIFEST_NAME] != (json.dumps(
            manifest, indent=1, sort_keys=True) + "\n").encode():
        problems.append("bundle manifest is not canonical JSON "
                        "(re-serialised/tampered)")
    if manifest.get("pins") != PINS:
        problems.append("bundle pins drifted from CalgonDD v1.8.9 / "
                        "iDriveDeck 9c947a55 / OwlDrive v2.34")
    if manifest.get("staging_classes") != {"A": 0, "B": 12, "C": 1,
                                           "D": 0, "E": 2}:
        problems.append("staging class counts != A0 B12 C1 D0 E2")
    if manifest.get("payload_policy") != payload.payload_policy():
        problems.append("payload policy in manifest != canonical policy "
                        "(GPL/PolyForm tamper?)")
    if contents.get(NOTICE_NAME) != notice_bundle(version):
        problems.append("NOTICE.txt is not the canonical generated "
                        "notice bundle (tamper?)")
    entries = manifest["files"]
    # Hash chain: seed binds metadata, each link binds the previous
    # link + entry identity; root binds the whole ordered set.
    try:
        seed, links, root = chain_root_for(version, entries)
    except (TypeError, ValueError, AttributeError) as e:
        problems.append(f"hash chain cannot be recomputed: {e}")
        seed, links, root = None, {}, None
    if manifest.get("chain_seed") != seed:
        problems.append("chain seed mismatch (version/pins/policy/"
                        "class-counts tampered?)")
    if manifest.get("chain_root") != root:
        problems.append("chain root mismatch (file set/order/content "
                        "tampered?)")
    for name, meta in sorted(entries.items()):
        if not isinstance(meta, dict) or set(meta) != _ENTRY_KEYS:
            problems.append(f"manifest entry {name} keys != "
                            "sha256/size/connector/staging_class/chain")
        elif meta.get("chain") != links.get(name):
            problems.append(f"hash-chain link mismatch {name} "
                            "(tampered or reordered?)")
    for name in sorted(set(contents) - {MANIFEST_NAME} - set(entries)):
        problems.append(f"unmanifested entry {name}")
    for name, meta in sorted(entries.items()):
        if name not in contents:
            problems.append(f"manifested entry missing {name}")
            continue
        if not isinstance(meta, dict) \
                or meta.get("sha256") != _sha256(contents[name]) \
                or meta.get("size") != len(contents[name]):
            problems.append(f"hash/size mismatch {name} (tampered?)")
            continue
        owner = name.split("/", 1)[0]
        want_conn = installer.BY_NAME[owner].connector \
            if owner in installer.BY_NAME else None
        want_cls = STAGING_CLASS.get(want_conn) if want_conn else None
        if meta.get("connector") != want_conn \
                or meta.get("staging_class") != want_cls:
            problems.append(f"connector/class drift {name}: "
                            f"{meta.get('connector')}/"
                            f"{meta.get('staging_class')} != "
                            f"{want_conn}/{want_cls}")
    # Canonical generated set must be present and exact: an extra
    # payload hiding under an app folder fails even if manifested.
    canon = bundle_files(version)
    for name, data in sorted(canon.items()):
        if contents.get(name) != data:
            problems.append(f"canonical entry {name} missing/altered")
    for name in sorted(set(contents) - set(canon) - {MANIFEST_NAME}):
        owner = name.split("/", 1)[0]
        if owner in installer.BY_NAME:
            problems.append(f"extra file {name} inside app folder "
                            f"{owner} (payload policy is exact)")
        if owner.lower() == "licenses":
            problems.append(f"extra file {name} inside licenses/ "
                            "(licence bundle is exact)")
    for name in sorted(set(contents) - set(canon) - {MANIFEST_NAME}):
        try:
            _check_extra_name(name)
            _check_content(name, contents[name])
        except Refusal as e:
            problems.append(str(e))
    air = [n for n in contents if n.startswith("MDeckAirplay/")]
    if sorted(air) != ["MDeckAirplay/MDeckAirplay.manifest",
                       "MDeckAirplay/MDeckAirplay.xml",
                       "MDeckAirplay/NOTICE-GPL.txt"]:
        problems.append(f"MDeckAirplay entries {sorted(air)} violate "
                        "notice-only GPL policy")
    return problems
