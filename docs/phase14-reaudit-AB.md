# MDeck Phase 14 — RE-AUDIT A+B (independent)

2026-12-14, PC only. Read-only except this report: no fixes, no
rebuild, nothing on the car, nothing pushed, no authors
contacted, `framework/installer-exe/` untouched (not read,
listed or copied). All probes synthetic in `/tmp` against the
**embedded** 9.3.11-rc1 installer extracted from slim, mutated
bundle copies with their own correct external sha256, synthetic
Plugins/backup, throwaway signing seed (in-memory only).
Suites re-run in a `/tmp` copy of `framework/` (excluding
`installer-exe/`, `dist/`/`design/`/`docs/`/`repos/`/`inputs/`
symlinked read-only), so the workspace tree was not written.

## Verdict

A14-A1..A5 fixed and probe-verified; A14-A6 fixed for the
revoked/pinned cases that matter, with one fail-closed
labelling residual when the sign tool is copied without the
installer (Low, AB14-01). B14-3 slim packages inference is
now exactly **4** files; slim stays conditional, not clean.
B14-4 export wording/split fixed and the export was
re-prepared at 9.3.11 pins, but the snapshot already predates
`docs/constraints.md` (Low, AB14-02: re-prepare before any
push, as always). No Enavevo SSH shortcut exists anywhere
checked; the SSH-already-unlocked assumption is explicit in
`docs/constraints.md` + `docs/user-guide.md` but not yet in
the shipped bundle `INSTALL.md` or installer concept copy
(Low, shared with re-audit C+D as CD14-01). Canonical
9.3.11-rc1 hashes/sizes/counts are byte-exact as claimed;
9.3.10 refusal and foreign NBT-AAD/NBTApps preservation
re-proven. Tiers unchanged: candidate 11/11, car-proven
**0/11**, MDeck-native QNX **0/15**, overall **60–70%**.

**Severity remaining: Critical 0 · High 2 (redistribution-only,
gated B14-1/B14-2) · Medium 1 (slim conditional, gated
B14-3) · Low 3 (AB14-01, AB14-02, CD14-01; all host-fixable)
· Info 2 (A14-A7, AB14-03)** + carried A13-A2 signing counter
allocation (the maintainer decision, blocks ceremony) and the stated
residuals (journal checksum = integrity, not authentication;
counter memory opt-in while no key exists; bundles UNSIGNED).

## Canonical truth re-measured

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| slim (conditional 260–270, not clean) | 8,871,416 B | 120 | `039d6d42552b1643d4ec1c0a8dd9f88c8407e5e89dacef22710e953b8a072891` |
| full (personal-only) | 18,646,956 B | 215 | `0a9b1e3ea08d67a8a0f91daeab687085295d3e121efe66360a896541d53d9a9b` |

- All **23** `dist/*.zip.sha256` sidecars `sha256sum -c` OK.
  Builder `verify()` = `[]` (0 problems) for both bundles.
  Embedded `installer.py` byte-identical in slim, full and on
  disk (208,518 B, sha256
  `9f57c59a6c98d2cee5b88f43409f029e58723ea75a0fad4391dd2160a78f43df`);
  `MIN_BUNDLE_VERSION=(9,3,11,1)`, `PINNED_PUBKEYS_HEX=()`,
  `REVOKED_KEY_IDS=frozenset()` — UNSIGNED, honestly labelled
  on every CLI run probed.
- Manifests: slim 118 listed (all sha256+size recomputed OK),
  11 apps, connectors exactly 260–270, redistribution exactly
  `conditional: notice-preserved (… not clean)`, 0
  personal-only files. Full 213 listed (all OK), 19 apps
  (260–272, 274, extras 105/112/118; **273 absent**),
  redistribution exactly `personal-only`, 56 personal-only
  files. No `nbt-aad`/`nbtapps`/`diagbridge`/hero/PNGWing
  entry names in either bundle. Nested zips clean: slim
  18 zips / 1,100 entries, full 33 / 1,329, no
  absolute/`..`/backslash paths inside any canonical nested zip.

## Counts — independently re-run

- `framework/ci.sh` **exit 0, 847 tests OK** (invariants +
  native logic 2,839 + workers 1,358 lines, ASan/UBSan OK).
- Bundle/installer suite **164 ran, OK**, no skips
  (test_bundle 16 + phase10_fix 19 + phase10_fix2 20 +
  phase10_fix2_licence 9 + phase11_fix1 19 +
  phase11_framework 16 + phase12_fix1 13 + phase12_fix2 10 +
  phase12_framework 15 + phase13_framework 10 +
  phase14_fix2 9 + phase14_framework 8).
- Signing suite **26 ran, OK**. Porter readiness **6 ran, OK**.
- **847 + 164 = 1011** arithmetic and denominators verified;
  signing 26 and porter 6 verified separately, as claimed.

## A — findings A14-A1..A6 probed

- **A14-A1 Medium FIXED.** Linear `_strip_xml_comments()`; the
  only remaining `re.sub(r"<!--…` text is its own docstring.
  Unclosed-comment floods on the embedded installer:
  40 kB = 0.6 ms, 80 kB = 1.2 ms, 240 kB (inside the 256 KiB
  foreign-manifest cap) = 3.2 ms, each still claiming the
  trailing `<id>260</id>` (was ~2 min extrapolated, twice per
  manifest). Closed-comment samples are regex-equivalent
  (comment-hidden id 999 not claimed, `<!-- a -- b -->`,
  `<!---->`, adjacent comments all correct); an unclosed tail
  is preserved verbatim so ids after it still claim
  fail-closed. Foreign scan strips once and shares
  (`_connector_ids_stripped`).
- **A14-A2 Low FIXED.** Both polyglots rebuilt from canonical
  slim with their own correct external sha256 and refused by
  `load_manifest`: 256 hidden gap bytes before the central
  directory ("local data does not end at the central
  directory") and a fake first local header `evil.sh` with all
  CD offsets shifted ("first entry INSTALL.md does not start
  at offset 0"). Canonical slim loads. (Signing-tool mirror
  is covered by the 26-test signing suite, re-run green.)
- **A14-A3 Low FIXED.** `check_counter_policy()` refuses
  `--counter-state` inside `Plugins/NbtAad/`, at
  `backup/mdeck-install-journal.json`, elsewhere inside
  backup, through a symlinked parent into Plugins, and on an
  HU prefix (`/var/opt/hmi/…`); an outside path passes and
  preflight writes nothing (file not created). CLI help states
  the outside-Plugins-and-backup rule.
- **A14-A4 Low FIXED.** Synthetic rehearsal (below): with
  `backup/mdeck-rollback-quarantine/MTools` pre-seeded as a
  symlink to `/tmp`, rollback **dry-run and real rollback both
  refuse** with the same quarantine-ancestor message (exit 2),
  journal kept, user file intact in Plugins, nothing written
  through the symlink. Dry-run again predicts rollback.
- **A14-A5 Low FIXED.** `_tree_hashes()` now records
  `dir:`/`file:<mode>:`/`symlink:<mode>:`/`fifo:<mode>`
  entries. Unit probe: deleting the FIFO, deleting the empty
  dir, and chmod 0755→0644 each break the match; legacy
  bare-hex recordings still verify by projection. End-to-end:
  deleting `oldpipe` (FIFO) from the backed-up replaced
  `MTools` makes rollback dry-run **and** real rollback refuse
  ("backup/MTools hash mismatch", user file intact); restoring
  the FIFO makes rollback proceed. Hardlink identity,
  ownership, xattrs, timestamps remain unrecorded (stated).
- **A14-A6 Low FIXED, one labelling residual (AB14-01).**
  Throwaway-key envelope over canonical slim, sign tool copied
  to `/tmp` beside installer variants: empty slots verify with
  "installer pin/revocation slots checked (slots empty,
  UNSIGNED era)" and no-pin still says self-consistency only;
  key in `REVOKED_KEY_IDS` refuses even with a matching
  fingerprint; key outside a non-empty `PINNED_PUBKEYS_HEX`
  refuses; key inside the embedded pin authenticates without
  a CLI pin and says so; malformed/non-literal pin slot fails
  closed. **Residual:** with no `installer.py` beside the
  copied sign tool, verifying a *real* bundle returns
  `False, "malformed signature envelope (ValueError)"` instead
  of the promised pin-consistency-only label — the
  `slots_note` is set, but `validate_real_bundle()` then raises
  "installer.py not found beside signing tool" and the generic
  handler mislabels it. The shipped test mocks
  `_installer_pin_slots` in-tree, so it never exercises the
  real standalone path. Fail-closed (nothing is blessed),
  hence Low; fix is to surface that ValueError reason, or
  skip real-bundle validation with the NOT-checked label, and
  add a standalone-copy test.

## Foreign / NBT-AAD preservation + superseded — re-proven

Synthetic rehearsal, real slim bundle, pinned sha, default
11-app install, via the embedded installer CLI: `NbtAad`
(136) + `NBTApps` (137), each with nested binary, symlink,
FIFO and hardlink, plus a marked old `MTools` (manifest
claiming 266, empty dir, FIFO, 0755 file). Dry-run exit 0,
install exit 0, both foreign trees **byte-identical (content,
symlink target, FIFO, hardlink inode, modes) after dry-run,
install and rollback**; old `MTools` restored identical
including FIFO/empty dir/modes; a user-added file was
quarantined to `mdeck-rollback-quarantine/MTools/`, journal
invalidated to `mdeck-install-journal.done.json`, second
rollback refuses. NBT-AAD stays foreign/detection-only;
neither bundle contains it.

Superseded: 9.3.10-rc1 slim **and** full, each with its own
correct sha256, refuse dry-run install (exit 2, exact-version
message, Plugins left empty) and refuse install-load, while
loading under `allow_superseded` for rollback recovery —
matching `dist/SUPERSEDED.txt`.

## B — B14-3 inference now 4; B14-4 export

- **B14-3 Medium (conditional, gated) — narrowed as claimed.**
  Slim census re-measured: `cal 34, cal-carved 33,
  idd-source 4, idd-source-generated 2, idd:sportdeck.zip 2,
  idd:road-jet.zip 2, mdeck-generated 29, owl 5,
  upstream licence/notice 7` = 118. The packages-inference
  files are exactly the 4 lib/worker files
  (`apps/SportDeck/libSportDeck.so`,
  `apps/SportDeck/sportdeck-collector-qnx`,
  `apps/RoadJet/libRoadJet.so`, `apps/RoadJet/road-jet-qnx`),
  each labelled `MIT (iDriveDeck source/LICENSE; packages
  scope inferred, see licenses/NOTICE.txt)`. The two
  `_ALL_Images.zip` packs are now `idd-source-generated`,
  `MIT (iDriveDeck source/)`, pinned commit
  `9c947a55efd6a197d061fc9aa2828380d62a6ebb`, upstream_path
  naming the source/tools regeneration (SportDeck note also
  names the motif-free `59000.png` replacement). Slim
  `licenses/NOTICE.txt` states the narrowed position exactly:
  inference covers lib/worker only, manifest/DescFile/images
  come from `source/`, and the other two residuals (carved
  CalgonDD provenance 33 files; trademark names/art beyond
  replaced preview/header) still stand. Slim is never called
  clean. Cure remains gated (upstream grant / source rebuild /
  art-name removal / explicit risk acceptance). B14-1/B14-2
  (full personal-only: private DTC titles/tune binaries;
  AirPlay GPL source mismatch) are unchanged in substance and
  remain High redistribution-only, gated; full census and
  personal-only count (56) re-measured above.
- **AB14-03 Info.** Full-manifest attribution: 125/213 rows
  carry no `note` key (slim 0/118 missing; same 125 in
  9.3.10 full, so pre-existing, not a Phase 14 regression, and
  full is personal-only). All other attribution keys
  (`source`, `licence`, `redistribution`, `upstream_path`,
  `modified`, `upstream_commit`) are present and non-empty
  (commit null only where honestly unclaimable) in both.
- **B14-4 Low FIXED at integration; snapshot already stale
  again (AB14-02 Low).** Export tree
  (`~/workspace/mdeck-github-export/repo`): **277 files,
  4,325,808 B**, text only, no PNG/binary files, no
  `framework/installer-exe/` path (only the intentionally
  included `docs/installer-exe-research.md`, split stated in
  EXPORT.md), `docs/phase14-audit-B-licence.md` excluded,
  Phase 14 docs present, canonical pins exactly 9.3.11-rc1
  slim/full with the hashes above, export `prepare.py`
  byte-identical to source. EXPORT.md audit lines now label
  every known false positive (sanitized fake VIN, QNX symbol
  email, hero-artwork prose, intentional MIT copyright name —
  maintainer-name hits exactly the 2 in `LICENSE` +
  `prepare.py`), and there is no private-key self-match line.
  Independent re-scan: home-path, private-key, GitHub-token,
  Drive-link, `pngwing.com` and phone patterns all clean.
  **But** the snapshot predates `docs/constraints.md` by
  seconds (export prepared 15:07:18 UTC, constraints written
  15:07:29, user-guide explicitness 15:07:38): it contains no
  `docs/constraints.md` and its `docs/user-guide.md` lacks the
  SSH-already-unlocked paragraph, and it cannot contain this
  or the C+D re-audit. Nothing was pushed; re-prepare +
  full-tree re-audit before any the maintainer-gated push (the standing
  rule, now with concrete missing content).

## Constraint — no Enavevo SSH shortcut; SSH-already-unlocked

- **No shortcut anywhere.** Case-insensitive grep for
  `enavevo` across `docs/`, `framework/` (excluding
  `installer-exe/`, untouched, and `dist/` zips), `design/`,
  `README.md`, `CHANGELOG.md` returns only prohibitions:
  `docs/constraints.md:3,5,10`, `docs/user-guide.md:220`, and
  the parallel `docs/phase14-reaudit-CD.md` discussing the
  rule. No Enavevo/SSH-opening code, placeholder or promise in
  installer (`framework/installable-routes/*.py`), native
  (`framework/native/`), `framework/mdeck/` or signing: the
  only `ssh` hits in that code are the two generated
  INSTALL.md lines in `build_bundle.py:2021-2022`. Both
  9.3.11 bundles' text entries (`INSTALL.md`, `installer.py`,
  folder notices, `licenses/NOTICE.txt`) contain no
  `enavevo`/`already-unlocked` text. Install remains PC CLI +
  manual SSH copy; NBT-AAD/NBTApps detection-only.
- **Explicit where stated:** `docs/constraints.md:17-24`
  (binding rule) and `docs/user-guide.md:219-223` (parked
  install step: "SSH-already-unlocked assumption (explicit):
  MDeck does not open SSH… no Enavevo exploit for opening SSH
  without the L4 key… otherwise stop").
- **CD14-01 Low (shared with re-audit C+D, counted once):**
  the shipped bundle `INSTALL.md` in both 9.3.11 bundles —
  the operative install doc — and the installer concept copy
  still say only "Enable temporary SSH (Bavarian SSH
  client)" / "temporary SSH", without stating that MDeck
  does not open SSH, that SSH must already be unlockable via
  existing legitimate tooling, or that there is no Enavevo
  route. Nothing implies MDeck opens SSH and the named client
  is existing legitimate tooling, hence Low; but
  `docs/constraints.md` requires the assumption in install
  docs and installer UI copy. Fix direction (not done): one
  explicit line in generated INSTALL.md + screens 14/16,
  checker-guarded; the INSTALL.md change alters bundle bytes,
  so it needs a version bump + repin, never a silent
  9.3.11-rc1 rebuild.

## Host-fixable vs gated

- Host-fixable now: AB14-01 (sign-tool standalone labelling +
  test), AB14-02 (export re-prepare before push), CD14-01
  (INSTALL/UI explicit line, with bump+repin), A14-A7 Info
  (nested DescFile scan / builder nested-zip audit, optional;
  canonical nested zips re-verified clean above).
- the maintainer/upstream gated: B14-1, B14-2, B14-3 cures; A13-A2
  counter allocation + ceremony go/seed storage; parked
  install session; hero inclusion; export push;
  installer-exe rebuild for 9.3.11.
- Car/SDP-gated (unchanged): car-proven 0/11, HealthOwlFS
  W20204I load, native QNX 0/15, connector 273, MStrobe gates.

## Bottom line

9.3.11-rc1 slim/full are byte-exact, honestly UNSIGNED,
exact-version gated (9.3.10 refused for install, rollback
recovery intact), and preserve NBT-AAD/NBTApps
byte-identical detection-only; 1011-test claim independently
reproduced (847 ci exit 0 + 164 bundle, signing 26, porter
6). A14-A1..A5 are fixed under direct probe, A14-A6 is fixed
for revoked/pinned with one fail-closed labelling residual,
slim inference is exactly 4 lib/worker files with the
conditional label intact, and no Enavevo SSH shortcut exists
in installer, native code or docs. Remaining: High 2 +
Medium 1 gated licence residuals, Low 3 host-fixable
(AB14-01, AB14-02, CD14-01), Info 2, and the A13-A2 counter
decision before any key ceremony.
