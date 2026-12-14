# MDeck Phase 12 FIX2 — framework (re-audit A/B residuals)

2026-12-14, PC only. Nothing on the car, nothing pushed, no
authors contacted, **no bundle rebuild and no version bump**
(integration bumps/rebuilds; canonical bundles remain
9.3.7-rc1 slim 8,924,853 B `1982d33d…f13c` / full
18,737,065 B `d342735c…7078`, both **UNSIGNED**, slim
conditional/not-clean, full personal-only, car-proven 0/11,
MDeck-native QNX 0/15). Scope: `framework/` +
`~/workspace/mdeck-github-export/prepare.py` + this doc.
Inputs: `phase12-reaudit-a.md` R-A1..R-A9,
`phase12-reaudit-b.md` residual Low (attribution
presence-only, cal/cal-carved interchangeable, export
prepare pins/hero dirs).

Because installer/builder bytes changed without a rebuild,
the embedded `installer.py` in the 9.3.7 bundles is now
stale by design: builder `verify()` reports exactly
`bundled installer.py != current installer.py (stale
bundle)` for both bundles and nothing else. Integration
must bump the version (never reuse 9.3.7-rc1), rebuild
slim+full, and recount.

## R-A1 — counter-state memory/ordering: FIXED (opt-in stated)

- **Per-key state v2** (`{format:2, kind, keys:{key_id:
  {highest_release_counter, bundle}}}`), shared by signer
  and installer, max 16 keys (refuses rather than dropping
  a key's memory). Writing state for a rotated key no
  longer silently overwrites the old key's memory; the old
  key's lower counter still refuses afterwards. v1
  single-key files still read and migrate on next claim;
  normalised reads keep `signing_key_id`/
  `highest_release_counter`/`bundle` (highest entry) for
  v1-era callers.
- **Claim-before-write ordering.** Signing: envelope
  destination/temp pre-checked, counter claimed in
  counter-state, then envelope written. A pre-seeded state
  temp refuses with no envelope written, so the counter
  cannot be reused on a different bundle after that failure
  (the exact R-A1 probe); a failed envelope write burns the
  counter. Installer: `install()` claims the counter after
  preflight but before any folder moves, so an unwritable/
  pre-seeded state refuses with Plugins untouched (was:
  post-install warning only).
- **Opt-in residual, stated honestly:** while no release key
  exists, nothing forces `--counter-state` use. A signed
  install without `--counter-state` and without
  `--min-release-counter` now warns loudly that no
  anti-downgrade memory will be kept. Forcing it belongs to
  the maintainer's key ceremony (embedded pin non-empty), not invented
  here.

## R-A2 — signing crafted non-bundles: FIXED

- `bundle_identity` refuses, for every bundle: non-regular
  entry types when type bits are present (symlink/FIFO/dir/
  device; type-0 unspecified synthetic entries still pass),
  traversal/absolute/backslash/empty path components,
  case-colliding names, and local-vs-central header
  differentials. The bundle path itself must be a regular
  file (lstat).
- A **real-named** bundle must additionally pass the
  installer's own `load_bundle` validation end to end —
  exact-version allowlist, released filename, app/file
  allowlists, exact attribution labels, payload
  cross-checks, every listed file hash — in
  `make_signature`, `check_signature` and the CLI. Fail
  closed if `installer.py` is not beside the signing tool.
  The crafted `mdeck-suite-9.3.7-rc1-slim.zip` (two-field
  manifest + `../evil` + symlink + FIFO) refuses at every
  entry point, writes no envelope and claims no counter.
  Consequence stated: signing a newer-than-installer bundle
  now refuses until the tool/installer version bump lands —
  correct for a ceremony, since labels are version-pinned.
- Synthetic rehearsal bundles remain signable, labelled.

## R-A5 + B12-4 residual — attribution pinning: FIXED

- `expected_file_attribution_full(name, variant)` pins
  **exactly**: source (cal vs cal-carved is a derivation —
  `.so`/`-qnx`/`*_ALL_Images.zip` are cal-carved, clone
  texts are cal — never interchangeable), licence,
  `upstream_path`, `upstream_commit`, `modified` (incl.
  exact preview/header replacement notes with asset hash
  prefixes, config-edit strings, ImageDBFile insertion)
  and `note` (variant-aware: slim conditional suffix on
  every file, full personal-only suffix on licence files,
  carved/clone-exact/exact-36/private-DTC notes, absent
  where the builder omits it). App-row `note` is pinned
  exactly per folder (`expected_app_note`).
- Derivation verified field-for-field against both shipped
  manifests before enforcement: slim 118/118, full 213/213
  files + 11/19 app notes, 0 mismatches. Chain-repaired
  crafted slim bundles now refuse for: every
  `upstream_path` → "official BMW AG internal", every
  `upstream_commit` zeroed, every `modified` flipped, every
  file/app `note` rewritten, cal↔cal-carved swap.
- Builder `verify()` checks the same exact fields + app
  notes (builder/installer derivations must agree).
- **Synthetic-name bypass narrowed:** a synthetic name still
  skips exact label pinning (rehearsal fixtures; generic
  attribution/car/allowlist/hash checks still apply), but
  load now warns loudly and destructive CLI install
  requires `--allow-synthetic-bundle`, so a renamed real
  bundle cannot silently shed its labels. Library
  `install(allow_synthetic=True)` default keeps fixture
  ergonomics; the CLI passes the flag explicitly. One
  existing CLI test updated to pass the flag.

## R-A3 / R-A4 / R-A6 / R-A7 / R-A8 — FIXED or stated

- **R-A3 journal:** unsigned journal carrying
  `release_counter` now refuses (installer no longer writes
  one for unpinned signatures). Fabricated `signed:true`
  with recomputed checksum remains possible for whoever can
  write the backup — checksum is integrity, not
  authentication, backup dir is trusted; stated in code,
  never read as proof.
- **R-A4 local headers:** installer and signer compare
  every local header to its central entry (name, flags,
  method, crc, sizes, no extra) and require local data to
  end exactly at the next entry. Local filename patch and
  local-only UTF-8 flag both refuse at `load_manifest`.
  Side effect: the central-only declared-size-lie test now
  refuses earlier as a differential (test updated; the
  streaming-cap unit test still covers `_read_zip_entry`).
- **R-A6 foreign scan:** manifest-like names
  (`*.manifest`, `*.manifest.txt`/`.bak`, bare `manifest`)
  scanned at root and any depth, manifest-like directories
  are problems; top-level DescFile `*.xml` scanned for
  connector claims (known DescFiles claim none — verified
  across all 19 shipped XMLs); `foreign_diagbridges`
  checks names before pruning symlinked dirs, so a
  diagbridge symlink-to-directory (top-level and nested)
  is inventoried.
- **R-A7 backup alias:** `_dir_inodes` refuses past its
  5,000-dir cap instead of returning a partial set;
  alias check is now descendant-inode intersection both
  ways, not only root-vs-descendant.
- **R-A8 FIFO reads:** installer `_read_capped_file` and
  signer `_read_capped_no_follow` open `O_NONBLOCK` +
  fstat-regular before reading (installer also
  `O_NOFOLLOW`); FIFO seed/pubkey/counter-state/bundle/
  `--sha256-file` all refuse immediately. Foreign-manifest
  scan uses the same capped reader.
- **R-A9 UNSIGNED / car proof:** unchanged by design. No
  release key, pin slot empty, authenticity is the
  out-of-band sha256. B12-1/2 (full personal-only) and
  B12-3 (slim conditional) remain gated/labelled, not
  closed by this work.

## Export prepare.py — pins derived, hero excluded

- `CANONICAL_BUNDLES` hardcoded 9.3.3 pins replaced by
  `canonical_bundles()`: version read as text from
  `build_bundle.py` (never executed), size/sha256 measured
  from `dist/`, sidecar must match or export refuses.
  Currently derives exactly 9.3.7-rc1 slim 8,924,853 B
  `1982d33d…` / full 18,737,065 B `d342735c…`; integration
  bumps self-update.
- Hero exclusion: `design/hero-src/`, `design/hero-art/`
  added to `EXCLUDED_DIRS`; `design/HERO-LICENCE.md`,
  `design/HERO-JUDGEMENT.md`, `design/src/hero_art.py`,
  `design/NOTICES.md` (names PNGWing source ids) excluded
  by file. Export audit gains a `PNGWing|hero-src|hero-art|
  HERO-LICENCE` pattern (prose mentions in other docs will
  flag for the re-audit; artwork/generator/licence text
  cannot be copied). Export was **not** re-run and nothing
  pushed — integration re-runs prepare + re-audits before
  any push; `repo/prepare.py` is the stale generated copy
  until then.

## FLM01 car-proven map (the maintainer, Dec 14 07:30) — for integration

Recorded here so the integration bake carries it; no
framework code in this scope drives FLM channels (MStrobe
payload is upstream), and the pinned MStrobe app note was
not changed (changing it requires the version bump).

- Symmetric both sides, FLM01_L `0x43` / FLM01_R `0x44`:
  DRL/ring = CH1+CH10, low beam = CH2+CH3+CH9, high beam =
  CH5+CH7, cornering = CH6, side marker = CH4,
  CH8+CH11+CH12 = nothing.
- **No front-indicator channel exists in the FLM routine**
  — front indicator is mirror/BDC route only, which is why
  Boring Lights / CalgonDD MStrobe fall back to mirror
  repeaters on this car. Do not claim FLM front indicators
  in bundle/docs wording.
- FLM timeouts occur with fast toggling: any strobe/show
  pacing must rate-limit FLM writes (pacing needed), not
  toggle at UI frame rate.

## Tests (exact counts)

New: `framework/installable-routes/test_phase12_fix2.py`
**10 tests** (exact attribution incl. cal/cal-carved swap,
synthetic CLI gate, per-key counter + v1 migration, claim
refusal, unsigned-journal counter, local-header
differential x2, DescFile/manifest-like/diagbridge-symlink
scan, alias cap, FIFO reads, export pins/hero) and
`framework/tests/test_phase12_fix2_signing.py` **3 tests**
(crafted real bundle + entry types, claim ordering +
per-key, FIFO reads).

Existing tests updated for intended behaviour changes:
`test_phase10_fix2` CLI synthetic install passes
`--allow-synthetic-bundle`; `test_phase11_fix1`
`_named_bundle` fixture carries exact attribution/app note,
declared-size-lie test expects differential refusal.

Bundle/installer suite: **137 tests, 132 pass, 5 failures**
— all 5 are exactly the stale-embedded-installer
`verify() == []` assertions above, cleared by the
integration rebuild/bump. Signing suite (phase11 + phase12
+ fix1 + fix2): **19/19 OK**. `framework/ci.sh`: invariants OK, **750 tests, 747 pass,
3 failures** — all three are the host-RC `RC_SHA256` pin
(`test_phase7_rc`: reproducible hash `381cd7f9…` across
hashseeds vs pinned `f2984bd9…`), stale under parallel
logic-team edits; integration repins at bump. No FIX2
test fails.
Note: `/tmp` tmpfs was full from parallel work during this
run; tests were run with `TMPDIR` on the home filesystem.
