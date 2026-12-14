# Signed updates design — MDeck Suite connector 273 (Phase 9)

Design only; no signing key exists and none is invented here.
Current bundles (host RC 13.0.0-rc1, 36,937 B, sha256
`6e4d873bb16ec9c28e63353507cda0629482e8a0e30d92dd13c6e3f9bccdc0b7`;
installable 9.3.10-rc1 slim 8,862,743 B / 120 entries sha256
`f00c1730000d13ebe9f2429a77e9f69408167f372cee9481e8a3f17ab0c9f6a1`
+ full 18,638,237 B / 215 entries sha256
`72e8b1f2e6d7af7b7bebf6e3596a848b21220f0df6b8cbddb3ff5ed0e3f0092b`,
with `.zip.sha256` sidecars; candidate 11/11, car-proven 0/11,
MDeck-native QNX 0/15, overall 60-70%; record
`docs/phase13-integration.md`) are **UNSIGNED** sha256 hash-chain:
tamper-evident against the manifest, **not** authentic. The update
path must refuse unsigned bundles; manual installer use compares
the bundle sha256 out-of-band until signing exists. Tier:
built+mock-tested design + refusal semantics; not car-proven.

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

## Design
- Algorithm: Ed25519 (small keys/signatures, deterministic,
  verify-only code is tiny for QNX C port; no RNG needed at verify
  time). Alternative ECDSA P-256 if a future QNX crypto library
  forces it — decision recorded at implementation, not assumed.
- Signed object: canonical bundle manifest bytes
  (`bundle-manifest.json` exactly as generated: version, pins,
  staging classes, payload policy, per-file sha256/size/connector/
  class, chain_root). Signature file `bundle-manifest.sig`
  (detached, base64) + `key_id` in manifest format 3. Signing the
  manifest transitively signs every file via hash + chain.
- Manifest format 3 adds: `signed: true`, `signature: {alg:
  "ed25519", key_id, sig_file}`; verify refuses format<3 on the
  update path, refuses `signed:true` without a valid signature
  (already refused today), refuses unknown key_id.
- Anti-downgrade: monotonic `release_counter` in signed manifest;
  installer records highest installed counter; lower counter
  refused unless the maintainer explicitly confirms a rollback install
  (rollback to the kept previous bundle is always allowed — that
  is recovery, not a downgrade attack path, and it is local).
- Train/profile binding: accepted trains inside signed manifest;
  gate screen 20 behaviour unchanged, fail-closed.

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
2. Manifest format 3 + sign/verify in release_core (stdlib has no
   Ed25519: vendor a small public-domain verify implementation or
   use a vetted library on the build PC; QNX verify port is
   verify-only, ~few hundred lines C — licence of any vendored
   code recorded in NOTICE).
3. Tests: forged signature, wrong key, downgrade, revoked key,
   tampered manifest/file/licence, unsigned-on-update-path refusal,
   rollback after signed install — all synthetic, exact counts.
4. Update 273 descriptor + this doc with key_id/fingerprint.
Until then: UNSIGNED, out-of-band sha256, update path refuses.
