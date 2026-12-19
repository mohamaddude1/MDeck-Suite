# Bundle signing (Phase 15, pin-ready, still UNSIGNED)

`mdeck_sign.py` implements the Ed25519 design in
`docs/signed-updates.md` on the PC: `keygen` / `pin` / `sign` /
`verify`, pure stdlib, RFC 8032. The bundle installer carries a
verify-only copy and accepts `--signature <bundle>.sig.json`
plus a pin: `--pubkey <hex|base64|pin-file>` or
`--pinned-fingerprint <grouped fingerprint>`, and
`--counter-state <file>` anti-downgrade memory.

Honest state: **no release key exists and current bundles
(9.3.17-rc1 slim 8,913,996 B/120 + full 18,689,911 B/215) are UNSIGNED.** The embedded pin slot in
the installer (`PINNED_PUBKEYS_HEX`) is empty and
`REVOKED_KEY_IDS` is empty. Authenticity today is the
out-of-band sha256. A signature only authenticates against a
public-key fingerprint the maintainer pinned through a trusted channel;
signing with a fresh rehearsal key proves the mechanism, not
authenticity, and the tools say so. `keygen` refuses to write
a private key inside this project tree or over an existing
file; pin files are public data and refuse overwrite too.
Phase 12 FIX1: seed files must be 0600 (group/world-accessible
seeds refuse), symlinks/oversized/duplicate-JSON-key files
refuse everywhere, temps are O_EXCL|O_NOFOLLOW, counters are
bounded, and signing a real mdeck-suite bundle requires its
released filename, current version and `--counter-state`
(superseded bundles refuse to sign).
Phase 12 FIX2 (R-A1/R-A2/R-A8): a real-named bundle must pass
the installer's own `load_bundle` validation (exact version,
allowlists, exact attribution labels, every file hash) before
signing or verifying -- a crafted manifest with symlink/FIFO/
traversal entries refuses; entry types/names and local-vs-
central zip headers are strict for every bundle; all reads
are FIFO-safe (O_NONBLOCK + fstat); the counter is claimed
in counter-state BEFORE the envelope is written.

## Rehearsal (throwaway key, outside the repo, delete after)

    python3 framework/signing/mdeck_sign.py keygen \
        --out /tmp/rehearsal.key --pin-out /tmp/pin.json
    python3 framework/signing/mdeck_sign.py sign \
        --key /tmp/rehearsal.key \
        --bundle framework/installable-routes/dist/mdeck-suite-9.3.17-rc1-slim.zip \
        --release-counter 1 --out /tmp/bundle.sig.json \
        --counter-state /tmp/counter.json
    python3 framework/signing/mdeck_sign.py verify \
        --bundle framework/installable-routes/dist/mdeck-suite-9.3.17-rc1-slim.zip \
        --signature /tmp/bundle.sig.json --pubkey /tmp/pin.json
    # or: --fingerprint "<grouped fingerprint from keygen>"

Installer side, same pin:

    python3 framework/installable-routes/installer.py \
        --bundle <zip> --plugins <copy> --backup <dir> \
        --gateway <ipv4> --expected-sha256 <hash> \
        --signature /tmp/bundle.sig.json \
        --pinned-fingerprint "<grouped fingerprint>" \
        --counter-state <file> --dry-run

## the maintainer's key ceremony (when the maintainer says go; not done)

1. Generate offline on the maintainer's machine, outside this tree:
   `keygen --out <encrypted/offline path> --pin-out <pin.json>`.
   Private seed is 0600; back it up sealed/offline. Losing it
   means a new key plus a manual re-trust step, never silent
   rotation. The seed never enters this repo, a bundle, the
   car, or chat.
2. Publish the grouped fingerprint + pin JSON out-of-band
   (release notes / a channel the maintainer controls). That publication
   is what makes later signatures authenticity, not the
   signature file itself.
3. Version bump (never reuse a version): fill installer
   `PINNED_PUBKEYS_HEX` with the public key hex, rebuild
   slim+full byte-identical, verify, sidecars. From that
   build, destructive installer runs refuse unsigned bundles
   and signatures from any other key; dry-run still reports
   UNSIGNED honestly for unsigned bundles.
4. Sign each release with a strictly increasing
   `--release-counter` and the sign-side `--counter-state`
   file (reuse/decrease refuses). Installers given
   `--counter-state` refuse a lower counter, or an
   unsigned/unpinned install after a signed one, unless
   `--allow-downgrade` is explicit. Rollback (recovery) is
   exempt from counter policy. `--min-release-counter N`
   pins a floor without a state file.
5. Rotation/compromise: generate the new key the same way,
   publish its fingerprint out-of-band, version-bump with
   both keys pinned during transition, then move the old
   `key_id` to `REVOKED_KEY_IDS` (revoked signatures refuse
   even when valid). Honest limit: an installer that never
   receives the revocation build cannot know.

Anti-downgrade state format (`mdeck-counter-state` v2) is
shared by signer and installer: `{format, kind, keys:
{key_id: {highest_release_counter, bundle}}}` — a per-key
map, public data, atomically replaced, malformed state
refuses rather than resetting. v1 single-key files still
read and migrate on next claim. Rotation adds a new key's
entry without erasing the old key's memory; the fingerprint
publication is the trust decision there. Backup `.done`
journals are also checked by the installer when present.
While no release key exists, counter memory is still opt-in:
a signed install without `--counter-state`/`--min-release-
counter` warns loudly that no memory will be kept.

## Phase 13 ceremony dry-run (no real key)

`ceremony_dryrun.py` rehearses the ceremony mechanics on a
synthetic bundle with a throwaway key created outside the tree
and deleted before return; `--checklist` prints the C01-C14
ceremony checklist and creates nothing. Canonical 9.3.17-rc1
slim/full are only read (hash/sidecar/unsigned) and stay
UNSIGNED. Record: `docs/phase13-signing-ceremony.md`; tests:
`framework/signing/test_ceremony_dryrun.py`. One blocking
decision it surfaces: slim+full envelopes cannot share one
release counter under one counter-state file, so the counter
allocation must be decided before a real key is generated.

## Phase 14 counter plan + dry-run hardening

`counter_plan.py --template` / `--check <plan.json>`
validates the maintainer's written C02 allocation (distinct counters +
floor/allow-downgrade sibling rule, sign-one-form, or
format-change which refuses until implemented) before any
keygen; it decides nothing and creates nothing. The dry-run
now scans recursively for stray key/pin/signature material,
pins canonical 9.3.17-rc1 size/sha256/entries in code (Phase 19 FINAL pins)
(swapped zip+sidecar fails D03), and rehearses the pair
allocation as D13. Record: `docs/phase14-team3-framework.md`.

## Phase 15 A15-04 mirror + integration pins

`MIN_SIGNABLE_VERSION` is 9.3.13 and ceremony pins are the
canonical 9.3.13 slim/full size/sha256/entries. The signing
tool now mirrors the installer's zip-differential refusals:
EOCD disk counts must equal the entry count, the central-
directory offset must not move under local-header parsing,
and per-entry volume/create_system/internal_attr/DOS
low-byte attributes must match installer parity. Tests:
`test_phase15_integration_signing.py` (synthetic only, no
real key); signing suite 37/37. Bundles remain UNSIGNED.
Record: `docs/phase15-integration.md`.

## Phase 16 pin-slot hardening + integration pins

`MIN_SIGNABLE_VERSION` is 9.3.13 and ceremony pins are the
canonical 9.3.13 slim/full size/sha256/entries. The pin-slot
parser now refuses every module-executed rebind form
(walrus, exec/eval/globals family, import bindings, `global`
naming a slot, for/with/except/match targets, def/class/
type-alias names, attribute/subscript slot stores,
setattr/delattr slot constants; RA15A-02/R-L2). Defence in
depth only: a static parser cannot cover all of Python, and
the shipped installer is hash-pinned inside both bundles.
Tests: `test_phase16_signing.py`; signing suite 40/40.
Bundles remain UNSIGNED. Record: `docs/phase16-integration.md`.

## Phase 17 pin-slot hardening + integration pins

`MIN_SIGNABLE_VERSION` is 9.3.14 and ceremony pins are the
canonical 9.3.14 slim/full size/sha256/entries. The pin-slot
parser also refuses called-body/dynamic/mutable rebind forms
(RA16A-01). Tests: `test_phase17_signing.py`; signing suite
45/45. Bundles remain UNSIGNED. Record:
`docs/phase17-integration.md`.

## Phase 18 readiness re-verification (no real key)

Canonical pins unchanged 9.3.14-rc1 slim/full UNSIGNED;
`MIN_SIGNABLE_VERSION` 9.3.14; installer pin/revocation slots
still empty; no `.key`/`.sig.json`/`pin.json` material in
`framework/signing/` or `dist/`. Ceremony dry-run D01-D13
re-run green against the pinned canonical identity (report
`phase` field corrected 15 -> 18; it had lagged the pins).
Checklist C01-C14, 13 blocking; C01 (the maintainer go), C02 (counter
allocation, validated by `counter_plan.py` before keygen)
and C03 (seed storage/backup) remain the maintainer decisions -- no
ceremony starts without them. Record:
`docs/phase18-team3-framework.md`.

## Phase 18 INTEGRATION (9.3.15-rc1 pins)

Canonical pins are 9.3.15-rc1 slim/full UNSIGNED (slim
8,905,600 B/120 sha256 `c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`;
full 18,681,506 B/215 sha256 `329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4`);
`MIN_SIGNABLE_VERSION` 9.3.15; installer pin/revocation
slots empty; ceremony dry-run D01-D13 green at integration,
signing suite 45/45. C01-C03 remain the maintainer's; no real key.
Record `../../docs/phase18-integration.md`.

## Phase 19 INTEGRATION (9.3.16-rc1 pins)

Canonical pins are 9.3.16-rc1 slim/full UNSIGNED (slim
8,912,504 B/120 sha256 `a56887deeb56514f1d4043731324b1f7b21a1edc1b5d2891bc1f9c27a3c7914d`;
full 18,688,407 B/215 sha256 `e482d9fcace38805fc6c8b04ed19043b85282906614f74d6bb94b04d9e4cef11`);
`MIN_SIGNABLE_VERSION` 9.3.16; installer pin/revocation
slots empty; ceremony dry-run D01-D13 green at integration
(report phase 19), signing suite 53/53. Phase 19 Team 3
counter-claim hardening (validation before disk, serialised
size cap, exclusive claim lock) + Fix3 D19-02 frozenset
pin-shadow protection + hard-link envelope publish, and the
A19A-02 outer-container mirror closed at integration (local
version/time/date = central; real bundles pinned to the
shipped census). C01-C03 remain the maintainer's; no real key.
Record `../../docs/phase19-integration.md`.

## Phase 19 FINAL INTEGRATION (9.3.17-rc1 pins)

Canonical pins are 9.3.17-rc1 slim/full UNSIGNED (slim
8,913,996 B/120 sha256 `c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`;
full 18,689,911 B/215 sha256 `51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`);
`MIN_SIGNABLE_VERSION` 9.3.17; installer pin/revocation
slots empty; ceremony dry-run D01-D13 green at FINAL
integration (report phase 19), signing suite 53/53.
Fix2-cycle R19AB-02/03 installer holder/CLOCK$/notice
parity ships in the bundled installer; signing container
mirror unchanged. C01-C03 remain the maintainer's; no real key.
Record `../../docs/phase19-integration.md` (FINAL).
