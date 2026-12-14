# MDeck Suite Phase 11 — Auditor A: installer / security (independent, read-only)

Baseline audited: canonical **9.3.1-rc1 slim + full** in
`framework/installable-routes/dist/`, PC only, nothing on the car.
I did not write this code. All tamper probes ran on copies /
synthetic bundles in `/tmp` only; no source, bundle or design file
was edited by this audit (this doc is the only write).

**Mid-audit tree change (material):** at audit start the on-disk
`framework/installable-routes/installer.py` was byte-identical to
the copy embedded in both 9.3.1-rc1 zips (60,025 B, sha256
`0a87822e…02eff`). During the audit (~12:02 UTC) another team
began landing Phase 11 fixes in the working tree (`installer.py`,
test helpers changed under me; a probe then failed with
`bundle car None != pinned …`). Everything below is therefore
pinned to the **baseline**: the bundle-embedded installer
extracted to `/tmp`, the dist zips, and the docs as read at audit
start. The new working-tree code was **not** audited; several
findings below may already be addressed there — that needs its
own re-audit against a rebuilt, re-hashed bundle, because the
shipped 9.3.1-rc1 zips still contain the baseline installer.

## Verdict

No critical finding in the baseline. The Phase 10 FIX2 trust
chain (external sha256, format-2 hash chain, allowlists,
journal identity, validated-before-delete rollback) holds under
tamper probing. Remaining risk concentrates in three places:
(1) the supposedly safe dry-run can be memory-exhausted by a
crafted zip whose headers lie about uncompressed size;
(2) rollback deletes whatever currently sits in the journal's
`added` folders without checking it is still the installed
payload, so post-install user data in those folders is lost;
(3) identity is not pinned — a format-2 bundle for the wrong
car/framework, an older superseded 9.3.0-rc1, or one with lying
metadata installs as long as its hash is pinned/confirmed.

Counts: **Critical 0 · High 2 · Medium 5 · Low 8.**

## Evidence re-run by me (not taken from docs)

| Claim | My re-run | Result |
|---|---|---|
| Slim 8,900,824 B / 128 entries / sha256 `80bd11f3…bef198` | `sha256sum -c` + zip listing | OK, exact |
| Full 18,700,554 B / 215 entries / sha256 `043564ef…187cd` | `sha256sum -c` + zip listing | OK, exact |
| Builder `verify` 0 problems, both bundles | `build_bundle.verify()` on both dist zips | `[]` both |
| Installer loads both bundles, hash+size every file | `installer.load_bundle(..., expected_sha256=<pinned>)` | slim 126 files/11 apps, full 213 files/19 apps, format 2 |
| Embedded `installer.py` == on-disk at audit start | byte compare | identical (both zips) |
| Tests 613 + 64 = 677, exit 0 | `./ci.sh` (613 tests, CI OK) + `python3 -m unittest test_bundle test_phase10_fix test_phase10_fix2 test_phase10_fix2_licence` (64 tests, OK) | 677 confirmed |
| Slim dry-run vs synthetic Plugins with foreign `NbtAad` | CLI `--dry-run --expected-sha256 80bd… --gateway 169.254.199.1` | exit 0, `KEEP NbtAad`, TOTAL 11 apps / 66,992,251 B, nothing written |
| Rebuild byte-identical (full+slim) | **not re-run** — working tree changed mid-audit and `/tmp` was near-full from parallel teams; claim remains doc-asserted, UNVERIFIED by me | — |
| Bundles UNSIGNED, authenticity = out-of-band hash | README, delivery-summary, user-guide, signed-updates.md, in-zip INSTALL.md | honestly labelled (see L8) |

## High

### H1. Resource caps key on declared zip sizes; header-lie expansion bypasses them (dry-run DoS)

`load_manifest`/`load_bundle` cap entry count, per-entry size,
total size and compression ratio using the zip headers'
`file_size`/`compress_size`, then `z.read(name)` decompresses
the whole entry into RAM. Python's `zipfile` does not stop at
the declared `file_size`: a crafted entry whose local+central
headers declare 1,000 B but whose deflate stream expands to
200 MB is fully expanded in memory before the CRC/hash refusal.

Probe (synthetic bundle in `/tmp`, `libMBoost.so` = 200 MB of
zeros, manifest meta `size:1000`, headers patched to 1000, zip
209,521 B): honest-header version refused
(`oversized bundle entry`); patched version expanded, peak RSS
rose ~220 MB → ~619 MB, then refused on CRC. The 200× ratio cap
also uses declared `file_size`, so it does not fire. Scaling
the stream scales RAM; there is no streaming cap. This is
reachable in the recommended first step: dry-run auto-trusts
the sibling sidecar (warning only), so an attacker-supplied
zip+sidecar pair memory-exhausts the PC during "safe" dry-run,
before any destructive-auth gate. The manifest entry itself is
read the same way (2 MB declared cap, same lie possible).

Fix direction: stream-decompress with a hard byte budget
(`ZipFile.open` + capped reads) for manifest, payload
manifests and payload; refuse the moment actual bytes exceed
the cap, regardless of headers.

### H2. Rollback deletes modified `added` folders unchecked — post-install data loss

Rollback validates the journal identity and the *replaced*
backups (hashes, missing-backup preserve/refuse) before
deleting, which is good. But for `added` folders it only checks
"exists and is a folder/symlink", then `shutil.rmtree`s whatever
is there. It never checks the folder still contains the
installed payload (marker, connector, file hashes vs bundle).

Probe: install synthetic bundle, add
`Plugins/MBoost/user-notes.txt` ("IMPORTANT USER DATA") and
modify `libMBoost.so`, then rollback with pinned hash →
`MBoost` gone entirely, user file lost, no warning. On the car
the equivalent is settings/logs/diagnostics accumulated inside
app folders between install and rollback (the manual INSTALL.md
rollback has the same shape). At minimum rollback should
refuse or quarantine when an `added` folder's contents differ
from the bundle payload (gateway stamp excepted), or move it
to backup instead of deleting.

## Medium

### M1. Foreign-manifest connector scan is a regex — parser differentials hide holders

`_scan_plugins` finds connectors with
`<pluginAppConnector…><id…>(\d+)</id>` over `read_text(errors="replace")`.
Probed against a foreign folder claiming 260:

- plain and `<id type="int">260</id>` → conflict (correct);
- **UTF-16 manifest → NO conflict** (null bytes defeat regex);
- **`<id>&#50;60</id>` (entity) → NO conflict**;
- **namespaced `<p:pluginAppConnector><p:id>260</p:id>` → NO conflict**;
- **`<id><![CDATA[260]]></id>` → NO conflict**;
- commented-out connector → conflict (fail-closed false positive).

Whether the HU's XML parser accepts the first four forms is
UNVERIFIED, but the installer's claim is fail-closed discovery
("a skipped holder is an invisible holder"); a holder the HU
honours but the regex misses means two apps on one connector
after install. Real upstream manifests are plain ASCII, so
likelihood is low; the fix is a real XML parse (with encoding
handling) plus keeping the regex as a second net, refusing on
any disagreement/unparseable manifest.

### M2. Downgrade refusal is format-only: superseded 9.3.0-rc1 still installs

Format-1 (9.2.1-rc1) is refused even with chain/manifest-hash
repaired — good. But there is no version floor or bundle-name
allowlist: both **9.3.0-rc1 slim and full** (superseded, kept in
`dist/` with live sidecars) load cleanly in the baseline
installer, and with `--expected-sha256`/`--confirm-sidecar-sha256`
would install over 9.3.1-rc1 (marker+connector match, fresh
backup). Docs say "do not install them"; the code does not
enforce it, and keeping them beside the canonical zips with
valid sidecars invites exactly the wrong-file mistake.
Fix: pin minimum bundle version/name in the installer and/or
move superseded zips out of `dist/` (or strip their sidecars).

### M3. Journal filesystem handling: `.tmp` symlink truncation, `.done` overwrite

- `_write_journal` opens `backup/mdeck-install-journal.json.tmp`
  with plain `open(..., "w")`, following symlinks. Preflight
  checks for a pre-existing journal and selected-folder
  collisions in backup, but not the `.tmp` name. Probe: backup
  pre-seeded with `mdeck-install-journal.json.tmp -> victim.txt`;
  install succeeded and **truncated/overwrote victim.txt** with
  journal JSON. Requires a pre-seeded/shared backup dir, but
  backup dirs are exactly what gets copied around on USB.
  Fix: `O_NOFOLLOW|O_EXCL` temp creation, refuse pre-existing
  `.tmp` (file or symlink) in preflight.
- Rollback `os.replace(journal, journal.done)` silently
  overwrites a previous `.done` record (probed). The audit
  trail of the earlier install/rollback is destroyed. Refuse
  or version the `.done` name.

### M4. Bundle identity/metadata not pinned: car, framework, variant, bytes, menu, autostart, Owl gateway file

The hash chain proves the manifest matches itself; the
installer never checks the manifest is *for this car*. Probed
with a chain-repaired synthetic bundle, pinned by its own
hash: `car: "WRONG CAR"`, zeroed `framework_pair`,
`variant: "slim"` on a full set, per-app `bytes: -999999999`,
`menu_text: "Totally Safe"`, `autostart: "no"` (payload says
yes), `gateway_mode` flipped, and HealthOwlFS
`gateway-ip.txt` containing `203.0.113.9` — **all accepted**;
dry-run printed `TOTAL … -2,999,999,997 bytes`, HealthOwlFS as
"auto-discovery", and install kept the foreign gateway IP in
the Owl folder (auto folders are never stamped *or* checked
for the expected `auto`). Consequences: free-space check is
defeated by negative `bytes` (partial install on a full disk,
journal kept), the diff the user reviews can lie about size/
menu/gateway, and a wrong-car bundle is indistinguishable in
the CLI. Threat model note: pinning the hash already trusts
the payload code, so this is accident/mix-up protection, not
authenticity — but "one exact car" is the product claim, and
pinning `car`/`framework_pair`/`variant` + deriving `bytes`
from file sizes + verifying Owl `gateway-ip.txt == "auto\n"`
is cheap. (The mid-audit working tree appears to add car
pinning; not audited, and not in the shipped zip.)

### M5. User guide install commands contradict the installer and overstate the sidecar

`docs/user-guide.md` (baseline): step 0/line 20-23 calls
`sha256sum -c <sidecar>` "that out-of-band hash is the
authenticity check" — the sidecar beside the zip is precisely
*not* out-of-band (INSTALL.md and README say so correctly).
The guide's dry-run command omits `--backup/--gateway/
--expected-sha256`; run verbatim (synthetic equivalent) it
prints the diff then exits 2. Rehearse/rollback commands omit
`--expected-sha256`/`--confirm-sidecar-sha256`, so destructive
steps refuse on sidecar auto-trust. A user following the guide
gets refusals at best and a false authenticity belief at
worst. Fix the guide to match INSTALL.md exactly.

## Low

- **L1. Scan-before-placement-check + unbounded walks.**
  `preflight_install` runs `plan()` (full Plugins scan) before
  `_check_dirs`, so `--plugins /` scans the filesystem root's
  folders before refusing (probed: refused via scan conflicts,
  after walking `/`). `_scan_plugins` caps files per folder
  but not empty-directory count (3,000 empty dirs scanned,
  0.43 s, no problem raised) and the second `*.manifest`-dir
  walk is wholly unbounded. Sidecar/`--sha256-file` are read
  whole with no size cap (20 MB sidecar accepted, 0.11 s; a
  multi-GB sidecar is a memory read). Bound all of these.
- **L2. `_tree_hashes` blind spots.** FIFOs/devices and empty
  directories are not recorded (probed: tree with `f`, `fifo`,
  `empty/` hashes as just `f`); permissions/xattrs/ownership/
  timestamps are not verified. "Byte-identical rollback" is
  content-of-regular-files + symlink targets only. Move-based
  backup preserves these in practice; hash verify would not
  notice their loss cross-filesystem.
- **L3. Journal schema laxity.** `manifest_sha256: null` and
  unknown extra journal keys are accepted (probed; deletion
  proceeded). `bundle`+`bundle_sha256` exact match is the real
  gate and holds, but docs claim "journal bundle+sha exact" —
  make manifest hash required and reject unknown keys for
  symmetry with the manifest schema.
- **L4. Library API defaults are unauthenticated.**
  `installer.install(...)`/`rollback(...)` with defaults
  (`require_external=False`) run with no external hash at all
  (probed: install accepted). CLI sets `require_external=True`;
  any future GUI/wrapper importing the module inherits the
  unsafe default. Flip defaults to require external auth.
- **L5. Builder `verify()` is not a trust gate.** It calls
  `load_bundle(path, expected_sha256=sha(file itself))`
  (tautological authenticity), reads every entry whole with no
  caps, and `json.loads` without duplicate-key refusal; a
  crafted bundle can crash/exhaust it. Fine for verifying its
  own output (0 problems on both dist zips, re-run by me);
  docs should not imply it validates foreign bundles.
- **L6. Diagbridge inventory misses broken symlink / case
  variant.** `foreign_diagbridges` uses `exists()` on exact
  `diagbridge`: broken-symlink and `DiagBridge` probes both
  returned `[]`. On a case-sensitive QNX fs the variant is a
  different file (probably harmless); a broken symlink that
  later resolves is the residual. Use `lexists`.
- **L7. Durability/space accounting gaps.** Journal is fsynced;
  installed files, moved backup folders and their directories
  are not fsynced before `verified: true`. Free-space check
  counts declared app bytes on both filesystems but not the
  replaced-tree size (cross-filesystem backup copy) — combined
  with M4's negative-`bytes`, a mid-install ENOSPC is possible
  (journal survives; rollback is the recovery). Pre-existing
  backup dir is `chmod 700` even if the user shared it
  deliberately. HU prefix list (`/var/opt/hmi`, `/opt/hmi`,
  `/fs/sda0/1`, `/net/hu*`) refuses the real paths and symlink
  ancestors (probed), but an unlisted mount (`/mnt/hu/Plugins`)
  passes preflight — guardrail, not boundary; car install is
  manual anyway.
- **L8. Signing claims are honest; one wording gap.** No doc
  claims the bundles are signed: README/delivery-summary say
  UNSIGNED + out-of-band hash, user-guide says unsigned,
  signed-updates.md is design-only with no key. In-zip
  INSTALL.md never uses the word "unsigned" but correctly
  demands out-of-band verification before extracting/running
  `installer.py` and refuses sidecar auto-trust for
  destructive runs. Acceptable; adding the explicit word
  costs nothing. Zero-mode zip entries are accepted (content
  hash-checked; installer sets its own perms) — noted, not a
  finding.

## Fixed in baseline (Phase 10 FIX2, re-probed by me)

- External sha256 required by CLI; sidecar auto-trust is
  dry-run-only with loud warning; destructive install/rollback
  refuse sidecar without pin/confirm (CLI probes: exit 2 /
  exit 0 with `--confirm-sidecar-sha256`).
- Format-1 downgrade refused even with repaired chain;
  `bundle-manifest.sha256` required; metadata tamper with
  repaired manifest-hash but stale chain refused; payload flip
  refused under both original pin and re-pinned hash (inner
  hash mismatch).
- Unlisted entries, `../escape`, listed+hashed `evil.sh`
  (filename allowlist), symlink/FIFO-mode entries, duplicate
  and case-colliding entries, directory entries: all refused.
- Payload manifest connector must equal app row; app
  folder/group/connector allowlist (crafted `NbtAad` row /
  journal `added:["NbtAad"]` refused, nothing deleted).
- Journal `bundle`+`bundle_sha256` exact; missing-backup
  replaced folder never deleted (preserve-if-provable /
  refuse-otherwise — covered by the 64 tests, re-run green).
- Foreign preservation: install+rollback with foreign
  `NbtAad` byte-identical; plain-manifest connector holder,
  unmarked squatter, forged-marker-without-claim all refused
  (forged marker+correct claim is replaced but backed up —
  acceptable, never deleted).
- Gateway allowlist: RFC1918/link-local accepted;
  public/loopback/documentation/benchmarking/CGNAT/
  network/broadcast/169.254.0+255/leading-zero/IPv6/trailing
  space/hex/short forms all refused (19-case probe).
- Backup inside/equal to Plugins, HU paths, symlink-ancestor
  to HU, personal-only without flag, `--apply`: all refused.
- Duplicate JSON keys in manifest refused; honest-header
  oversized entry refused.

## Remaining (summary for the fix team)

H1 streaming decompression caps · H2 rollback content check /
quarantine · M1 real XML foreign scan · M2 version floor +
dist hygiene · M3 journal tmp `O_NOFOLLOW` + `.done` collision
· M4 identity/metadata pinning (car/framework/variant/bytes/
Owl gateway) · M5 user-guide command/auth wording · L1-L7
bounds and defaults. Then rebuild, re-hash, and re-audit the
*shipped* zip (embedded installer included) — the baseline
zips audited here remain the canonical 9.3.1-rc1 until then.
Car-proven status unchanged: 0/11; nothing in this audit
touches the car.
