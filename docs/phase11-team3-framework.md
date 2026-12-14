# MDeck Phase 11 Team 3 — framework / installer / bundle / signing

2026-12-14, PC only. Nothing on car, nothing pushed, no authors
contacted, licences preserved, NBT-AAD untouched, AirPlay GPL
separate/personal-only in full only. Scope was disjoint:
`framework/` installer/bundle/signing + this doc +
`docs/qnx-host-options.md` Phase 11 section. No design PNGs and
no F90 logic files edited.

## Artifacts (version bumped: bundle bytes changed)

Installer code ships inside the bundle, so hardening changed
bytes and the version bumped **9.3.1-rc1 -> 9.3.2-rc1**
(patch-level: same app set/connectors/groups, no new payload;
never reuse 9.3.1-rc1, kept in dist as evidence, do not install).

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| `framework/installable-routes/dist/mdeck-suite-9.3.2-rc1.zip` (full, **personal-only as a whole**) | 18,707,208 B | 215 | `d5400520bcf57d61306885642ac1ce224eb7a82a3f9c57fc86037d22f13572fe` |
| `framework/installable-routes/dist/mdeck-suite-9.3.2-rc1-slim.zip` (slim conditional default 260-270, not 'clean') | 8,907,468 B | 128 | `2aa99ebbe9cbfbebd1384131a8c717017aabd41a48870b55970b74f4869bfb4f` |

Delta vs 9.3.1-rc1: +6,654 B full / +6,644 B slim (installer
growth: Ed25519 verify, XML/journal/schema hardening).
Sidecars `sha256sum -c` OK both (run inside `dist/`), builder
`verify` 0 problems both, rebuild byte-identical both
(PYTHONHASHSEED 42 slim / 999 full, `cmp` clean). Exact-36
`units.prefs` seed in both (36 ones / 40 zeros), default
connectors 260-270 both. Candidate 11/11, car-proven **0/11**,
MDeck-native QNX **0/15** — unchanged; no percentage claim made
here (integration owns the overall judgement).

## Signing: design implemented host-side, bundles still UNSIGNED

`framework/signing/mdeck_sign.py` (pure stdlib Ed25519,
RFC 8032) + `framework/signing/README.md`; installer carries a
verify-only copy (`--signature`/`--pubkey`).

- `keygen`: refuses paths inside the project tree, refuses
  overwrite, writes the seed 0600, prints public key + key_id
  (sha256(pub)[:16]) + grouped fingerprint for out-of-band
  publication. **No real key was created**; rehearsals used a
  throwaway key outside the repo, deleted after use, and a
  fixed test seed in tests (labelled not-a-key).
- `sign`: detached `<bundle>.sig.json` envelope binding bundle
  name + bundle sha256 + manifest sha256 + monotonic
  `release_counter`; refuses to replace an existing envelope.
- `verify` (tool + installer): pinned `--pubkey` mismatch,
  transplant (bundle/manifest hash mismatch), tampered
  signature, small-order points and S >= L all refuse. Without
  a pinned pubkey a valid envelope is reported as
  self-consistency only, **not authenticity**; destructive
  install/rollback refuse an unpinned signature outright.
  No signature at all prints `UNSIGNED bundle: authenticity is
  the out-of-band sha256 only` on every installer run, and the
  dry-run diff header states UNSIGNED/SIGNED-pinned explicitly.
- Journal records `signed`, and when signed `signing_key_id` +
  `release_counter`. Anti-downgrade *refusal* (lower counter
  than a previous install) is not wired yet — it needs a real
  key and a persisted counter policy; stated in the signing
  README, not hidden.
- Correctness evidence: RFC 8032 TEST 1 verify vector in both
  implementations; sign output byte-identical to OpenSSL
  Ed25519 on a generated key (checked once, key deleted);
  sign->installer-verify parity tests. Verify ~8 ms, sign
  ~66 ms pure Python (not constant-time; offline signing of
  public hashes only, stated in code).
- Rehearsal on the real slim bundle: keygen (outside repo) ->
  sign counter 1 -> tool verify pinned OK, unpinned honestly
  labelled -> installer signed dry-run rc 0 with SIGNED header
  -> rehearsal key deleted.

## Installer hardening (Phase 10 audit A residuals)

- **H2 XML**: foreign-holder scan now sees non-canonical
  syntax via `connector_ids()`: bare `<id>260</id>` (no
  wrapper), decimal/hex entities (`&#50;60`, `&#x32;60`),
  nested entities (bounded 3-pass decode incl. `&amp;`), CDATA,
  uppercase and namespace-prefixed tags, `+260`/`0260`,
  attributes, comments inside the element. Fail-closed: any id
  element counts as a holder claim. Payload-manifest connector
  check uses the same parser (exact set must equal the app row).
  Manual Plugins inventory before first install is still
  required (a holder with no id element at all remains
  invisible in principle).
- **H6 bounds**: scan walk has a directory-count cap
  (2,000/folder) and the `*.manifest`-directory check moved
  into the same walk (no second unbounded walk); `_tree_hashes`
  caps total entries (20,000, dirs count) as well as files.
- **Journal**: exact key schema (unknown keys refuse),
  `journal_sha256` integrity checksum written on every journal
  and verified when present (corruption/naive-edit detection,
  explicitly **not** authentication — backup dir stays trusted),
  gateway re-validated, `replaced_hashes` rel-paths/digests
  strictly typed, signed/key-id/counter fields typed. Journals
  written by 9.3.1 (no checksum/signed fields) still validate.
- **M6 schema**: car string and framework pair pinned in the
  installer (recomputed chain cannot retarget the bundle),
  variant/groups consistency (slim == exactly `["apps"]`),
  unknown per-file metadata keys refuse, attribution fields
  typed. Synthetic fixtures in three test files reconciled to
  carry the pinned identity (no test removed/weakened).
- **H1/L2 writes**: per-file atomic publish (temp in same
  folder + fsync + rename + dir fsync; stale temp refuses),
  deterministic modes regardless of umask (0755 folders,
  programs and `.so`; 0644 data). Ownership/xattrs/timestamps
  still not preserved — content+mode only, stated. Installed
  file verify streams hashes (no whole-file reads of ~12 MB
  screen packs).
- **L3 UX/CLI**: destructive install/rollback confirm
  interactively on a tty (`--yes` skips; non-tty scripts
  proceed — explicit invocation is the confirmation); `--help`
  documents exit codes (0 ok / 1 dry-run conflicts / 2
  refused) and UNSIGNED state; dry-run diff header names the
  bundle, variant and signing state.
- **Startup**: dry-run previously hashed the zip and parsed
  the manifest three times (main + preflight + load_bundle);
  now one preflight, manifest threaded into `load_bundle`.
  Measured slim dry-run 0.37-0.43 s (3 runs, synthetic HU with
  foreign NbtAad + replaced MBoost) vs 0.427 s single-run
  baseline on 9.3.1 — payload hashing dominates, so the win is
  small and not oversold. Installer `--help` ~0.15 s wall,
  import ~40 ms.

## Builder hardening (M2/M3)

- **Input pins**: `framework/installable-routes/input-pins.json`
  pins sha256 of all 103 files the builder reads from clones/
  packages/Owl tree/AirPlay third-party/header assets;
  `verify_input_pins()` runs on every build and drift refuses
  (re-audit, never silently re-pin). CalgonDD exe + carved
  workers already full-hash pinned; carved ALL_Images now
  pinned by **full** sha256 for all 15 packs including MShift
  (was 64-bit prefix + 191-entry heuristic). Design
  payload-resources remains pinned by its own manifest.
- **Output guards**: `--out` refuses to overwrite an existing
  zip without `--force`; sidecar written atomically
  (tmp+rename) like the zip. Builder `verify()` also checks
  bundle name matches builder VERSION and bundled
  `installer.py` is byte-identical to the current one (stale
  bundles fail verify instead of passing silently).

## Bundle slimming: measured, mostly rejected with evidence

- Composition (9.3.1 slim): 67,209,324 B raw -> 8,883,670 B
  deflate-9 payload; nested zip/pak/png entries are 7,335,273 B
  of that. Duplicate content across folders (dash-screen-qnx
  x7, ALL_Texts x7, gateway-ip x11, mlaunch/mshift worker)
  wastes 235,181 B compressed slim / 491,102 B full, but each
  folder must be standalone on the HU (paths baked into .so);
  a content-addressed alias format would save 2.6% slim at the
  cost of a new install format — rejected.
- LZMA measured: recompressing slim entries gives 6,812,860 B
  (preset 6, -2,070,810 B / -23%) and 6,771,136 B (9e), bz2-9
  7,801,009 B, at 20-48 s build cost. Rejected for the
  canonical bundle: zip LZMA entries cannot be extracted by
  stock tools (Windows Explorer), and the maintainer's first step is
  extracting `installer.py` from the zip; byte-identical
  rebuilds would also depend on liblzma version. Deflate-9
  stays; revisit only if transfer size ever matters more than
  extractability.
- Manifest is 117,215 B full (compact JSON would save
  ~12,938 B raw, far less compressed) — kept indented for
  human audit; not worth the readability loss.

## SDP route + porter checklist

`docs/qnx-host-options.md` Phase 11 section: evidence
re-verified against the clones (CalgonDD BUILD.md:3,
iDriveDeck BUILD.md:17-40, OwlDrive build.sh:2,35-36,132);
no prices exist in the clones so costs remain UNVERIFIED
(A/B/F), $0 holding state C, E upstream-discouraged. Porter
checklist added: qcc/framework-hash gate, host gates, native
build order (MStrobe gates -> Codes 264 -> twin-DME 260 ->
273 Updates + Ed25519 verify -> UI/launcher 274), one app per
parked restart, licence/NBT-AAD/AirPlay boundaries,
version-bump + byte-identical + verify discipline.

## Rehearsal (synthetic HU, real slim bundle)

Foreign `NbtAad` (connector 136) + previous marked `MBoost`
seeded. Dry-run rc 0 (REPLACE MBoost, KEEP NbtAad, 11 apps,
66,992,251 B, UNSIGNED header). Install rc 0: 11 folders,
journal `verified: true, signed: false`, replaced MBoost
backed up, NbtAad byte-identical, modes 0755
.so/worker/fsrender/.sh and 0644 manifest/units.prefs,
exact-36 seed installed, gateway stamped except HealthOwlFS
`auto`. Rollback dry-run plan correct; rollback rc 0 restored
the old MBoost byte-identical, removed the other 10, NbtAad
still byte-identical, journal invalidated to `.done`.

## Tests (exact, at run time)

- Bundle/installer suite: **80/80 OK**
  (test_bundle 16 + test_phase10_fix 19 + test_phase10_fix2 20
  + test_phase10_fix2_licence 9 + **test_phase11_framework 16
  new**). Note: first run hit 3 errors from a full 512 MB
  `/tmp` tmpfs (parallel teams + rebuild artifacts); rerun
  with `TMPDIR` on the home filesystem passed 80/80. The
  free-space refusal behaved as designed.
- `framework/ci.sh`: **647 tests OK, exit 0** (includes
  **test_phase11_signing 5 new**; the count also reflects
  parallel teams' additions beyond the Phase 10 613 baseline —
  integration should recount at merge).
- Builder verify 0 problems both bundles; sidecars OK;
  rebuild byte-identical both.

## Residuals (stated, not hidden)

Authenticity still rests on the out-of-band sha256 until the maintainer
creates/pins a real release key (ceremony in
`docs/signed-updates.md`); anti-downgrade counter refusal not
wired; journal checksum is integrity, not authentication
(backup dir trusted); mounted-HU path spelling and TOCTOU
remain path-based; metadata preservation is content+mode
only; cross-filesystem interrupted backup move can still leave
a partial backup that rollback refuses (fail-closed, manual
recovery); same-toolchain reproducibility only
(deflate/Python unpinned); HealthOwlFS load, renumbered
connectors and the co-install set remain car-unproven
(0/11, QNX 0/15).

## Integration notes

Canonical bundles are now 9.3.2-rc1 slim/full above; docs that
pin 9.3.1 sizes/hashes (README, CHANGELOG, delivery-summary,
roadmap, qa-triple-check, user-guide, installable-routes,
signed-updates status line, UI bundle-truth checker/screens
showing 9.3.x/8.9/18.7 MB) need the integration pass to move
to 9.3.2-rc1 / 8,907,468 B / 18,707,208 B. Host RC bundle
unchanged by this team. Nothing installed on the car.
