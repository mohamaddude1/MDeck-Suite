# Signed updates design — MDeck Suite connector 273 (Phase 9)

Design only; no signing key exists and none is invented here.
Current bundles (host RC 19.0.1-rc1, 37,070 B, sha256
`d587154d5c85d74ae2ade0b46fd316c46d816a1676a64a2ec7dc6426c885b741`;
installable 9.3.17-rc1 slim 8,913,996 B / 120 entries sha256
`c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`
+ full 18,689,911 B / 215 entries sha256
`51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`,
with `.zip.sha256` sidecars; candidate 11/11, car-proven 0/11,
MDeck-native QNX 0/15, overall 60-70%; record
`docs/phase19-integration.md`) are **UNSIGNED** sha256 hash-chain:
tamper-evident against the manifest, **not** authentic. The update
path must refuse unsigned bundles; manual installer use compares
the bundle sha256 out-of-band until signing exists. Tier:
built+mock-tested design + refusal semantics; not car-proven.
Phase 19 signing readiness: counter_plan validates the maintainer's C02
allocation plan before keygen; ceremony dry-run D01-D13 pins
canonical 9.3.17 identity and rehearses distinct counters;
A15-04 + A19A-02 zip-differential checks mirrored in the
signing tool (EOCD disk counts, central-directory offset,
volume/create_system/internal_attr/DOS low byte, local
version/time/date vs central, central version/method/date
shipped census for real bundles); counter-claim validation +
exclusive claim lock; signing suite 53/53, minimum signable
version 9.3.17;
sign-verify refuses revoked/non-pinned keys per the installer's
embedded slots (still empty). Decisions C01-C03 remain the maintainer's.
Phase 20 Team 3: the installer-side counter claim now mirrors
the sign-side hardening in source (type-strict claim validation
before disk, serialised-state read cap, same exclusive lock
file, type-strict format/key-id reads on both sides; signing
suite 56/56) -- bundle-affecting, so the canonical 9.3.17-rc1
bundles above still embed the pre-Phase-20 installer until
coordinator integration rebuilds/bumps (never reuse 9.3.17).
Phase 15: the Design section below is reconciled with the
implemented shape (detached `.sig.json` envelope, format 1);
the earlier manifest-format-3 / `bundle-manifest.sig` design
is superseded and must not be built.

## Threat model
Assets: head-unit plugin folders (code that runs in iDrive),
backup/rollback integrity, the maintainer's car state (write features),
NBT-AAD coexistence (foreign via NBTApps, detection-only;
never installed/updated/removed/renumbered/managed by MDeck
or by updates).
Adversaries / failures:
1. Tampered bundle in transit (USB stick, download mirror, chat
   forward): modified payload, manifest, or licence notices.
2. Forged bundle: attacker rebuilds a self-consistent hash-chain
   (possible today — chain has no key) with malicious payload.
3. Downgrade/replay: old signed bundle with known bug reinstalled.
4. Partial/corrupt write: power loss, USB pulled, HU reboot
   mid-publish (journal recovery already rehearsed host-side).
5. Wrong-car/wrong-train bundle: W20204I/V20153I gate bypass.
6. Key compromise / lost key; signing machine compromise.
7. Licence smuggling: GPL AirPlay receiver or PolyForm NBT-AAD
   payload hidden in an update (verify already refuses by
   name/class/content rules; signing must not weaken that).
Out of scope: attacker with SSH root on the HU (already owns the
box), BMW firmware signing, NBT-AAD's own update path.

## Design (implemented host shape; 273 verifier is the port)
- Algorithm: Ed25519 (small keys/signatures, deterministic,
  verify-only code is tiny for QNX C port; no RNG needed at verify
  time), implemented pure-stdlib in `framework/signing/
  mdeck_sign.py` with a verify-only copy in the installer.
- Signed object: a detached `<bundle>.zip.sig.json` envelope
  (format 1) whose signed payload binds bundle name + bundle
  sha256 + `bundle-manifest.json` sha256 + monotonic
  `release_counter`. The manifest hash transitively binds every
  listed file; a signature cannot be transplanted onto another
  bundle or a tampered manifest. There is no manifest format 3
  and no `bundle-manifest.sig` (superseded Phase 9 sketch).
- Trust: the installer's embedded `PINNED_PUBKEYS_HEX` /
  `REVOKED_KEY_IDS` slots (still empty = UNSIGNED era) plus
  out-of-band fingerprint/pin JSON publication. Verify refuses
  revoked and non-pinned keys; with no pin it labels itself
  self-consistency only, and a standalone tool copy labels
  installer pin/revocation NOT checked (real-named bundles
  refuse standalone rather than bless unvalidated).
- Anti-downgrade: monotonic `release_counter` in the signed
  envelope, bounded 0..999999999; sign-side counter-state
  refuses reuse/decrease per key, the installer records the
  highest installed counter, and a lower counter refuses
  unless the maintainer explicitly confirms a rollback install (rollback
  to the kept previous bundle is always allowed — that is
  recovery, not a downgrade attack path, and it is local).
  Slim/full counter allocation is ceremony decision C02,
  validated by `counter_plan.py` before keygen.
- Train/profile binding: the bundle manifest + installer
  exact-version/train gates, unchanged and fail-closed; the
  envelope binds the exact bundle bytes those gates judged.

## Key handling
- One release keypair, generated offline by the maintainer (or Muse on his
  instruction on his machine), private key never in this repo,
  never in a bundle, never on the car, never in chat. Public key
  embedded in installer + Updates app (273) and published with its
  fingerprint in release notes for out-of-band comparison.
- Storage: encrypted file / hardware token if the maintainer has one;
  passphrase known to the maintainer only. Backup: sealed offline copy;
  losing the key = new key + manual re-trust step (installer shows
  new fingerprint, the maintainer confirms in person), never silent rotation.
- Rotation/compromise: new key_id, old key revoked by a signed
  revocation note with the new key + out-of-band fingerprint;
  bundles signed by revoked key refused after revocation is seen.
  Honest limit: a car that never sees the revocation cannot know.
- Signing happens on the build PC after pipeline verify passes;
  CI/host rehearsal never holds the private key and produces
  UNSIGNED bundles labelled as such (current behaviour).

## Verification in installer (order is load-bearing)
1. Parse bundle, canonical zip checks (existing verify_bundle).
2. Manifest format/key_id/signature verify **before** staging
   anything; failure = refuse, nothing written, screen 20-style
   gate with reason.
3. Hash-chain + per-file hashes + licence/policy exactness
   (existing verify; AirPlay notice-only, NBT-AAD absent).
4. Train gate, connector allocation, foreign-squatter check.
5. Stage from verified bundle only; staging verify; journalled
   publish; previous bundle + backup kept.
6. Post-install verify screen 18; per-app answer check remains a
   stated gap until QNX payload exists.
Update app (273) does steps 1-4 parked + confirm before handing
the verified bundle to the installer transaction; it never writes
plugin folders itself and never auto-installs while moving.

## Rollback
- Previous signed bundle kept on USB/HU backup area; rollback
  rehearsed host-side (journal recovery, exact pre-state, foreign
  byte-identical). Rollback does not need network or signature
  re-verification of the *installed* state, but re-installing the
  previous bundle as an update does verify its signature.
- Failed verify at any step: stop safely, backup kept, current
  apps keep working (screen 17-error / 20 patterns).

## Implementation checklist (when the maintainer says go)
1. Key generation ceremony + fingerprint publication (the maintainer present).
2. Done host-side: detached `.sig.json` envelope (format 1)
   sign/verify in `framework/signing/mdeck_sign.py` + installer
   verify-only copy. Remaining: the connector-273 QNX verifier
   port (verify-only, ~few hundred lines C) against this exact
   envelope shape — not a new manifest format.
3. Tests: forged signature, wrong key, downgrade, revoked key,
   tampered manifest/file/licence, unsigned-on-update-path refusal,
   rollback after signed install — all synthetic, exact counts.
4. Update 273 descriptor + this doc with key_id/fingerprint.
Until then: UNSIGNED, out-of-band sha256, update path refuses.

## Phase 17 pin-slot hardening + integration pins

`MIN_SIGNABLE_VERSION` is 9.3.14 and ceremony pins are the
canonical 9.3.14 slim/full size/sha256/entries. The pin-slot
parser also refuses called-body/dynamic/mutable rebind forms
(RA16A-01: dynamic primitives in every scope, exact immutable
slot literals; static-parser residual disclosed). Tests:
`test_phase17_signing.py`; signing suite 45/45. Bundles
remain UNSIGNED. Record: `docs/phase17-integration.md`.

## Phase 18 readiness re-verification

Dry-run D01-D13 green on then-canonical 9.3.14-rc1 pins,
signing suite 45/45, pin/revocation slots empty, no key
material in tree or dist, bundles UNSIGNED. Report `phase`
field corrected to 18. C01-C03 remain the maintainer's; connector 273
still absent/reserved. Record:
`docs/phase18-team3-framework.md`.

## Phase 18 INTEGRATION pins (9.3.15-rc1)

`MIN_SIGNABLE_VERSION` is 9.3.15 and ceremony pins are the
canonical 9.3.15 slim/full size/sha256/entries (slim
8,905,600 B/120, full 18,681,506 B/215). Dry-run D01-D13
re-run green at integration, signing suite 45/45, bundles
UNSIGNED, pin/revocation slots empty, no real key. C01-C03
remain the maintainer's. Record: `docs/phase18-integration.md`.

## Phase 19 INTEGRATION pins (9.3.16-rc1)

`MIN_SIGNABLE_VERSION` is 9.3.16 and ceremony pins are the
canonical 9.3.16 slim/full size/sha256/entries (slim
8,912,504 B/120, full 18,688,407 B/215). A19A-02 outer-
container mirror closed in the signing tool at integration
(local version/time/date = central; real bundles pinned to
extract=create=20, deflate, 1980-01-01; synthetic bound
version <=20, stored/deflate). Dry-run D01-D13
re-run green at integration, signing suite 53/53, bundles
UNSIGNED, pin/revocation slots empty, no real key. C01-C03
remain the maintainer's. Record: `docs/phase19-integration.md`.

## Phase 19 FINAL INTEGRATION pins (9.3.17-rc1)

`MIN_SIGNABLE_VERSION` is 9.3.17 and ceremony pins are the
canonical 9.3.17 slim/full size/sha256/entries (slim
8,913,996 B/120, full 18,689,911 B/215; superseding the
9.3.16 pins above). Fix2-cycle R19AB-02/03 installer
holder/CLOCK$/notice parity ships in the bundled
installer; signing container mirror unchanged. Dry-run
D01-D13 re-run green at FINAL integration, signing suite
53/53, bundles UNSIGNED, pin/revocation slots empty, no
real key. C01-C03 remain the maintainer's. Record:
`docs/phase19-integration.md` (FINAL section).
