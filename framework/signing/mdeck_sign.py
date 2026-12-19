#!/usr/bin/env python3
"""MDeck bundle signing: Ed25519 (RFC 8032), pure stdlib.

Phase 11 Team 3.  This implements the host side of
docs/signed-updates.md so it can be rehearsed end to end:
keygen / sign / verify.  HONESTY RULES, enforced in code:

* No release key exists yet and none is created by default.
  ``keygen`` refuses to write a private key inside this project
  tree (a key in the repo/bundle is a leaked key), refuses to
  overwrite, writes 0600, and prints that the key is only as
  trustworthy as its out-of-band fingerprint publication.
* Current bundles are UNSIGNED.  A signature produced here is a
  detached ``.sig.json`` next to the bundle; it authenticates
  only against a public key whose fingerprint the maintainer verified
  out-of-band.  Signing with a fresh rehearsal key proves the
  mechanism, NOT authenticity -- verify output says so.
* Phase 12 pinning readiness: pin JSON files (public data
  only), fingerprint pinning, and a sign-side counter-state
  that refuses counter reuse/decrease for the same key.  The
  installer pin slot is still empty until the maintainer's ceremony.
* Phase 12 FIX1 (A12-M1/L3): every file this tool reads is
  capped, regular-file and no-follow (symlinks refuse); the
  private seed must not be group/world-accessible; every
  temp/output is O_EXCL|O_NOFOLLOW so a pre-seeded .tmp
  symlink is never followed; JSON duplicate keys refuse
  everywhere; release counters are bounded; a real
  mdeck-suite bundle may only be signed at/above the current
  version, under its released filename, with a counter-state
  (superseded bundles and counter reuse refuse).
* Phase 12 FIX2 (R-A1/R-A2/R-A8): counter-state is a per-key
  map (v2; v1 reads migrate) claimed BEFORE the envelope is
  written, so a failed state write cannot leave a reusable
  counter and a rotated key cannot erase the old key's
  memory; a real-named bundle must pass the installer's own
  load_bundle validation (exact version, allowlists, labels,
  every file hash) before it can be signed -- a crafted
  two-field manifest with symlink/FIFO/traversal entries
  refuses; all reads are FIFO-safe (O_NONBLOCK + fstat).
* The signed payload binds bundle name + bundle sha256 +
  manifest sha256 + a monotonic release_counter, so a signature
  cannot be transplanted onto another bundle or a tampered
  manifest, and downgrade checks have a number to compare.
* Phase 15 (AB14-01/D-L1/D-L5): a standalone copy (no project
  tree layout, no installer beside it) refuses verify of a
  real-named bundle with that reason named -- never
  "malformed envelope" -- and refuses keygen with an accurate
  project-tree-unknown message.  Pin-slot parsing requires
  exactly one plain top-level assignment per slot (AugAssign/
  AnnAssign/conditional reassign refuse); envelope format and
  caller pin inputs are type-strict and named when wrong.
* Phase 19 counter-state claim hardening: write_counter_state
  validates pub/counter/bundle type-strictly BEFORE touching
  disk (the library API could previously write a state its
  own reader then refused as malformed -- string/bool/
  out-of-bound counter, empty/non-string/oversized bundle,
  wrong-length pubkey creating a bogus key entry), refuses a
  serialised state over the read cap, and claims under an
  exclusive O_EXCL lock file so two concurrent signers
  cannot both pass the reuse check with the same counter.
  Format and counter bounds are unchanged (0..999999999,
  docs/signed-updates.md; counter_plan start >= 1 is the
  C02 allocation rule, still the maintainer's decision -- no allocation
  is decided here, no real key exists, bundles UNSIGNED).
  The installer-side counter write was embedded in the
  bundle and out of that scope; Phase 20 Team 3 mirrored
  this hardening into installer.py source (validation, cap,
  same lock file), so signer/installer claims on one state
  file now serialise -- but the canonical 9.3.17-rc1
  bundles embed the pre-Phase-20 installer until
  coordinator integration rebuilds/bumps.
* Phase 14 FIX2 (A14-A6/A2): verify also checks the
  installer's embedded PINNED_PUBKEYS_HEX / REVOKED_KEY_IDS
  slots (parsed as literals, never executed) -- a revoked or
  non-pinned key refuses here exactly as the installer would
  refuse it, instead of printing "authenticated".  If
  installer.py is not beside this tool, verify output labels
  itself pin-consistency only.  Zip local headers are anchored
  at offset 0 and at the central directory, same as installer.

* Phase 20 FIX1 (docs/phase20-fix1.md, audit A A20A-04):
  real-bundle outer entry mode is pinned to the shipped
  census 0100644 in bundle_identity, mirroring the
  installer census (synthetic bundles keep the bounded
  rule); envelope/pin format fields were already type-
  strict int here, and the installer side now matches.
  Nested-pack CONIN$/CONOUT$ refusal lives in the shared
  installer checker validate_real_bundle delegates to.
  No real key, bundles UNSIGNED, ceremony the maintainer-gated.

The installer ships a verify-only copy of the curve code
(installable-routes/installer.py); tests pin both against the
RFC 8032 vectors and against each other.  Pure-Python Ed25519
is not constant-time: acceptable for offline signing of public
bundle hashes on the maintainer's PC, not a general-purpose crypto library.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import sys
import zipfile
from pathlib import Path

# --- Ed25519 core (RFC 8032) -------------------------------------
_P = 2 ** 255 - 19
_L = 2 ** 252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _P - 2, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)
_BY = (4 * pow(5, _P - 2, _P)) % _P


def _xrecover(y):
    xx = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = x * _I % _P
    if (x * x - xx) % _P != 0:
        raise ValueError("point not on curve")
    if x & 1:
        x = _P - x
    return x


_BX = _xrecover(_BY)
_B = (_BX, _BY, 1, _BX * _BY % _P)  # extended (X, Y, Z, T)
_IDENTITY = (0, 1, 1, 0)


def _add(Pt, Qt):
    # Extended twisted-Edwards addition, a = -1 (RFC 8032 curve).
    A = (Pt[1] - Pt[0]) * (Qt[1] - Qt[0]) % _P
    Bv = (Pt[1] + Pt[0]) * (Qt[1] + Qt[0]) % _P
    C = 2 * _D * Pt[3] * Qt[3] % _P
    Dv = 2 * Pt[2] * Qt[2] % _P
    E, F, G, H = (Bv - A) % _P, (Dv - C) % _P, (Dv + C) % _P, \
        (Bv + A) % _P
    return (E * F % _P, G * H % _P, F * G % _P, E * H % _P)


def _mul(Pt, e):
    Qt = _IDENTITY
    while e > 0:
        if e & 1:
            Qt = _add(Qt, Pt)
        Pt = _add(Pt, Pt)
        e >>= 1
    return Qt


def _encode_point(Pt):
    zinv = pow(Pt[2], _P - 2, _P)
    x, y = Pt[0] * zinv % _P, Pt[1] * zinv % _P
    bits = [(y >> i) & 1 for i in range(255)] + [x & 1]
    return bytes(sum(bits[i * 8 + j] << j for j in range(8))
                 for i in range(32))


def _decode_point(data):
    if len(data) != 32:
        raise ValueError("point must be 32 bytes")
    y = int.from_bytes(data, "little") & ((1 << 255) - 1)
    sign = data[31] >> 7
    if y >= _P:
        raise ValueError("non-canonical y")
    x = _xrecover(y)
    if x & 1 != sign:
        x = _P - x
    if x == 0 and sign:
        raise ValueError("invalid sign bit for x=0")
    Pt = (x, y, 1, x * y % _P)
    # Reject small-order points (identity / cofactor torsion):
    # a forged key or R in the small subgroup must never verify.
    if _encode_point(_mul(Pt, 8)) == _encode_point(_IDENTITY):
        raise ValueError("small-order point refused")
    return Pt


def _hint(data):
    return int.from_bytes(hashlib.sha512(data).digest(), "little")


def public_key(seed):
    """32-byte seed -> 32-byte Ed25519 public key."""
    if len(seed) != 32:
        raise ValueError("seed must be 32 bytes")
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return _encode_point(_mul(_B, a))


def sign(seed, msg):
    """Detached 64-byte Ed25519 signature over msg (bytes)."""
    pub = public_key(seed)
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    r = _hint(h[32:] + msg) % _L
    R = _encode_point(_mul(_B, r))
    S = (r + _hint(R + pub + msg) * a) % _L
    return R + S.to_bytes(32, "little")


def verify(pub, msg, sig):
    """True iff sig is a valid Ed25519 signature; never raises."""
    try:
        if len(pub) != 32 or len(sig) != 64:
            return False
        R_enc, S = sig[:32], int.from_bytes(sig[32:], "little")
        if S >= _L:
            return False
        A = _decode_point(pub)
        R = _decode_point(R_enc)
        # [S]B == R + [H(R||A||msg)]A  (cofactorless, RFC 8032)
        lhs = _encode_point(_mul(_B, S))
        rhs = _encode_point(_add(R, _mul(A, _hint(R_enc + pub + msg)
                                         % _L)))
        return secrets.compare_digest(lhs, rhs)
    except Exception:
        return False


# --- Bundle signature envelope -----------------------------------
SIG_FORMAT = 1


def _project_root():
    """Project root only when this file sits in the real tree
    layout (framework/signing/ under a root carrying
    docs/constraints.md + framework/mdeck/); a standalone copy
    returns None instead of inventing a tree from parents[2]
    (AB14-01: /tmp/mdeck_sign.py made every keygen path
    "inside the project tree (/)")."""
    here = Path(__file__).resolve().parent
    if here.name != "signing" or here.parent.name != "framework":
        return None
    root = here.parent.parent
    if (root / "docs" / "constraints.md").is_file() and \
            (root / "framework" / "mdeck").is_dir():
        return root
    return None


PROJECT_ROOT = _project_root()
# Keep in sync with installer.MIN_BUNDLE_VERSION /
# MAX_RELEASE_COUNTER (tests assert equality): signing a
# superseded real bundle is refused, not rehearsed.
MIN_SIGNABLE_VERSION = (9, 3, 17, 1)  # 9.3.17-rc1
MAX_RELEASE_COUNTER = 999999999
_BUNDLE_NAME_RE = re.compile(
    r"mdeck-suite-(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)"
    r"-rc(0|[1-9]\d*)(-slim)?")


def _bundle_version(name):
    m = _BUNDLE_NAME_RE.fullmatch(name or "")
    if not m:
        return None
    return tuple(int(m.group(i)) for i in range(1, 5))


def _read_capped_no_follow(path, cap, what):
    """Read <=cap bytes from a regular file, never following a
    symlink and never trusting a pre-read stat size (the cap
    is enforced on actual bytes read)."""
    flags = os.O_RDONLY
    for _flag in ("O_NOFOLLOW", "O_NONBLOCK"):  # R-A8 FIFO
        if hasattr(os, _flag):
            flags |= getattr(os, _flag)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise ValueError("%s unreadable/symlink: %s (%s)"
                         % (what, path, exc.__class__.__name__))
    try:
        st = os.fstat(fd)
        if not (st.st_mode & 0o170000) == 0o100000:
            raise ValueError("%s is not a regular file: %s"
                             % (what, path))
        chunks, total = [], 0
        while total <= cap:
            chunk = os.read(fd, min(65536, cap + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
        if total > cap:
            raise ValueError("%s over %d-byte cap: %s"
                             % (what, cap, path))
        return b"".join(chunks), st
    finally:
        os.close(fd)


def _parse_json_no_dup(data, what):
    def hook(pairs):
        out = {}
        for k, v in pairs:
            if k in out:
                raise ValueError("duplicate JSON key %r in %s"
                                 % (k, what))
            out[k] = v
        return out
    try:
        return json.loads(data, object_pairs_hook=hook)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("malformed %s (%s)"
                         % (what, exc.__class__.__name__))


def _check_zip_container(zip_path, entry_count=None):
    """Refuse prepended/appended junk and zip comments (same
    polyglot rule as the installer) before signing bytes.
    A15-04 mirror: EOCD entry counts must equal the central-
    directory entry count, exactly as the installer requires,
    so signer and installer never disagree about what a
    bundle contains."""
    size = os.path.getsize(zip_path)
    with open(zip_path, "rb") as fh:
        head = fh.read(4)
        fh.seek(max(0, size - 22))
        tail = fh.read(22)
    if size < 22 or head != b"PK\x03\x04" \
            or len(tail) != 22 or tail[:4] != b"PK\x05\x06":
        raise ValueError("bundle zip has prepended/appended "
                         "junk or a comment (polyglot refused)")
    import struct as _struct
    (_sig, disk, cd_disk, n_disk, n_total, cd_size,
     cd_offset, comment_len) = _struct.unpack(
         "<IHHHHIIH", tail)
    if comment_len or disk or cd_disk \
            or cd_offset + cd_size != size - 22:
        raise ValueError("bundle zip comment/multi-disk/"
                         "directory mismatch refused")
    if entry_count is not None and not (
            n_disk == n_total == entry_count):
        raise ValueError(
            "bundle zip EOCD entry counts %d/%d != central "
            "directory entries %d (extractor differential "
            "refused)" % (n_disk, n_total, entry_count))
    return cd_offset


def key_id(pub):
    return hashlib.sha256(pub).hexdigest()[:16]


def fingerprint(pub):
    h = hashlib.sha256(pub).hexdigest()
    return " ".join(h[i:i + 4] for i in range(0, 64, 4))


def _check_local_headers(zip_path, infos, cd_offset=None):
    """R-A4 FIX2 (same rule as installer): local headers must
    agree with central directory (A19A-02 mirror: incl.
    version-needed and DOS time/date); no gap/overlap.  A14-A2:
    first entry anchored at offset 0 and last entry's data
    ending exactly at the central directory (fake-first-
    header / hidden-gap polyglots refuse to sign/verify)."""
    import struct as _struct
    # A15-04 mirror: EOCD counts checked against the actual
    # central directory on every path, even when the caller
    # already read the container (installer parity).
    checked_offset = _check_zip_container(
        zip_path, entry_count=len(infos))
    if cd_offset is not None and cd_offset != checked_offset:
        raise ValueError("bundle zip central directory offset "
                         "changed between reads; refusing")
    cd_offset = checked_offset
    ordered = sorted(infos, key=lambda i: i.header_offset)
    if not ordered:
        if cd_offset != 0:
            raise ValueError("bundle zip has hidden bytes "
                             "before an empty central "
                             "directory; refusing")
        return
    if ordered[0].header_offset != 0:
        raise ValueError(
            "bundle zip first entry %s does not start at "
            "offset 0 (fake-first-header polyglot); refusing"
            % ordered[0].filename)
    with open(zip_path, "rb") as fh:
        for idx, info in enumerate(ordered):
            fh.seek(info.header_offset)
            head = fh.read(30)
            if len(head) != 30 or head[:4] != b"PK\x03\x04":
                raise ValueError(
                    "bundle entry %s local header missing/"
                    "misplaced; refusing to sign"
                    % info.filename)
            (_sig, ver, flags, method, mtime, mdate, crc,
             csize, usize, nlen, elen) = _struct.unpack(
                 "<IHHHHHIIIHH", head)
            name = fh.read(nlen)
            extra = fh.read(elen)
            # A19A-02 mirror (installer parity): local
            # version/time/date must equal central.
            dos_time = (info.date_time[3] << 11) \
                | (info.date_time[4] << 5) \
                | (info.date_time[5] // 2)
            dos_date = ((info.date_time[0] - 1980) << 9) \
                | (info.date_time[1] << 5) \
                | info.date_time[2]
            if name != info.filename.encode() \
                    or flags != info.flag_bits \
                    or method != info.compress_type \
                    or ver != info.extract_version \
                    or (mtime, mdate) != (dos_time, dos_date) \
                    or crc != info.CRC \
                    or csize != info.compress_size \
                    or usize != info.file_size or extra:
                raise ValueError(
                    "bundle entry %s local header != central "
                    "directory; refusing to sign"
                    % info.filename)
            want_end = (ordered[idx + 1].header_offset
                        if idx + 1 < len(ordered) else cd_offset)
            if info.header_offset + 30 + nlen + elen \
                    + csize != want_end:
                raise ValueError(
                    "bundle entry %s local data does not end "
                    "at the %s (gap/overlap/hidden bytes); "
                    "refusing" % (info.filename,
                                  "next entry"
                                  if idx + 1 < len(ordered)
                                  else "central directory"))


def bundle_identity(zip_path):
    """(bundle name, bundle sha256, manifest sha256) read from
    the zip itself; the manifest hash binds every listed file.
    Phase 12: manifest read is capped and duplicates refuse
    (signing must never hash an unbounded/ambiguous entry).
    FIX2 R-A2: entry types/names are strict for EVERY bundle
    (regular files only, no traversal/absolute/backslash/
    case-collision), and local headers match central."""
    _st = os.lstat(zip_path)
    if (_st.st_mode & 0o170000) != 0o100000:
        raise ValueError("bundle is not a regular file: %s"
                         % zip_path)
    cd_offset = _check_zip_container(zip_path)
    h = hashlib.sha256()
    with open(zip_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    with zipfile.ZipFile(zip_path) as z:
        names = z.namelist()
        if len(names) != len(set(names)):
            raise ValueError("bundle zip has duplicate entries")
        if len({n.lower() for n in names}) != len(names):
            raise ValueError("bundle zip has case-colliding "
                             "entries")
        _check_local_headers(zip_path, z.infolist(),
                             cd_offset=cd_offset)
        for info in z.infolist():
            name = info.filename
            if not name or name.startswith("/") \
                    or "\\" in name or "\x00" in name or any(
                        part in ("", ".", "..")
                        for part in name.split("/")):
                raise ValueError(
                    "bundle entry %r is not a safe relative "
                    "path; refusing to sign" % name)
            mode = (info.external_attr >> 16) & 0o170000
            perm = (info.external_attr >> 16) & 0o7777
            if mode and mode != 0o100000:
                # Type bits present and non-regular refuse;
                # type 0 is unspecified (zipfile/DOS synthetic
                # entries) and extracts as a regular file.
                raise ValueError(
                    "bundle entry %s is not a regular file "
                    "(type %o: symlink/FIFO/dir/device); "
                    "refusing to sign" % (name, mode))
            # A15-04 mirror: central disk/system/attr fields
            # a different extractor could honour differently
            # (multi-disk start, DOS attributes in the
            # external-attr low byte, internal attrs).
            # Shipped entries are create_system 3, volume 0,
            # internal_attr 0, low byte 0 (installer parity).
            if info.volume != 0 or info.create_system != 3 \
                    or info.internal_attr != 0 \
                    or (info.external_attr & 0xFF):
                raise ValueError(
                    "bundle entry %s central disk/system/attr "
                    "fields refused (volume=%d "
                    "create_system=%d internal_attr=%d "
                    "external low byte=%d); refusing to sign"
                    % (name, info.volume, info.create_system,
                       info.internal_attr,
                       info.external_attr & 0xFF))
            # A19A-02 mirror: central version/method bound
            # for every bundle (exact shipped census for a
            # real mdeck-suite bundle is checked below once
            # the manifest name is known).
            if info.compress_type not in (zipfile.ZIP_STORED,
                                          zipfile.ZIP_DEFLATED) \
                    or info.extract_version > 20 \
                    or info.create_version > 20:
                raise ValueError(
                    "bundle entry %s central version/method "
                    "fields refused (extract=%d create=%d "
                    "method=%d); refusing to sign"
                    % (name, info.extract_version,
                       info.create_version,
                       info.compress_type))
            if info.comment or info.extra or info.flag_bits \
                    or not perm or perm & 0o7022:
                raise ValueError(
                    "bundle entry %s has comment/extra/flags "
                    "or a dangerous mode %o; refusing to sign"
                    % (info.filename, perm))
        if names.count("bundle-manifest.json") != 1:
            raise ValueError("bundle must contain exactly one "
                             "bundle-manifest.json")
        info = z.getinfo("bundle-manifest.json")
        if info.file_size > 2 * 1024 * 1024:
            raise ValueError("bundle manifest over 2 MiB cap")
        with z.open(info) as fh:
            raw = fh.read(2 * 1024 * 1024 + 1)
        if len(raw) > 2 * 1024 * 1024:
            raise ValueError("bundle manifest expands past cap")
    manifest = _parse_json_no_dup(raw, "bundle manifest")
    if not isinstance(manifest, dict) \
            or not isinstance(manifest.get("bundle"), str) \
            or not re.fullmatch(r"[A-Za-z0-9._-]+",
                                manifest["bundle"]):
        raise ValueError("malformed bundle name in manifest")
    if manifest["bundle"].startswith("mdeck-suite") \
            and _bundle_version(manifest["bundle"]) is None:
        raise ValueError("non-canonical mdeck-suite bundle "
                         "name %r" % manifest["bundle"])
    if _bundle_version(manifest["bundle"]) is not None:
        # A19A-02 + A20A-04 mirror: a real mdeck-suite
        # bundle is pinned to the shipped census exactly
        # (installer parity, incl. outer entry mode
        # 0100644 -- every dist entry, 35 bundles / 5900
        # entries re-measured Phase 20), so a consistent
        # local+central retime, a version-45 container or
        # an executable 0100755 entry refuses to sign/verify.
        # Synthetic rehearsal bundles keep the bounded-mode
        # rule in the first pass above.
        with zipfile.ZipFile(zip_path) as z:
            for info in z.infolist():
                if info.extract_version != 20 \
                        or info.create_version != 20 \
                        or info.compress_type \
                        != zipfile.ZIP_DEFLATED \
                        or info.date_time != (1980, 1, 1, 0, 0, 0) \
                        or (info.external_attr >> 16) \
                        != 0o100644:
                    raise ValueError(
                        "bundle entry %s central version/"
                        "method/date/mode != shipped census "
                        "(extract=create=20, deflate, "
                        "1980-01-01, mode 0100644; got "
                        "extract=%d create=%d method=%d "
                        "date_time=%r mode=%o); refusing "
                        "to sign"
                        % (info.filename,
                           info.extract_version,
                           info.create_version,
                           info.compress_type, info.date_time,
                           info.external_attr >> 16))
    return (manifest["bundle"], h.hexdigest(),
            hashlib.sha256(raw).hexdigest())


def pin_dict(pub):
    """Public pin file content (safe to publish/commit)."""
    return {"format": 1, "kind": "mdeck-pubkey-pin",
            "key_id": key_id(pub), "public_key_hex": pub.hex(),
            "fingerprint": fingerprint(pub)}


def normalise_fingerprint(text):
    cleaned = re.sub(r"[\s:.-]", "", str(text or "")).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", cleaned):
        raise ValueError("fingerprint must be 64 hex chars "
                         "(grouped spaces/colons are fine)")
    return cleaned


MAX_COUNTER_KEYS = 16
MAX_COUNTER_STATE_BYTES = 16384


def _valid_counter_entry(key_id, entry):
    # Phase 20: key_id must be a string (str(int) previously
    # matched the hex shape; an int-keyed v1 entry could
    # never match a real key id).  Installer mirror same.
    return isinstance(entry, dict) \
        and set(entry) == {"highest_release_counter", "bundle"} \
        and isinstance(key_id, str) \
        and re.fullmatch(r"[0-9a-f]{16}", key_id) \
        and isinstance(entry.get("highest_release_counter"), int) \
        and not isinstance(entry.get("highest_release_counter"),
                           bool) \
        and 0 <= entry["highest_release_counter"] \
        <= MAX_RELEASE_COUNTER \
        and isinstance(entry.get("bundle"), str) \
        and bool(entry["bundle"])


def read_counter_state(path):
    """Sign-side counter memory or None.  Same file format the
    installer writes: v2 per-key map (R-A1 FIX2), v1 single-
    key files still read and migrate on next claim.
    Normalised dict carries keys{} plus the highest entry's
    signing_key_id/highest_release_counter/bundle."""
    p = Path(path)
    if not os.path.lexists(p):
        return None
    raw, _st = _read_capped_no_follow(
        p, MAX_COUNTER_STATE_BYTES, "counter-state")
    state = _parse_json_no_dup(raw, "counter-state")
    keys = None
    if isinstance(state, dict) \
            and type(state.get("format")) is int \
            and state.get("format") == 1 \
            and set(state) == {"format", "kind",
                               "signing_key_id",
                               "highest_release_counter",
                               "bundle"} \
            and state.get("kind") == "mdeck-counter-state":
        entry = {"highest_release_counter":
                 state.get("highest_release_counter"),
                 "bundle": state.get("bundle")}
        if _valid_counter_entry(state.get("signing_key_id"),
                                entry):
            keys = {state["signing_key_id"]: entry}
    elif isinstance(state, dict) \
            and type(state.get("format")) is int \
            and state.get("format") == 2 \
            and set(state) == {"format", "kind", "keys"} \
            and state.get("kind") == "mdeck-counter-state" \
            and isinstance(state.get("keys"), dict) \
            and 1 <= len(state["keys"]) <= MAX_COUNTER_KEYS \
            and all(_valid_counter_entry(k, v)
                    for k, v in state["keys"].items()):
        keys = state["keys"]
    if keys is None:
        raise ValueError("malformed counter-state %s" % path)
    top_id = max(keys, key=lambda k: (
        keys[k]["highest_release_counter"], k))
    return {"format": 2, "kind": "mdeck-counter-state",
            "keys": keys, "signing_key_id": top_id,
            "highest_release_counter":
                keys[top_id]["highest_release_counter"],
            "bundle": keys[top_id]["bundle"]}


def _validate_counter_claim(pub, counter, bundle):
    """Phase 19: type-strict claim inputs, checked before any
    disk write so a bad library call cannot brick the state
    file (write a state read_counter_state then refuses).
    Bounds mirror the envelope/installer format exactly:
    counter int (never bool) in [0, MAX_RELEASE_COUNTER];
    counter_plan's start >= 1 remains the C02 plan rule."""
    if not isinstance(pub, (bytes, bytearray)) \
            or len(pub) != 32:
        raise ValueError(
            "counter-state pubkey must be 32 bytes, got %s"
            % (type(pub).__name__
               if not isinstance(pub, (bytes, bytearray))
               else "%d bytes" % len(pub)))
    if not isinstance(counter, int) \
            or isinstance(counter, bool) \
            or counter < 0 or counter > MAX_RELEASE_COUNTER:
        raise ValueError(
            "release_counter must be an int in [0, %d]"
            % MAX_RELEASE_COUNTER)
    if not isinstance(bundle, str) or not bundle \
            or len(bundle) > 256:
        raise ValueError(
            "counter-state bundle must be a non-empty string "
            "of at most 256 chars")


def _fsync_dir(path):
    """Fsync the directory containing path (Phase 20 D20-07).

    Fsyncing the temp file then os.replace/os.link makes the
    CONTENTS durable but not the directory entry: a power
    loss could roll back the counter-state rename while
    keeping the envelope (or vice versa) -- exactly the
    counter-reuse window the claim-before-envelope ordering
    exists to close.  Callers fsync the parent directory
    after the rename/link, before relying on the claim.
    Failure raises: durability that cannot be shown must not
    be claimed (a burned counter / existing envelope is the
    safe side)."""
    parent = Path(path).parent
    flags = os.O_RDONLY
    if hasattr(os, "O_DIRECTORY"):
        flags |= os.O_DIRECTORY
    fd = os.open(parent if str(parent) else ".", flags)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class _CounterStateLock:
    """Exclusive sign-side claim lock (Phase 19): O_EXCL lock
    file beside the state, held across read-check-replace so
    two concurrent signers cannot both claim one counter.
    A pre-existing lock refuses (concurrent signer or stale
    lock after a crash -- inspect manually, like the stale
    .tmp refusal; never silently break it).  Release only
    unlinks the lock inode this process created."""

    def __init__(self, state_path):
        p = Path(state_path)
        self.lock = p.with_name(p.name + ".lock")
        self.fd = None
        self.inode = None

    def __enter__(self):
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        try:
            self.fd = os.open(self.lock, flags, 0o644)
        except FileExistsError:
            raise ValueError(
                "counter-state lock %s exists (concurrent "
                "signer or stale lock; inspect manually, "
                "refusing to break it)" % self.lock)
        except OSError as exc:
            raise ValueError(
                "counter-state lock %s unwritable: %s"
                % (self.lock, exc.__class__.__name__))
        self.inode = os.fstat(self.fd).st_ino
        try:
            os.write(self.fd, b"mdeck counter-state lock\n")
            os.fsync(self.fd)
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def __exit__(self, *exc):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
        try:
            if os.lstat(self.lock).st_ino == self.inode:
                self.lock.unlink()
        except OSError:
            pass
        return False


def write_counter_state(path, pub, counter, bundle):
    """Claim counter for this key in the per-key map,
    preserving every other key's memory (R-A1).  Refuses
    reuse/decrease for this key.  Phase 19: inputs validated
    before disk, claim serialised under _CounterStateLock,
    serialised state capped at the read cap."""
    _validate_counter_claim(pub, counter, bundle)
    pub = bytes(pub)
    with _CounterStateLock(path):
        existing = read_counter_state(path)
        keys = dict(existing["keys"]) if existing else {}
        kid = key_id(pub)
        if kid in keys and \
                keys[kid]["highest_release_counter"] >= counter:
            raise ValueError(
                "release_counter %d does not advance "
                "counter-state highest %d for key %s (never "
                "reuse/decrease)"
                % (counter,
                   keys[kid]["highest_release_counter"], kid))
        if kid not in keys and len(keys) >= MAX_COUNTER_KEYS:
            raise ValueError(
                "counter-state already tracks %d keys; archive "
                "it manually (refusing to drop a key's memory)"
                % MAX_COUNTER_KEYS)
        keys[kid] = {"highest_release_counter": counter,
                     "bundle": bundle}
        state = {"format": 2, "kind": "mdeck-counter-state",
                 "keys": keys}
        encoded = json.dumps(state, indent=1, sort_keys=True) \
            + "\n"
        if len(encoded.encode()) > MAX_COUNTER_STATE_BYTES:
            raise ValueError(
                "counter-state would exceed %d-byte read cap; "
                "refusing to write an unreadable state"
                % MAX_COUNTER_STATE_BYTES)
        p = Path(path)
        tmp = p.with_name(p.name + ".tmp")
        if os.path.lexists(tmp):
            raise ValueError("stale counter-state temp %s" % tmp)
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        fd = os.open(tmp, flags, 0o644)
        try:
            with os.fdopen(fd, "w") as fh:
                fh.write(encoded)
                fh.flush()
                os.fsync(fh.fileno())
        except BaseException:
            try:
                tmp.unlink()
            except OSError:
                pass
            raise
        os.replace(tmp, p)
        # D20-07: make the rename itself durable before the
        # caller writes the envelope, still under the lock.
        _fsync_dir(p)
        return state


def signed_payload(bundle, bundle_sha256, manifest_sha256,
                   release_counter):
    return json.dumps(
        {"alg": "ed25519", "bundle": bundle,
         "bundle_sha256": bundle_sha256,
         "manifest_sha256": manifest_sha256,
         "release_counter": release_counter},
        sort_keys=True, separators=(",", ":")).encode()


def validate_real_bundle(zip_path, bundle_name,
                         expected_sha256=None):
    """R-A2 FIX2: a real-named bundle signs/verifies only if
    the installer's own validation passes end to end
    (exact-version allowlist, filename, app/file allowlists,
    exact attribution labels, payload cross-checks and every
    listed file hash via load_bundle).  Fail closed if the
    installer module is not beside this tool.
    A13-A3: the signer's own computed bundle hash is passed as
    expected_sha256 so the sibling .zip.sha256 sidecar is
    never auto-discovered on the signing path -- a stale/wrong
    sidecar beside the bundle must neither warn nor block
    signing (the envelope binds the signer's hash; the sidecar
    beside the zip is not out-of-band authenticity)."""
    import importlib.util as _ilu
    installer_path = (Path(__file__).resolve().parent.parent
                      / "installable-routes" / "installer.py")
    if not installer_path.is_file():
        raise ValueError(
            "installer.py not found beside signing tool; "
            "refusing to sign a real bundle unvalidated")
    spec = _ilu.spec_from_file_location(
        "mdeck_installer_for_signing", installer_path)
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if expected_sha256 is None:
        _name, expected_sha256, _msha = bundle_identity(zip_path)
    try:
        manifest, _files = mod.load_bundle(
            zip_path, expected_sha256=expected_sha256,
            require_external=False)
    except SystemExit as exc:
        raise ValueError("real bundle fails installer "
                         "validation: %s" % exc)
    if manifest["bundle"] != bundle_name:
        raise ValueError("installer-validated bundle %r != "
                         "manifest bundle %r"
                         % (manifest["bundle"], bundle_name))
    return manifest


def make_signature(seed, zip_path, release_counter):
    if not isinstance(release_counter, int) \
            or isinstance(release_counter, bool) \
            or release_counter < 0 \
            or release_counter > MAX_RELEASE_COUNTER:
        raise ValueError("release_counter must be an int in "
                         "[0, %d]" % MAX_RELEASE_COUNTER)
    pub = public_key(seed)
    bundle, bsha, msha = bundle_identity(zip_path)
    if _bundle_version(bundle) is not None:
        # R-A2: never sign a real name over non-bundle bytes,
        # even via the library API (CLI adds counter-state).
        if Path(zip_path).name != bundle + ".zip":
            raise ValueError("bundle filename %r != manifest "
                             "bundle %r"
                             % (Path(zip_path).name,
                                bundle + ".zip"))
        validate_real_bundle(zip_path, bundle,
                             expected_sha256=bsha)
    payload = signed_payload(bundle, bsha, msha, release_counter)
    return {"format": SIG_FORMAT, "alg": "ed25519",
            "key_id": key_id(pub),
            "public_key_b64": base64.b64encode(pub).decode(),
            "bundle": bundle, "bundle_sha256": bsha,
            "manifest_sha256": msha,
            "release_counter": release_counter,
            "signature_b64": base64.b64encode(
                sign(seed, payload)).decode()}


def _installer_pin_slots(installer_path=None):
    """(pinned_hex tuple, revoked_key_ids frozenset) parsed as
    literals from the installer's PINNED_PUBKEYS_HEX /
    REVOKED_KEY_IDS assignments (A14-A6), or None if
    installer.py is not beside this tool.  Source is parsed
    with ast, never executed.  Phase 15 AB14-01: exactly one
    plain top-level Assign per slot is required -- any other
    module-level Assign/AugAssign/AnnAssign/Delete to those
    names, including inside module-level If/Try bodies,
    refuses (an AugAssign/conditional reassign parsed as
    empty slots here while the installer runtime pinned the
    key).  Phase 16 RA15A-02/R-L2: the same refusal covers
    every other rebind form in module-executed scope (module
    and class bodies, decorators/defaults/annotations,
    comprehensions): walrus, for/with/except/match targets,
    import/from-import/star-import bindings, def/class names
    equal to a slot, attribute/subscript stores naming a
    slot (globals()["PINNED_PUBKEYS_HEX"] = ...), setattr/
    delattr with a slot-name constant, any `global` naming a
    slot, and any module-executed use of exec/eval/globals/
    locals/vars/__builtins__.  Phase 17 RA16A-01: a body
    CAN execute at import (module-level call, applied
    decorator, descriptor __set_name__, metaclass __init__,
    immediately-invoked lambda), and a static call graph
    cannot prove otherwise, so the dynamic-rebind
    primitives themselves are refused in EVERY scope:
    exec/eval/globals/locals/vars/compile/__builtins__/
    __import__/getattr/setattr/delattr names (Phase 17 FIX1:
    getattr in every scope, closing the computed-name
    getattr(m, 'set' + 'attr') aliasing residual -- the
    real installer contains no getattr at all),
    builtins/importlib/ctypes/gc/operator imports (operator
    for attrgetter), exec/eval/__dict__/__globals__/
    __setattr__/__delattr__/__getattribute__/__subclasses__/
    __code__/__closure__/__loader__/__spec__/__base__/
    __bases__/__mro__/import_module/attrgetter attributes,
    and attribute/subscript stores naming a slot.  Module-executed scope also
    refuses any getattr/importlib/builtins name and any
    attribute/subscript access on a slot itself.  Slot
    Phase 19 D19-02: the name `frozenset` is protected like a
    slot -- any module-level binding of it (def/class/import/
    assign/walrus/for/with/except/match/type-alias, global
    declaration, attribute/subscript store) refuses, since a
    shadowed frozenset desynchronises the parsed revoked set
    from the runtime one.  Slot
    literals must be exactly immutable: PINNED_PUBKEYS_HEX
    a tuple literal, REVOKED_KEY_IDS frozenset(...) of a
    tuple/set literal -- list/set literals refuse, so an
    alias cannot mutate a slot after the assignment.
    Class-body and comprehension-target bindings are
    class/comprehension locals, not module rebinds, and
    stay allowed; the real installer uses none of the
    refused primitives anywhere (explicit os.O_NONBLOCK/
    O_NOFOLLOW access, no getattr).  A static parser still
    cannot cover all of Python (e.g. __class__ chains the
    installer legitimately uses for exc.__class__.__name__);
    this is defence-in-depth -- the shipped installer is
    hash-pinned inside both bundles and validate_real_bundle
    executes that same file.  Spaced hex is normalised like
    the installer accepts.  Malformed/non-literal slots raise
    ValueError -- verify must fail closed, not bless a key
    the installer would refuse."""
    import ast as _ast
    if installer_path is None:
        installer_path = (Path(__file__).resolve().parent.parent
                          / "installable-routes" / "installer.py")
    installer_path = Path(installer_path)
    if not installer_path.is_file():
        return None
    raw, _st = _read_capped_no_follow(
        installer_path, 2 * 1024 * 1024, "installer.py")
    try:
        tree = _ast.parse(raw.decode("utf-8"))
    except (UnicodeDecodeError, SyntaxError) as exc:
        raise ValueError(
            "installer.py unparseable (%s); refusing to verify "
            "against unreadable pin slots"
            % exc.__class__.__name__) from exc
    slot_names = ("PINNED_PUBKEYS_HEX", "REVOKED_KEY_IDS")
    # Phase 19 D19-02: `frozenset` itself is protected.  A
    # module-level def/class/import/assign rebinding it made
    # REVOKED_KEY_IDS = frozenset((...)) parse as revoked here
    # while the installer runtime evaluated it to set() -- the
    # exact desynchronisation A14-A6 exists to prevent.  Every
    # binding form refused for a slot is refused for frozenset.
    protected_names = slot_names + ("frozenset",)
    found = {}

    def refuse(name, what):
        raise ValueError(
            "installer %s %s; refusing to verify against "
            "ambiguous pin slots" % (name, what))

    # RA15A-02/R-L2: a `global` naming a slot anywhere (class
    # body executes at import; a function so declaring could
    # rebind when called) is refused outright.  Reading a
    # slot never needs the declaration.
    # RA16A-01: likewise the dynamic-rebind primitives are
    # refused in every scope -- any body may be called at
    # import (direct call, decorator, __set_name__, metaclass
    # __init__, IIFE), so "body does not execute" cannot be
    # assumed for a crafted file.  The real installer
    # contains none of these anywhere.
    _BANNED_NAMES = ("exec", "eval", "globals", "locals",
                     "vars", "compile", "__builtins__",
                     "__import__", "getattr", "setattr",
                     "delattr", "attrgetter")
    _BANNED_ATTRS = ("exec", "eval", "__dict__",
                     "__globals__", "__setattr__",
                     "__delattr__", "__getattribute__",
                     "attrgetter", "__subclasses__",
                     "__code__", "__closure__",
                     "__loader__", "__spec__", "__base__",
                     "__bases__", "__mro__", "import_module",
                     "__builtins__", "__import__",
                     "f_globals", "f_locals")
    for node in _ast.walk(tree):
        if isinstance(node, _ast.Global):
            for name in node.names:
                if name in protected_names:
                    refuse(name, "is declared global")
        elif isinstance(node, _ast.Name) and isinstance(
                node.ctx, _ast.Load) \
                and node.id in _BANNED_NAMES:
            refuse(node.id,
                   "is used somewhere in the installer "
                   "(dynamic rebind cannot be audited "
                   "statically; a called body executes at "
                   "import)")
        elif isinstance(node, _ast.Attribute):
            if node.attr in _BANNED_ATTRS:
                refuse(node.attr,
                       "is accessed somewhere in the "
                       "installer (dynamic rebind cannot "
                       "be audited statically)")
            if isinstance(node.ctx, (_ast.Store, _ast.Del)) \
                    and node.attr in protected_names:
                refuse(node.attr,
                       "is stored/deleted as an attribute "
                       "somewhere in the installer, not "
                       "one plain top-level assignment")
        elif isinstance(node, _ast.Subscript):
            if isinstance(node.ctx, (_ast.Store, _ast.Del)) \
                    and isinstance(node.slice,
                                   _ast.Constant) \
                    and node.slice.value in protected_names:
                refuse(node.slice.value,
                       "is stored/deleted by subscript "
                       "somewhere in the installer, not "
                       "one plain top-level assignment")
        elif isinstance(node, _ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in (
                        "builtins", "importlib",
                        "ctypes", "gc", "operator"):
                    refuse(alias.name,
                           "is imported somewhere in the "
                           "installer (dynamic import cannot "
                           "be audited statically)")
        elif isinstance(node, _ast.ImportFrom):
            if (node.module or "").split(".")[0] in (
                    "builtins", "importlib", "ctypes", "gc",
                    "operator"):
                refuse(node.module,
                       "is imported somewhere in the "
                       "installer (dynamic import cannot "
                       "be audited statically)")
            for alias in node.names:
                if alias.name in _BANNED_NAMES:
                    refuse(alias.name,
                           "is imported somewhere in the "
                           "installer (dynamic rebind cannot "
                           "be audited statically)")
        elif isinstance(node, _ast.Call) and isinstance(
                node.func, _ast.Name) \
                and node.func.id == "getattr" \
                and len(node.args) >= 2 and isinstance(
                    node.args[1], _ast.Constant) \
                and node.args[1].value in (
                    _BANNED_NAMES + _BANNED_ATTRS
                    + protected_names):
            refuse(str(node.args[1].value),
                   "is fetched via getattr somewhere in "
                   "the installer (dynamic rebind cannot "
                   "be audited statically)")

    def target_names(target):
        if isinstance(target, _ast.Name):
            return [target.id]
        if isinstance(target, _ast.Starred):
            return target_names(target.value)
        if isinstance(target, (_ast.Tuple, _ast.List)):
            names = []
            for elt in target.elts:
                names += target_names(elt)
            return names
        return []

    # RA16A-01: module-executed scope additionally refuses
    # getattr/importlib/builtins by name (dynamic-import
    # spellings __import__('builtins').exec,
    # getattr(__import__('builtins'), 'exec'),
    # importlib.import_module('builtins').exec); Phase 17
    # FIX1 refuses getattr in every scope above and the
    # real installer contains none.
    _DANGEROUS = ("exec", "eval", "globals", "locals",
                  "vars", "__builtins__", "__import__",
                  "getattr", "setattr", "delattr",
                  "importlib", "builtins", "compile")

    def walk_expr(node):
        """Refuse rebind forms in an expression that executes
        at import time (module/class scope, decorator, default,
        annotation, comprehension)."""
        if node is None:
            return
        if isinstance(node, _ast.Lambda):
            # Defaults execute at def time; the body does not.
            for default in node.args.defaults + \
                    node.args.kw_defaults:
                walk_expr(default)
            return
        if isinstance(node, _ast.NamedExpr):
            if isinstance(node.target, _ast.Name) and \
                    node.target.id in protected_names:
                refuse(node.target.id,
                       "is rebound by a walrus assignment, "
                       "not one plain top-level assignment")
            walk_expr(node.value)
            return
        if isinstance(node, _ast.Name):
            if isinstance(node.ctx, _ast.Load) and \
                    node.id in _DANGEROUS:
                refuse(node.id,
                       "is used in module-executed scope "
                       "(exec/eval/globals-style rebind "
                       "cannot be audited statically)")
            return
        if isinstance(node, _ast.Attribute):
            if isinstance(node.ctx, (_ast.Store, _ast.Del)) \
                    and node.attr in protected_names:
                refuse(node.attr,
                       "is stored/deleted as an attribute, "
                       "not one plain top-level assignment")
            # RA16A-01: any attribute access on a slot in
            # executed scope (PINNED_PUBKEYS_HEX.append(...),
            # REVOKED_KEY_IDS.add(...)) refuses; the exact
            # immutable literals below make alias mutation
            # impossible at runtime as well.
            if isinstance(node.value, _ast.Name) and \
                    node.value.id in slot_names:
                refuse(node.value.id,
                       "is accessed via attribute %s in "
                       "module-executed scope, not one "
                       "plain top-level assignment"
                       % node.attr)
            if node.attr in ("exec", "eval"):
                refuse(node.attr,
                       "is used in module-executed scope "
                       "(exec/eval/globals-style rebind "
                       "cannot be audited statically)")
            walk_expr(node.value)
            return
        if isinstance(node, _ast.Subscript):
            if isinstance(node.ctx, (_ast.Store, _ast.Del)) \
                    and isinstance(node.slice, _ast.Constant) \
                    and node.slice.value in protected_names:
                refuse(node.slice.value,
                       "is stored/deleted by subscript, not "
                       "one plain top-level assignment")
            if isinstance(node.ctx, (_ast.Store, _ast.Del)) \
                    and isinstance(node.value, _ast.Name) \
                    and node.value.id in slot_names:
                refuse(node.value.id,
                       "is stored/deleted by subscript in "
                       "module-executed scope, not one "
                       "plain top-level assignment")
            walk_expr(node.value)
            walk_expr(node.slice)
            return
        if isinstance(node, _ast.Call):
            if isinstance(node.func, _ast.Name) and \
                    node.func.id in ("setattr", "delattr"):
                for arg in node.args:
                    if isinstance(arg, _ast.Constant) and \
                            arg.value in protected_names:
                        refuse(arg.value,
                               "is set/deleted via %s, not one "
                               "plain top-level assignment"
                               % node.func.id)
            walk_expr(node.func)
            for arg in node.args:
                walk_expr(arg)
            for keyword in node.keywords:
                walk_expr(keyword.value)
            return
        if isinstance(node, (_ast.ListComp, _ast.SetComp,
                             _ast.DictComp,
                             _ast.GeneratorExp)):
            # Targets are comprehension locals (no module
            # rebind); iterables/conditions/element execute,
            # and a walrus there binds the module scope.
            for gen in node.generators:
                walk_expr(gen.iter)
                for cond in gen.ifs:
                    walk_expr(cond)
            if isinstance(node, _ast.DictComp):
                walk_expr(node.key)
                walk_expr(node.value)
            else:
                walk_expr(node.elt)
            return
        for child in _ast.iter_child_nodes(node):
            if isinstance(child, _ast.expr):
                walk_expr(child)
            elif isinstance(child, _ast.keyword):
                walk_expr(child.value)

    def walk_signature(node):
        """Decorators/defaults/annotations execute at def
        time even though the body does not."""
        for decorator in node.decorator_list:
            walk_expr(decorator)
        args = node.args
        for arg in (list(args.posonlyargs) + list(args.args)
                    + list(args.kwonlyargs)
                    + [args.vararg, args.kwarg]):
            if arg is not None:
                walk_expr(arg.annotation)
        for default in args.defaults + args.kw_defaults:
            walk_expr(default)
        walk_expr(node.returns)
        for param in getattr(node, "type_params", []) or []:
            walk_expr(getattr(param, "bound", None))
            walk_expr(getattr(param, "default", None))

    def walk_pattern(node, namespace):
        for child in _ast.walk(node):
            bound = getattr(child, "name", None)
            if namespace == "module" and isinstance(
                    child, (_ast.MatchAs, _ast.MatchStar)) \
                    and bound in protected_names:
                refuse(bound,
                       "is bound by a match pattern, not one "
                       "plain top-level assignment")
            if namespace == "module" and isinstance(
                    child, _ast.MatchMapping) and \
                    child.rest in protected_names:
                refuse(child.rest,
                       "is bound by a match pattern, not one "
                       "plain top-level assignment")
            if isinstance(child, _ast.MatchValue):
                walk_expr(child.value)
            elif isinstance(child, _ast.MatchClass):
                walk_expr(child.cls)

    def walk_stmt(node, top_level, namespace):
        module = namespace == "module"
        if isinstance(node, (_ast.FunctionDef,
                             _ast.AsyncFunctionDef)):
            if module and node.name in protected_names:
                refuse(node.name,
                       "is rebound by a function definition, "
                       "not one plain top-level assignment")
            walk_signature(node)
            # Body bindings are locals; the all-scope
            # RA16A-01 primitive scan above covers a body
            # that a module-level call/decorator runs.
            return
        if isinstance(node, _ast.ClassDef):
            if module and node.name in protected_names:
                refuse(node.name,
                       "is rebound by a class definition, "
                       "not one plain top-level assignment")
            for decorator in node.decorator_list:
                walk_expr(decorator)
            for base in node.bases:
                walk_expr(base)
            for keyword in node.keywords:
                walk_expr(keyword.value)
            for param in getattr(node, "type_params",
                                 []) or []:
                walk_expr(getattr(param, "bound", None))
                walk_expr(getattr(param, "default", None))
            for stmt in node.body:
                # Class body executes at import; its plain
                # bindings are class attributes, not module
                # rebinds (global naming a slot already
                # refused above).
                walk_stmt(stmt, False, "class")
            return
        if isinstance(node, _ast.Assign):
            names = []
            for target in node.targets:
                names += target_names(target)
            if module and "frozenset" in names:
                refuse("frozenset",
                       "is rebound by assignment; the "
                       "REVOKED_KEY_IDS frozenset(...) literal "
                       "cannot be trusted statically")
            hits = [n for n in names if n in slot_names]
            walk_expr(node.value)
            for target in node.targets:
                if not isinstance(target, _ast.Name):
                    walk_expr(target)
            if module and hits:
                plain = top_level and len(node.targets) == 1 \
                    and isinstance(node.targets[0], _ast.Name) \
                    and len(hits) == 1 \
                    and hits[0] not in found
                if not plain:
                    refuse(hits[0],
                           "is assigned more than once or not "
                           "as one plain top-level assignment")
                value = node.value
                # RA16A-01: exact immutable literal types
                # only.  A list/set literal normalised like
                # tuple/frozenset here while .append/.add
                # (directly or via an alias) pinned/revoked
                # at runtime; tuple/frozenset cannot be
                # mutated through any alias.
                if hits[0] == "PINNED_PUBKEYS_HEX":
                    if not isinstance(value, _ast.Tuple):
                        refuse(hits[0],
                               "is not a tuple literal "
                               "(mutable/non-literal slot "
                               "refused)")
                else:
                    if not (isinstance(value, _ast.Call)
                            and isinstance(value.func,
                                           _ast.Name)
                            and value.func.id == "frozenset"
                            and not value.keywords
                            and len(value.args) <= 1
                            and (not value.args
                                 or isinstance(
                                     value.args[0],
                                     (_ast.Tuple, _ast.Set)))):
                        refuse(hits[0],
                               "is not a frozenset(...) "
                               "literal (mutable/non-literal "
                               "slot refused)")
                    value = value.args[0] if value.args \
                        else _ast.Tuple(elts=[],
                                        ctx=_ast.Load())
                try:
                    found[hits[0]] = _ast.literal_eval(value)
                except (ValueError, SyntaxError) as exc:
                    raise ValueError(
                        "installer %s is not a plain "
                        "literal; refusing to verify "
                        "against unparseable pin slots"
                        % hits[0]) from exc
            return
        if isinstance(node, (_ast.AugAssign, _ast.AnnAssign)):
            hits = [n for n in target_names(node.target)
                    if n in protected_names]
            if module and hits:
                refuse(hits[0],
                       "uses %s, not one plain top-level "
                       "assignment" % node.__class__.__name__)
            if not isinstance(node.target, _ast.Name):
                walk_expr(node.target)
            walk_expr(getattr(node, "value", None))
            walk_expr(getattr(node, "annotation", None))
            return
        if isinstance(node, _ast.Delete):
            for target in node.targets:
                hits = [n for n in target_names(target)
                        if n in protected_names]
                if module and hits:
                    refuse(hits[0],
                           "is deleted at module level, not "
                           "one plain top-level assignment")
                if not isinstance(target, _ast.Name):
                    walk_expr(target)
            return
        if isinstance(node, _ast.Import):
            if module:
                for alias in node.names:
                    bound = alias.asname or \
                        alias.name.split(".")[0]
                    if bound in protected_names:
                        refuse(bound,
                               "is bound by an import, not one "
                               "plain top-level assignment")
            return
        if isinstance(node, _ast.ImportFrom):
            if module:
                for alias in node.names:
                    if alias.name == "*":
                        refuse("PINNED_PUBKEYS_HEX/"
                               "REVOKED_KEY_IDS",
                               "could be bound by a star "
                               "import, not one plain "
                               "top-level assignment")
                    bound = alias.asname or alias.name
                    if bound in protected_names:
                        refuse(bound,
                               "is bound by a from-import, not "
                               "one plain top-level assignment")
            return
        if isinstance(node, (_ast.For, _ast.AsyncFor)):
            hits = [n for n in target_names(node.target)
                    if n in protected_names]
            if module and hits:
                refuse(hits[0],
                       "is bound by a for target, not one "
                       "plain top-level assignment")
            if not isinstance(node.target, _ast.Name):
                walk_expr(node.target)
            walk_expr(node.iter)
            for stmt in node.body + node.orelse:
                walk_stmt(stmt, False, namespace)
            return
        if isinstance(node, (_ast.With, _ast.AsyncWith)):
            for item in node.items:
                walk_expr(item.context_expr)
                if item.optional_vars is not None:
                    hits = [n for n in target_names(
                        item.optional_vars)
                        if n in protected_names]
                    if module and hits:
                        refuse(hits[0],
                               "is bound by a with target, not "
                               "one plain top-level assignment")
                    if not isinstance(item.optional_vars,
                                      _ast.Name):
                        walk_expr(item.optional_vars)
            for stmt in node.body:
                walk_stmt(stmt, False, namespace)
            return
        if isinstance(node, _ast.Match):
            walk_expr(node.subject)
            for case in node.cases:
                walk_pattern(case.pattern, namespace)
                walk_expr(case.guard)
                for stmt in case.body:
                    walk_stmt(stmt, False, namespace)
            return
        type_alias = getattr(_ast, "TypeAlias", None)
        if type_alias is not None and isinstance(
                node, type_alias):
            if module and node.name.id in protected_names:
                refuse(node.name.id,
                       "is bound by a type alias, not one "
                       "plain top-level assignment")
            walk_expr(node.value)
            return
        # Compound/other statements (If/Try/While/Expr/...):
        # bodies and expressions execute at import time.
        for child in _ast.iter_child_nodes(node):
            if isinstance(child, _ast.stmt):
                walk_stmt(child, False, namespace)
            elif isinstance(child, _ast.expr):
                walk_expr(child)
            elif isinstance(child, _ast.ExceptHandler):
                if module and child.name in protected_names:
                    refuse(child.name,
                           "is bound by an except target, not "
                           "one plain top-level assignment")
                walk_expr(child.type)
                for stmt in child.body:
                    walk_stmt(stmt, False, namespace)

    for stmt in tree.body:
        walk_stmt(stmt, True, "module")
    if set(found) != set(slot_names):
        raise ValueError("installer pin slots missing; refusing "
                         "to verify without them")
    pinned, revoked = (found["PINNED_PUBKEYS_HEX"],
                       found["REVOKED_KEY_IDS"])

    def normalised(value, pattern):
        # RA16A-01: tuple (pinned) / tuple-or-set literal
        # inside frozenset(...) (revoked) only; list and
        # bare set values never reach here and refuse.
        if isinstance(value, str) or not isinstance(
                value, (tuple, set)):
            return None
        out = []
        for item in value:
            if not isinstance(item, str):
                return None
            compact = re.sub(r"\s", "", item).lower()
            if not re.fullmatch(pattern, compact):
                return None
            out.append(compact)
        return out

    pinned_norm = normalised(pinned, r"[0-9a-f]{64}")
    if pinned_norm is None:
        raise ValueError("installer PINNED_PUBKEYS_HEX malformed; "
                         "refusing to verify")
    revoked_norm = normalised(revoked, r"[0-9a-f]{16}")
    if revoked_norm is None:
        raise ValueError("installer REVOKED_KEY_IDS malformed; "
                         "refusing to verify")
    return (tuple(pinned_norm), frozenset(revoked_norm))


def check_signature(sig, zip_path, expected_pub=None,
                    expected_fingerprint=None):
    """(ok, reason).  expected_pub (bytes) / expected_fingerprint
    (grouped sha256 of the public key) is the out-of-band pin;
    without either, a valid signature only proves the envelope
    is self-consistent, which the reason states -- unless the
    installer's embedded pin slot names the key.  A14-A6: a
    revoked key, or a key outside a non-empty embedded pin
    slot, refuses here exactly as the installer refuses it."""
    # Phase 15 D-L5: caller-input errors name the input, they
    # are not envelope errors.
    if expected_pub is not None and (
            not isinstance(expected_pub, (bytes, bytearray))
            or len(expected_pub) != 32):
        return False, ("expected_pub caller input malformed: "
                       "must be 32-byte public key bytes")
    if expected_fingerprint is not None:
        # Phase 19 D19-11: a malformed fingerprint string was
        # reported as "malformed signature envelope" by the
        # generic handler below; name the caller input.
        if not isinstance(expected_fingerprint, str):
            return False, ("expected_fingerprint caller input "
                           "malformed: must be a grouped-hex "
                           "string")
        try:
            normalise_fingerprint(expected_fingerprint)
        except ValueError:
            return False, ("expected_fingerprint caller input "
                           "malformed: must be 64 hex chars "
                           "(grouped sha256 of the public key)")
    try:
        if not isinstance(sig, dict) or set(sig) != {
                "format", "alg", "key_id", "public_key_b64",
                "bundle", "bundle_sha256", "manifest_sha256",
                "release_counter", "signature_b64"} \
                or type(sig.get("format")) is not int \
                or sig.get("format") != SIG_FORMAT \
                or sig.get("alg") != "ed25519" \
                or not all(isinstance(sig.get(k), str) for k in (
                    "key_id", "public_key_b64", "bundle",
                    "bundle_sha256", "manifest_sha256",
                    "signature_b64")):
            return False, "unknown/malformed signature envelope"
        pub = base64.b64decode(sig["public_key_b64"], validate=True)
        raw_sig = base64.b64decode(sig["signature_b64"],
                                   validate=True)
        if len(pub) != 32 or len(raw_sig) != 64:
            return False, "key/signature length malformed"
        if sig.get("key_id") != key_id(pub):
            return False, "key_id does not match embedded public key"
        # A14-A6: installer embedded pin/revocation slots.
        try:
            slots = _installer_pin_slots()
        except ValueError as exc:
            return False, str(exc)
        embedded_pinned = False
        if slots is None:
            slots_note = ("; installer pin/revocation NOT "
                          "checked (installer.py not beside "
                          "signing tool; pin-consistency only)")
        else:
            pinned_hex, revoked_ids = slots
            if key_id(pub) in revoked_ids:
                return False, (
                    "key %s is REVOKED in installer "
                    "REVOKED_KEY_IDS; the installer would "
                    "refuse this signature" % key_id(pub))
            if pinned_hex and pub.hex() not in pinned_hex:
                return False, (
                    "public key %s is not in installer "
                    "PINNED_PUBKEYS_HEX; the installer would "
                    "refuse this signature" % key_id(pub))
            embedded_pinned = bool(pinned_hex)
            slots_note = ("; installer pin/revocation slots "
                          "checked (%s)"
                          % ("key is embedded-pinned"
                             if embedded_pinned else
                             "slots empty, UNSIGNED era"))
        if expected_pub is not None and pub != expected_pub:
            return False, ("public key %s != trusted key %s "
                           "(fingerprint %s)"
                           % (key_id(pub), key_id(expected_pub),
                              fingerprint(pub)))
        if expected_fingerprint is not None and \
                normalise_fingerprint(expected_fingerprint) != \
                hashlib.sha256(pub).hexdigest():
            return False, ("fingerprint %s != pinned fingerprint"
                           % fingerprint(pub))
        try:
            bundle, bsha, msha = bundle_identity(zip_path)
        except Exception as exc:
            return False, ("bundle identity refused: %s%s"
                           % (exc, slots_note))
        if _bundle_version(bundle) is not None:
            try:
                validate_real_bundle(zip_path, bundle,
                                     expected_sha256=bsha)
            except ValueError as exc:
                # AB14-01/D-L1: standalone (no installer beside
                # the tool) this is the installer-missing
                # refusal, named as such with the NOT-checked
                # label -- never "malformed envelope", and
                # never silently blessed.
                return False, ("real bundle validation "
                               "refused: %s%s" % (exc, slots_note))
        for field, want in (("bundle", bundle),
                            ("bundle_sha256", bsha),
                            ("manifest_sha256", msha)):
            if sig.get(field) != want:
                return False, ("%s mismatch: signature is for %r, "
                               "bundle is %r (transplant/tamper)"
                               % (field, sig.get(field), want))
        counter = sig.get("release_counter")
        if not isinstance(counter, int) \
                or isinstance(counter, bool) or counter < 0 \
                or counter > MAX_RELEASE_COUNTER:
            return False, "release_counter malformed"
        payload = signed_payload(bundle, bsha, msha, counter)
        if not verify(pub, payload, raw_sig):
            return False, "Ed25519 signature does not verify"
        if expected_pub is None and expected_fingerprint is None \
                and not embedded_pinned:
            return True, ("signature valid for key %s but NO "
                          "trusted key was pinned: this proves "
                          "self-consistency only, not authenticity. "
                          "Compare fingerprint %s out-of-band.%s"
                          % (key_id(pub), fingerprint(pub),
                             slots_note))
        if expected_pub is None and expected_fingerprint is None:
            return True, ("signature valid; bundle authenticated "
                          "by installer-embedded pinned key %s, "
                          "release_counter %d%s"
                          % (key_id(pub), counter, slots_note))
        return True, ("signature valid; bundle authenticated by "
                      "trusted key %s, release_counter %d%s"
                      % (key_id(pub), counter, slots_note))
    except Exception as exc:
        return False, "malformed signature envelope (%s)" % \
            exc.__class__.__name__


# --- CLI ----------------------------------------------------------
def _read_seed(path):
    # A12-M1 FIX1: no symlink, capped actual read, and the
    # seed file must not be group/world-accessible (a 0644
    # seed is a leaked seed; chmod 600 or regenerate).
    data, st = _read_capped_no_follow(path, 4096,
                                      "private key file")
    if st.st_mode & 0o077:
        raise ValueError(
            "private key file %s is group/world-accessible "
            "(mode %o); refusing -- chmod 600 it (and treat "
            "the seed as exposed if it was ever shared)"
            % (path, st.st_mode & 0o777))
    # Accept raw 32-byte seed or hex text.
    if len(data) == 32:
        return data
    text = data.decode().strip()
    seed = bytes.fromhex(text)
    if len(seed) != 32:
        raise ValueError("private key file must hold a 32-byte seed")
    return seed


def _read_pub(text):
    """--pubkey value: 64-hex, base64, pin JSON file, or a file
    containing hex/base64.  Symlink/oversized files refuse."""
    p = Path(text)
    if os.path.lexists(p):
        raw, _st = _read_capped_no_follow(p, 4096,
                                          "--pubkey file")
        text = raw.decode(errors="replace").strip()
    text = text.strip()
    if text.startswith("{"):
        pin = _parse_json_no_dup(text.encode(), "pubkey pin")
        if not isinstance(pin, dict) or set(pin) != {
                "format", "kind", "key_id", "public_key_hex",
                "fingerprint"} or type(pin.get("format")) is not int \
                or pin.get("format") != 1 \
                or pin.get("kind") != "mdeck-pubkey-pin" \
                or not all(isinstance(pin.get(k), str) for k in (
                    "key_id", "public_key_hex", "fingerprint")):
            raise ValueError("malformed pubkey pin file")
        raw = bytes.fromhex(re.sub(r"\s", "",
                                   str(pin["public_key_hex"])))
        if len(raw) != 32 or pin["key_id"] != key_id(raw) \
                or normalise_fingerprint(pin["fingerprint"]) \
                != hashlib.sha256(raw).hexdigest():
            raise ValueError("pubkey pin internally inconsistent")
        return raw
    compact = re.sub(r"\s", "", text)
    try:
        raw = bytes.fromhex(compact)
        if len(raw) == 32:
            return raw
    except ValueError:
        pass
    raw = base64.b64decode(compact, validate=True)
    if len(raw) != 32:
        raise ValueError("public key must be 32 bytes")
    return raw


def _write_new_json(path, obj, what):
    p = Path(path)
    if os.path.lexists(p):
        raise ValueError("%s %s exists; never silently replace"
                         % (what, p))
    tmp = p.with_name(p.name + ".tmp")
    if os.path.lexists(tmp):
        raise ValueError("stale temp %s exists" % tmp)
    # A12-M1 FIX1: O_EXCL|O_NOFOLLOW temp -- a pre-seeded
    # .tmp symlink is refused, never followed/truncated.
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(tmp, flags, 0o644)
    try:
        with os.fdopen(fd, "w") as fh:
            fh.write(json.dumps(obj, indent=1, sort_keys=True)
                     + "\n")
            fh.flush()
            os.fsync(fh.fileno())
    except BaseException:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise
    # Phase 19 D19-11: os.replace(tmp, p) silently overwrote a
    # destination created between the existence check above
    # and the replace, despite the "never silently replace"
    # refusal.  Hard-link instead: link(2) fails with
    # FileExistsError if the destination appeared, and the
    # destination appears atomically with complete contents.
    # No replace fallback -- a filesystem without hard links
    # refuses rather than racing.
    try:
        os.link(tmp, p)
    except FileExistsError:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise ValueError(
            "%s %s exists; never silently replace" % (what, p))
    except OSError as exc:
        try:
            tmp.unlink()
        except OSError:
            pass
        raise ValueError(
            "%s %s could not be created without replacing "
            "(hard-link refused: %s); refusing"
            % (what, p, exc.__class__.__name__))
    try:
        tmp.unlink()
    except OSError:
        pass
    # D20-07: fsync the parent directory so the link (and
    # temp unlink) survive a power loss, not just the file
    # contents fsynced above.
    _fsync_dir(p)
    return p


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="mdeck-sign",
        description="Ed25519 bundle signing rehearsal/host tool. "
                    "Current MDeck bundles are UNSIGNED; a "
                    "signature authenticates only against a "
                    "public key fingerprint verified out-of-band.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keygen", help="create a NEW keypair "
                       "(refuses paths inside the project tree)")
    k.add_argument("--out", required=True,
                   help="private seed file to create (0600, "
                        "outside the project tree)")
    k.add_argument("--pin-out",
                   help="also write the public pin JSON here "
                        "(safe to publish; refuses overwrite)")
    pn = sub.add_parser("pin", help="write a public pin JSON "
                        "for an existing public key")
    pn.add_argument("--pubkey",
                    help="public key hex/base64/file")
    pn.add_argument("--key",
                    help="private seed file to derive the pin "
                         "from (recovery when keygen --pin-out "
                         "failed after writing the seed)")
    pn.add_argument("--out", required=True)
    s = sub.add_parser("sign", help="sign a bundle zip")
    s.add_argument("--key", required=True)
    s.add_argument("--bundle", required=True)
    s.add_argument("--release-counter", type=int, required=True,
                   help="monotonic counter; never reuse/decrease "
                        "for a later release")
    s.add_argument("--out", help="default <bundle>.sig.json")
    s.add_argument("--counter-state",
                   help="refuse counter reuse/decrease for "
                        "this key and record the new counter")
    v = sub.add_parser("verify", help="verify <bundle>.sig.json")
    v.add_argument("--bundle", required=True)
    v.add_argument("--signature", help="default <bundle>.sig.json")
    v.add_argument("--pubkey",
                   help="trusted public key (hex/base64/pin "
                        "file) pinned out-of-band; without a "
                        "pin verify proves self-consistency only")
    v.add_argument("--fingerprint",
                   help="trusted fingerprint (grouped sha256 "
                        "of the public key) instead of --pubkey")
    args = ap.parse_args(argv)
    try:
        if args.cmd == "keygen":
            out = Path(args.out).resolve()
            if PROJECT_ROOT is None:
                print("REFUSED: standalone signing tool: "
                      "project tree unknown (this copy is not "
                      "in framework/signing/ of an MDeck tree), "
                      "so in-tree key placement cannot be "
                      "checked; run keygen from the project "
                      "tree with --out outside it",
                      file=sys.stderr)
                return 2
            if out == PROJECT_ROOT or \
                    PROJECT_ROOT in out.parents:
                print("REFUSED: private key must not live inside "
                      "the project tree (%s); pick a path outside "
                      "it, ideally encrypted/offline storage"
                      % PROJECT_ROOT, file=sys.stderr)
                return 2
            if out.exists():
                print("REFUSED: %s exists; never overwrite a key"
                      % out, file=sys.stderr)
                return 2
            if args.pin_out:
                # D20-07: validate the pin destination BEFORE
                # writing the seed.  Previously a pin failure
                # (race-created pin, unwritable dir, stale
                # temp) orphaned a seed with no pin, keygen
                # refused to re-run over it, and no command
                # derived a pin from an existing seed.
                pin_path = Path(args.pin_out)
                pin_tmp = pin_path.with_name(
                    pin_path.name + ".tmp")
                if os.path.lexists(pin_path):
                    print("REFUSED: pin file %s exists; never "
                          "overwrite a pin" % args.pin_out,
                          file=sys.stderr)
                    return 2
                if pin_path.resolve() == out:
                    print("REFUSED: pin file %s is the seed "
                          "path; pick a different pin path"
                          % args.pin_out, file=sys.stderr)
                    return 2
                if os.path.lexists(pin_tmp):
                    print("REFUSED: stale pin temp %s exists; "
                          "inspect it before keygen"
                          % pin_tmp, file=sys.stderr)
                    return 2
                pin_parent = pin_path.parent
                if not pin_parent.is_dir() or not os.access(
                        pin_parent, os.W_OK | os.X_OK):
                    print("REFUSED: pin directory %s is not a "
                          "writable directory; fix it before "
                          "keygen so no seed is orphaned"
                          % pin_parent, file=sys.stderr)
                    return 2
            seed = secrets.token_bytes(32)
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            fd = os.open(out, flags, 0o600)
            with os.fdopen(fd, "w") as fh:
                fh.write(seed.hex() + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            _fsync_dir(out)   # D20-07: seed entry durable
            pub = public_key(seed)
            print("private seed: %s (0600, back it up offline; "
                  "losing it = new key + manual re-trust)" % out)
            print("public key hex: %s" % pub.hex())
            print("key_id: %s" % key_id(pub))
            print("fingerprint (publish out-of-band): %s"
                  % fingerprint(pub))
            if args.pin_out:
                try:
                    _write_new_json(args.pin_out,
                                    pin_dict(pub), "pin file")
                except Exception as exc:
                    # Race after the pre-check: the seed is
                    # NOT orphaned -- name the exact recovery.
                    print("ERROR: pin write failed (%s: %s); "
                          "the seed at %s is valid -- derive "
                          "the pin with: pin --key %s --out %s"
                          % (exc.__class__.__name__, exc, out,
                             out, args.pin_out),
                          file=sys.stderr)
                    return 2
                print("pin file: %s (public data, publish it "
                      "with the fingerprint)" % args.pin_out)
            print("NOTE: bundles signed with this key are "
                  "authentic only to someone who pinned this "
                  "fingerprint through a trusted channel.")
            print("Ceremony next steps (the maintainer): back the seed up "
                  "offline/sealed, publish the fingerprint "
                  "out-of-band, then a version bump embeds the "
                  "public key in installer PINNED_PUBKEYS_HEX. "
                  "Until then bundles stay UNSIGNED.")
            return 0
        if args.cmd == "pin":
            if bool(args.pubkey) == bool(args.key):
                print("REFUSED: pin needs exactly one of "
                      "--pubkey or --key (seed file)",
                      file=sys.stderr)
                return 2
            # D20-07 seed->pin recovery path.
            pub = public_key(_read_seed(args.key)) \
                if args.key else _read_pub(args.pubkey)
            _write_new_json(args.out, pin_dict(pub), "pin file")
            print("pin file: %s (key %s, fingerprint %s)"
                  % (args.out, key_id(pub), fingerprint(pub)))
            return 0
        if args.cmd == "sign":
            seed = _read_seed(args.key)
            pub = public_key(seed)
            # A12-L3 FIX1: a REAL mdeck-suite bundle signs only
            # at/above the current version, under its released
            # filename, with counter-state memory.  Synthetic
            # bundles remain signable for rehearsal/tests and
            # are labelled as such.
            bundle_name, _bsha, _msha = bundle_identity(
                args.bundle)
            version = _bundle_version(bundle_name)
            if version is not None:
                if version < MIN_SIGNABLE_VERSION:
                    print("REFUSED: %s is superseded; signing "
                          "it would resurrect a retired "
                          "release (current %s)"
                          % (bundle_name,
                             "%d.%d.%d-rc%d"
                             % MIN_SIGNABLE_VERSION),
                          file=sys.stderr)
                    return 2
                if Path(args.bundle).name != \
                        bundle_name + ".zip":
                    print("REFUSED: bundle filename %r != "
                          "manifest bundle %r"
                          % (Path(args.bundle).name,
                             bundle_name + ".zip"),
                          file=sys.stderr)
                    return 2
                if not args.counter_state:
                    print("REFUSED: signing a real bundle "
                          "requires --counter-state (counter "
                          "reuse/decrease must be impossible, "
                          "not just discouraged)",
                          file=sys.stderr)
                    return 2
            else:
                print("NOTE: synthetic bundle %r -- rehearsal "
                      "signature only, not a release"
                      % bundle_name, file=sys.stderr)
            out = Path(args.out or (args.bundle + ".sig.json"))
            # R-A1 FIX2 ordering: pre-check the envelope
            # destination, then CLAIM the counter in
            # counter-state, then write the envelope.  A
            # pre-seeded state temp refuses with no envelope
            # written (counter not reusable afterwards); a
            # failed envelope write burns the counter.
            if os.path.lexists(out) or os.path.lexists(
                    out.with_name(out.name + ".tmp")):
                print("REFUSED: signature envelope %s (or its "
                      "temp) exists; never silently replace"
                      % out, file=sys.stderr)
                return 2
            sig = make_signature(seed, args.bundle,
                                 args.release_counter)
            if args.counter_state:
                write_counter_state(args.counter_state, pub,
                                    args.release_counter,
                                    sig["bundle"])
                print("counter-state claimed: %s (counter "
                      "burned if envelope write fails)"
                      % args.counter_state)
            _write_new_json(out, sig, "signature envelope")
            print("signed %s -> %s (key %s, release_counter %d)"
                  % (sig["bundle"], out, sig["key_id"],
                     sig["release_counter"]))
            return 0
        sig_path = Path(args.signature
                        or (args.bundle + ".sig.json"))
        if not os.path.lexists(sig_path):
            print("UNSIGNED: no signature file %s; authenticity "
                  "is the out-of-band sha256 only" % sig_path)
            return 3
        raw, _st = _read_capped_no_follow(
            sig_path, 65536, "signature envelope")
        sig = _parse_json_no_dup(raw, "signature envelope")
        expected = _read_pub(args.pubkey) if args.pubkey else None
        ok, reason = check_signature(
            sig, args.bundle, expected,
            expected_fingerprint=args.fingerprint)
        print(("OK: " if ok else "REFUSED: ") + reason)
        return 0 if ok else 2
    except Exception as exc:
        print("ERROR: %s: %s" % (exc.__class__.__name__, exc),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
