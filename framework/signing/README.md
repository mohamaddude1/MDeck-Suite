# Bundle signing (Phase 12, pin-ready, still UNSIGNED)

`mdeck_sign.py` implements the Ed25519 design in
`docs/signed-updates.md` on the PC: `keygen` / `pin` / `sign` /
`verify`, pure stdlib, RFC 8032. The bundle installer carries a
verify-only copy and accepts `--signature <bundle>.sig.json`
plus a pin: `--pubkey <hex|base64|pin-file>` or
`--pinned-fingerprint <grouped fingerprint>`, and
`--counter-state <file>` anti-downgrade memory.

Honest state: **no release key exists and current bundles
(9.3.5-rc1 slim/full) are UNSIGNED.** The embedded pin slot in
the installer (`PINNED_PUBKEYS_HEX`) is empty and
`REVOKED_KEY_IDS` is empty. Authenticity today is the
out-of-band sha256. A signature only authenticates against a
public-key fingerprint the maintainer pinned through a trusted channel;
signing with a fresh rehearsal key proves the mechanism, not
authenticity, and the tools say so. `keygen` refuses to write
a private key inside this project tree or over an existing
file; pin files are public data and refuse overwrite too.

## Rehearsal (throwaway key, outside the repo, delete after)

    python3 framework/signing/mdeck_sign.py keygen \
        --out /tmp/rehearsal.key --pin-out /tmp/pin.json
    python3 framework/signing/mdeck_sign.py sign \
        --key /tmp/rehearsal.key \
        --bundle framework/installable-routes/dist/mdeck-suite-9.3.5-rc1-slim.zip \
        --release-counter 1 --out /tmp/bundle.sig.json \
        --counter-state /tmp/counter.json
    python3 framework/signing/mdeck_sign.py verify \
        --bundle framework/installable-routes/dist/mdeck-suite-9.3.5-rc1-slim.zip \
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

Anti-downgrade state format (`mdeck-counter-state` v1) is
shared by signer and installer: `{format, kind,
signing_key_id, highest_release_counter, bundle}` — public
data, atomically replaced, malformed state refuses rather
than resetting. Backup `.done` journals are also checked by
the installer when present. A different signing key is
treated as rotation (allowed, state re-anchored); the
fingerprint publication is the trust decision there.
