# MDeck Phase 15 RE-AUDIT A — installer/security (independent)

2026-12-14, PC only. Read-only except this report: no code or
other docs edited, no bundle rebuilt in the tree, nothing on
the car, nothing pushed, no authors contacted, no purchases,
no real signing key (throwaway seed `bytes(range(32))` in
scratch only). `framework/installer-exe/` was not touched,
read, listed or copied (separate scope). Inputs:
`docs/phase15-audit-A-installer.md`,
`docs/phase15-integration.md`, `docs/phase15-team1-improvement.md`,
`docs/phase15-team3-framework.md`, plus the Phase 14 re-audit
lineage for AB14-01/CD14-01. Suites and rebuilds ran in a
scratch copy of `framework/` excluding `installer-exe/`, with
`dist/`/`repos/`/`inputs/`/`design/`/`docs/` symlinked
read-only and `TMPDIR` on scratch (`/tmp` tmpfs is 97% full),
so the workspace tree was not written by the test runs.
All mutation probes were synthetic scratch copies with their
own correct external sha256.

Scope boundary, as tasked: AB14-01 (signing tool) and the
generated-bundle `INSTALL.md` half of CD14-01 are in scope.
The installer concept-screen copy half of CD14-01 is
Auditor C's surface and was not re-audited here (the UI
checker run below does include its SSH guards).

## Verdict

Canonical **9.3.12-rc1** is byte-exact as claimed, honestly
UNSIGNED, exact-version gated, and preserves foreign
NBT-AAD/NBTApps byte-identical through dry-run + install +
rollback (re-proven below with the embedded installer).
**Every Phase 15 Audit A finding is closed**: A15-01
(Medium), A15-02..A15-05 (Low), A15-06 and A14-A7 (Info),
and both carried Lows **AB14-01 and CD14-01 are closed**.
Two new residuals from adversarial probing beyond the
claimed fixes, neither a blocker: one Low (RA15A-01,
nested-tag connector id invisible beside a parseable id)
and two Info (RA15A-02 pin-slot parser walrus/`exec`/
`globals()` forms; RA15A-03 nested-zip archive-level
container fields not audited). Nothing raises the tiers:
candidate **11/11**, car-proven **0/11**, MDeck-native QNX
**0/15**, overall **60–70%**, connector 273 absent.

**Severity remaining in this scope: Critical 0 · High 0 ·
Medium 0 · Low 1 (RA15A-01) · Info 2 (RA15A-02,
RA15A-03)**, all host-fixable, plus carried gated
residuals (A13-A2 signing counter allocation / ceremony /
seed storage, the maintainer decision; bundles UNSIGNED, authenticity
= out-of-band sha256; journal checksum = integrity, not
authentication; counter-state memory opt-in while no key
exists; slim conditional / full personal-only substance is
Auditor B's scope, unchanged).

## Canonical truth re-measured

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| slim (conditional 260–270, not clean) | 8,873,902 B | 120 | `b333ef91b92ca8affecb2341237c14f0e8e1d6a5ca00fb9012e38ccc764f28a0` |
| full (personal-only, do not redistribute) | 18,649,825 B | 215 | `56a2f1e47c3ef1c81e283b97030c7004b7ed4846ed9201984f6a6d516d6e511e` |

- All **25/25** `dist/*.zip.sha256` sidecars `sha256sum -c`
  OK. Builder `verify()` = `[]` (0 problems) for both.
- **Rebuild byte-identical**: slim rebuilt under
  `PYTHONHASHSEED=42`, full under `PYTHONHASHSEED=999`
  (opposite seeds to integration's dist build), both
  `cmp`-clean against canonical, same size/hash/entries,
  `verify_problems: []`.
- Embedded `installer.py` byte-identical in slim, full and
  on disk: 220,603 B, sha256
  `b20c7afcc00b02dd5d2e19f653b572210ddc229cf8e360f8b1422242deac3fdf`.
  `build_bundle.py` 142,495 B sha256 `38dfd958…475d58`,
  `mdeck_sign.py` 55,146 B sha256 `c3cb528b…f6af7be8d3`
  (audit-start = audit-end; tree did not move).
- Outer entries: slim 120 / full 215, all mode `0100644`,
  create_system 3, volume 0, internal_attr 0, external-attr
  low byte 0. Manifests list 118 / 213 files; connectors
  slim exactly 260–270 (11 apps), full 260–272×3/274 +
  105/112/118 (19 apps, **273 absent**). No
  `nbt-aad`/`nbtaad`/`nbtapps`/`diagbridge`/hero/PNGWing
  entry names in either bundle. Default set 11 apps,
  66,930,941 B total (dry-run TOTAL, below).
- Nested zips: slim 18 zips / 1,100 entries, full 33 /
  1,329, no absolute/`..`/backslash entry paths, no archive
  comments; modes slim 0644×1004 + 0600×96, full 0644×1037
  + 0600×262 + the disclosed 30×0666 AirPlay source entries
  (personal-only, never extracted by the installer).

## Counts — independently re-run

- `framework/ci.sh` in the scratch copy: **exit 0, 865
  tests OK** (invariants OK; native vectors 2,839 lines,
  workers 1,358 lines, ASan/UBSan stages pass,
  `writeops.simulate_all()` 48 checks).
- Bundle/installer suite **179 ran, exit 0**
  (test_bundle 16 + phase10_fix 19 + phase10_fix2 20 +
  phase10_fix2_licence 9 + phase11_fix1 19 +
  phase11_framework 16 + phase12_fix1 13 + phase12_fix2 10
  + phase12_framework 15 + phase13_framework 10 +
  phase14_fix2 9 + phase14_framework 8 +
  phase15_framework 15; per-file counts also verified by
  loader). Nuance: in the bare scratch copy 2 export-prepare
  tests skip (the export tree is not at the expected
  relative path); with that path symlinked both pass
  individually, so **179/179 in workspace layout**, as
  claimed.
- Signing suite **37 ran, OK** (ceremony 9 + counter_plan
  10 + phase14_fix2 7 + phase15_team1 7 +
  phase15_integration 4). Porter readiness **9 ran, OK**.
- UI checker **ALL CHECKS PASS ×3, byte-identical logs**
  (sha256 `12616563…d572` each; bundle-rail 11/11,
  primary-fill-rail 76/76, hit-slop 18/18, state focus
  99/99 +6 redirect +20 N/A = 125).
- **865 + 179 = 1044** reproduced; signing 37 and porter 9
  separate, as claimed. Denominators unblurred; car-proven
  0/11, native 0/15, overall 60–70% unchanged.

## Audit A findings — closure re-probed

- **A15-01 Medium CLOSED.** `connector_ids` on
  `<id>136</id><id>` + 5000 zeros + `266</id>` returns
  `{136, 266}` (also alone, `+`-prefixed, and hex
  `0x000…010a`); a 5000-digit significant claim records
  sentinel `999999999` instead of vanishing. End-to-end:
  `Plugins/NbtAad/NbtAad.manifest` claiming 136 plus the
  leading-zero 266, slim `--only MTools --dry-run` exits 1
  with `CONFLICT 266 held by foreign NbtAad (wanted by
  MTools) -- REFUSED`, `KEEP NbtAad`, nothing written.
- **A15-02 Low CLOSED.** Huge decimal entity
  (`&#000…050;60`, 5000 zeros) decodes to 260, `&#999…;`
  yields no claim and no crash, huge hex entity decodes to
  260. `_check_gateway('169.254.1.' + '9'*5000)` refuses
  cleanly (SystemExit, bounded 271-char message, no
  traceback); `_bundle_version` with a 5000-digit component
  returns `None`. A non-UTF8 symlink target
  (`bad-\xff-target`) hashes fine via `fsencode`, and the
  full rehearsal below restores a marked `MTools` carrying
  one byte-identical through install + rollback.
- **A15-03 Low CLOSED.** Dry-run now refuses exactly what
  install refuses: `--plugins` under a file and `--backup`
  under a file both exit 2 in dry-run ("nearest existing
  ancestor … is not a folder; install could not create
  it"), and a marked `MTools` containing a 513 MiB sparse
  file refuses in dry-run ("over size cap for hashing") —
  replaced trees are hashed in preflight, before any
  counter claim/journal.
- **A15-04 Low CLOSED, installer and signing mirror.**
  Mutations of canonical slim, each with its own correct
  external sha256, all refuse in **both** tools: EOCD
  `n_total=1`, EOCD `n_disk=1`, first central entry
  `disk_number_start=1`, `internal_attr=1`,
  `create_system=0` with DOS low byte `0x27`, and low-byte
  only `0x01`. Clean control loads in both. Canonical
  bundles already satisfy every field (census above).
- **A15-05 Low CLOSED.** Library
  `build(out, groups=('apps',), variant='custom')` under
  the canonical name refuses before any write (no artefact,
  no sidecar); slim-with-extra-groups and full-with-apps-
  only likewise refuse before writing. CLI
  `--groups apps,optional-extras --force` aimed at a
  sentinel canonical file exits 2 and leaves the sentinel
  zip + sidecar byte-identical; `main()` builds to a
  `.verify-tmp` sibling, verifies, and publishes only on a
  clean verify.
- **A15-06 Info CLOSED.** `_history_counters` with 101
  `.done` journals refuses ("anti-downgrade history cannot
  be verified past 100") instead of truncating. Rollback-
  load accepting newer/synthetic-named bundles is now
  documented as intentional recovery in the installer
  header (journal bundle+sha256 identity and folder/file
  allowlists still bind deletion; install-load refuses
  both). `SUPERSEDED.txt` still describes only the
  9.3.0–9.3.11 rollback range; the header is the
  documenting text.
- **A14-A7 Info CLOSED (with RA15A-03 residual).** A
  foreign nested DescFile (`NbtAad/sub/F.xml`) claiming 266
  now conflicts end-to-end (dry-run exit 1, same CONFLICT
  line as A15-01). Builder `verify()` audits nested zips:
  a chain-repaired slim whose nested pack contains
  `../../evil`, `/abs` and a duplicate entry reports
  exactly those three nested problems. Canonical nested
  census is clean (above), AirPlay 0666 exemption
  disclosed. Archive-level fields are RA15A-03.

## AB14-01 Low — CLOSED (standalone sign-tool)

Throwaway-key envelope over canonical slim (counter 1,
key_id `56475aa75463474c`), `mdeck_sign.py` copied **alone**
to scratch:

- Standalone verify of the real bundle exits 2 with the
  accurate label: `REFUSED: real bundle validation refused:
  installer.py not found beside signing tool; refusing to
  sign a real bundle unvalidated; installer pin/revocation
  NOT checked (installer.py not beside signing tool;
  pin-consistency only)` — never "malformed signature
  envelope", never blessed.
- Standalone `keygen` exits 2, creates nothing:
  `REFUSED: standalone signing tool: project tree unknown
  (this copy is not in framework/signing/ of an MDeck
  tree), so in-tree key placement cannot be checked…`
  (no false "inside the project tree (/)").
- Standalone `sign` of the real bundle (with
  `--counter-state`) exits 2, writes neither signature nor
  counter state: "installer.py not found beside signing
  tool; refusing to sign a real bundle unvalidated"
  (fail-closed, correctly labelled).
- In-tree verify of the same envelope exits 0:
  `OK: signature valid; bundle authenticated by trusted
  key 56475aa75463474c, release_counter 1; installer
  pin/revocation slots checked (slots empty, UNSIGNED
  era)`.
- Pin-slot parser: AugAssign, AnnAssign, conditional
  (`If`/`Try`) reassign, duplicate plain assignment and
  `del` all refuse; spaced-hex pins normalise to the
  unspaced 64-hex value (consistent with the installer).
  Residual source forms are RA15A-02.

## CD14-01 Low — CLOSED (generated INSTALL.md half)

Both 9.3.12 bundles' `INSTALL.md` (slim 16,018 B sha256
`2bb7908a…bb9a`; full 20,744 B sha256 `712bdacb…9b95`)
contain the explicit step 1, identical in both:

> 1. Park, HU on, ENET cable in. SSH-already-unlocked
>    assumption (explicit): MDeck does not open SSH
>    and there is no Enavevo exploit for opening SSH
>    without the L4 key; enable temporary SSH only
>    via your existing legitimate unlock tooling
>    (Bavarian SSH client), and if SSH cannot already
>    be enabled that way, STOP -- no workaround.
>    Note head-unit IP + gateway IP.

Phrase census over every text entry of both bundles:
`SSH-already-unlocked` ×1, `does not open SSH` ×1,
`no Enavevo` ×1, all in `INSTALL.md` only. Builder
`verify()` phrase-gates all three, so it cannot regress
silently. No Enavevo shortcut exists: zero `ssh`/`enavevo`
hits in `installer.py` or `mdeck_sign.py`; the only hits in
builder code are the generated lines and the verify gate.
NBT-AAD/NBTApps remains detection-only. Concept-screen
copy is Auditor C's half (UI checker SSH guards pass).

## Foreign / NBT-AAD preservation + superseded — re-proven

Synthetic rehearsal with the **embedded** slim installer
(extracted to scratch, sha256 above): `NbtAad` (136) +
`NBTApps` (137), each with nested binary, symlink, FIFO,
hardlink (shared inode) and a 0751 file, plus a marked old
`MTools` (marker + manifest claiming 266, empty dir, FIFO,
0751 file, non-UTF8 symlink target). Default 11-app
install, pinned sha256 `b333ef91…a0`:

- Dry-run exit 0 (11 apps, TOTAL 66,930,941 B, `KEEP
  NBTApps`, `KEEP NbtAad`, `REPLACE 266 Tools`), install
  exit 0 (`verified: true`, UNSIGNED), rollback dry-run +
  real rollback exit 0, second rollback exit 2 ("no active
  install journal").
- Both foreign trees **byte-identical (content, symlink
  target, FIFO, hardlink inode, modes) after dry-run,
  install and rollback**; old `MTools` restored identical
  including FIFO/empty dir/modes/non-UTF8 link.
- A user-added `MTools/user-added.txt` was quarantined to
  `backup/mdeck-rollback-quarantine/MTools/user-added.txt`,
  journal invalidated to `mdeck-install-journal.done.json`,
  added apps removed.
- Neither bundle contains NBT-AAD/NBTApps; no second
  Android Auto path in installer, builder or signing code.

Superseded matrix (each bundle with its own correct
sha256, current installer): 9.3.12-rc1 slim+full
install-load OK; **9.3.11-rc1, 9.3.10-rc1 and 9.3.0-rc1
slim+full refuse install-load** (exact-version message
naming installable exactly 9.3.12-rc1; 9.3.11 slim+full
CLI dry-runs exit 2) and load under `allow_superseded`
for rollback recovery; **9.2.1-rc1 refuses both**
(format-1), matching `dist/SUPERSEDED.txt`.

## New residuals

### RA15A-01 Low — nested-tag connector id invisible beside a parseable id

`connector_ids('<id>136</id><id><b>266</b></id>')` returns
`{136}`; likewise `<id>26<b/>6</id>` returns `{136}`. The
id-element regex requires digits then `[^<]*` before the
close, so any inner tag hides the claim. A manifest whose
*only* id is nested-tag form does trip the
no-parseable-id problem (fail-closed); the bypass needs
one other parseable id, which a real foreign manifest
always has — the same shape as A15-01. Rated Low, not
Medium: a nested element inside an integer element is
schema-invalid and a strict HU parser would likely reject
or ignore it, whereas A15-01's leading-zero decimal is
exactly what C `atoi` accepts. Still, by the scan's own
stated standard ("a missed holder is a connector clash")
this is a miss, and the fix is cheap: also scan a
tag-stripped copy of each id element's contents, or record
a problem when an id element contains `<` before its
close. Add tests beside a parseable id. (Other probed
forms all claim correctly: comment-split digits, CDATA,
decimal/hex entities, space entity, tab/newline padding,
uppercase and namespaced id elements, `266.0`. Attribute
forms `<pluginAppConnector id="266"/>` and negative
`<id>-266</id>` do not claim; neither is a known-format
claim, noted only.)

### RA15A-02 Info — pin-slot parser: walrus / `exec` / `globals()` reassign

`_installer_pin_slots` now refuses every assignment form
AB14-01 named, but a module-level
`_x = (PINNED_PUBKEYS_HEX := ("aa",))`,
`exec("PINNED_PUBKEYS_HEX=(\"aa\",)")`, or
`globals()["PINNED_PUBKEYS_HEX"] = ("aa",)` still parses
as empty slots while the installer runtime pins `aa`
(all three probed: parser `((), frozenset())`, runtime
`("aa",)`). Same failure direction as AB14-01 (sign-tool
could print "authenticated" for a key the installer
refuses; install still fails closed), but it needs a
crafted `installer.py` beside the sign tool, and the
shipped installer is hash-pinned inside both bundles —
hence Info, defence-in-depth. A static parser cannot
cover all of Python; the robust fix is to read the slots
by importing the installer in an isolated subprocess, or
to refuse any module-level `NamedExpr`/`exec`/`eval`/
`globals` use in the installer source. Optional.

### RA15A-03 Info — nested-zip archive-level container fields unaudited

Builder `verify()`'s nested audit checks per-entry
traversal/absolute/backslash/duplicate/comment/extra/
flags/mode, but not the nested archive comment, EOCD entry
counts, or central disk/system/internal-attr/low-byte
fields (the A15-04 field set, one level down). Probed: a
chain-repaired nested pack with an archive comment plus
traversal/duplicate entries reports the traversal and
duplicate problems but not the comment. Canonical nested
zips are clean on all of these (census above: no archive
comments, no bad paths), the installer never extracts
nested packs, and the packs are input-pinned — Info only.
Fix, if wanted: run the same container check on nested
bytes in `verify()`.

## Host-fixable vs gated

- Host-fixable now: RA15A-01 (holder-scan inner-tag
  handling; installer change, so it rides the next version
  bump + repin, never reuse 9.3.12-rc1), RA15A-02
  (signing-tool only, no bundle bytes), RA15A-03 (builder
  `verify()` only, no bundle bytes). No other Audit A /
  AB14-01 / CD14-01 item remains host-fixable — all closed
  above.
- the maintainer/upstream gated (unchanged): A13-A2 counter
  allocation + ceremony go/seed storage; parked install
  session (slim first); hero inclusion/likeness; tune
  vendor; AirPlay GPL in/out; extras/launcher set; RoadJet
  name; public export push; installer-exe rebuild for
  9.3.12 (separate scope, untouched here).
- Car/SDP-gated (unchanged): car-proven 0/11,
  HealthOwlFS/ExhaustOwl W20204I load unproven, native QNX
  0/15, connector 273 Updates design-only, MStrobe gates,
  twin-bank/DA2E/DSC witnesses awaiting car evidence.

## Bottom line

9.3.12-rc1 slim/full are byte-exact (8,873,902/120
`b333ef91…a0`; 18,649,825/215 `56a2f1e4…1e`), sidecars
25/25, builder verify `[]`, rebuilds `cmp`-clean under
opposite hash seeds, honestly UNSIGNED, exact-version
gated (9.3.11/9.3.10/9.3.0 refused for install with
rollback recovery intact, 9.2.1 format-1 refused both
ways), and preserve NBT-AAD/NBTApps byte-identical
detection-only through dry-run + install + rollback. The
1044-test claim (865 ci + 179 bundle, signing 37, porter
9, UI ALL CHECKS PASS ×3) is independently reproduced.
Phase 15 Audit A is fully closed — A15-01..06, A14-A7,
AB14-01 (standalone labelling/keygen/pin parser) and
CD14-01 (INSTALL.md SSH-already-unlocked line in both
bundles, phrase-gated, no Enavevo route anywhere).
Remaining in this scope: **Low 1** (RA15A-01 nested-tag
id), **Info 2** (RA15A-02 pin-parser source forms,
RA15A-03 nested container fields), all host-fixable, none
blocking the canonical bundles; tiers stay candidate
11/11, car-proven 0/11, native 0/15, overall 60–70%.
