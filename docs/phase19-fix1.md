# MDeck Phase 19 FIX1 — installer/export host fixes

2026-12-14, PC only. Canonical stays **9.3.15-rc1** (slim
conditional/not clean, 8,905,600 B, 120 entries, sha256
`c9140efb63ac1706d7db6930b0815c040c271b155df390ac0ea3ab619d90b71d`;
full personal-only, do not redistribute, 18,681,506 B, 215
entries, sha256
`329a87c89d4e1da151a90c6577b2c42f6c938a4ffb55116eb2f020cb16bb15e4`;
both UNSIGNED, re-measured after this work). No bundle
bumped/rebuilt, no README/CHANGELOG/design/logic/native/
signing/exe change, nothing pushed, no car, no authors.
Integration owns the bump and must never reuse 9.3.15-rc1
for the changed installer bytes below. Candidate 11/11,
car-proven **0/11**, MDeck-native QNX **0/15**, overall
60–70% — unchanged. NBT-AAD foreign via NBTApps,
detection-only. Scope: audit A A19A-01/02/03 (Info ×3,
host-fixable) + audit B RB19-01 (Medium, host-fixable);
RB19-02 is recorded below as integration-owned because
its surfaces are outside this fix scope.

## A19A-01 — holder/inventory residuals — FIXED, bundle-affecting

`framework/installable-routes/installer.py` `connector_ids`:
every connector-bearing element name is now one holder
class scanned exactly like `<id>` (plain, inner-tag,
whitespace-split): `id`, `connectorId`/`connector_id`/
`connector-id`, bare `connector`, and
`pluginAppConnector`. The audit forms beside a parseable
`<id>136</id>` now claim 266:
`<connector><b>266</b></connector>`,
`<connector><b>2</b>66</connector>`,
`<pluginAppConnector>266</pluginAppConnector>` (plain,
inner-tag and whitespace-split), and hyphenated
`<connector-id>266</connector-id>`. Attribute values claim
whitespace-split digits both ways (leading token and
concatenation), so `connectorId="2 66"`,
`<connector id="2 66"/>` and
`<pluginAppConnector id="2 66"/>` claim 266, as do
`connector-id="266"` and `data-connector-id="266"` (and
its whitespace-split form) on any tag. No false claims on
the shipped shape:
`<pluginAppConnector><type>Etch</type><id>264</id>…`
still claims exactly `{264}`, and negative forms claim
nothing.

Inventory: `_manifest_like` is any name containing
`manifest` folded for case/fullwidth/trailing dot/space,
so `Fmanifest` and `manifest.json` are scanned;
extensionless `DescFile` (plus `DescFile.` /
`DescFile<space>` and `F.xml.` transit forms) is scanned
as a DescFile, at folder depth and at the Plugins root;
`foreign_diagbridges` folds names with
`_folder_collision_key`, so `diagbridge.` and
`diagbridge<space>` are inventoried. Regression test
proves the widened scan end-to-end at plan level (an
`Fmanifest` claim on 260 conflicts with MBoost).

## A19A-02 — outer-zip version/mtime differential — FIXED, bundle-affecting

`_check_local_headers` now compares local version-needed
and DOS time/date against the central record, as the
nested checker already did one level down. `_check_bundle`
pins central fields: version ≤ 20 and stored/deflate for
every bundle, and for a real mdeck-suite bundle exactly
the shipped census measured across all dist bundles
(9.2.1–9.3.15, slim+full): extract = create = 20,
deflate, `date_time` 1980-01-01 for every entry.
Synthetic rehearsal bundles keep the ≤20/stored-or-deflate
bound and any date, with local still required to equal
central. Single-field mutations of canonical slim (local
mtime/mdate/version 45, central made-by 63, central
needed 45, central mtime — each with its own correct
sha256) and consistent local+central retime/version-45
all refuse load; unmutated canonical loads. The signing
tool mirror of the outer-container checks is signing
scope, untouched here: integration must check it against
this parity before signing anything.

## A19A-03 — installer-load vs builder-verify parity — FIXED, bundle-affecting

The nested-pack checker moved into `installer.py`
(`_nested_zip_problems` / `_nested_local_problems`) and
`build_bundle.py` delegates to it, so builder `verify()`
and installer load run the identical checker and cannot
drift. Installer `load_manifest` now audits every nested
pack in the manifest (hash-verified against the manifest
row first) and requires each app folder's
`MDECK-NOTICE.txt` present and hash-matching, carrying
the full licence text (`Permission is hereby granted`)
plus `Trademarks:` disclosure for the current real
bundle; synthetic rehearsal notices need only be
present/non-empty. A recomputed-manifest/chain slim whose
`MBoost_ALL_Images.zip` carries `../evil.png` or a
symlink entry, or whose notice is gutted/missing, now
refuses installer load and builder verify alike (before:
installer loaded it clean). Superseded rollback loads are
exempt, like era labels — rollback installs nothing and
recovery must not strand on a 9.3.0-era notice/pack;
canonical and 9.3.0 superseded loads re-proven. Builder
verify remains stricter on exact per-folder notice
wording; installer parity is presence/licence/trademark
level, stated here rather than implied exact.

Nested checker name forms hardened in the shared checker:
`./a.png`, `a/./b.png`, `a//b.png`, `C:/evil`, `C:evil`,
`a.png:stream` (ADS colon), trailing-dot/space components
(`a.png.`, `a.png<space>`, `dir./a.png`), reserved device
names (`CON`, `con.txt`, `dir/NUL.png`, `COM1`…), control
characters, and Windows-transit folded duplicates
(`a.png` + `a.png.` / `a.png<space>`) all report problems;
shipped packs are clean (canonical load + verify-stale-
only below).

## RB19-01 — export prepare fail-open — FIXED, no push

`~/workspace/mdeck-github-export/prepare.py`:
`docs/phase19-audit-A-installer.md`,
`docs/phase19-audit-B-licence.md`,
`docs/phase19-audit-C-ui.md` and
`docs/phase19-audit-D-logic.md` are in `EXCLUDED_DOCS`
(audit class, same pattern as Phase 16/17/18; team/fix/
integration docs remain included per pattern). The audit
is fail-closed: `AUDIT_PATTERNS` +
`unexpected_audit_hits()` allow only the exact labelled
false positives — sanitized fake VIN value, the QNX
symbol email-shaped string, hero-artwork prose mentions
(word only), and the MIT copyright name in exactly
`LICENSE` + `prepare.py` (handle/employer spellings
allowed nowhere) — plus a new zero-tolerance direct
hero-source-URL pattern (URL / source slug, not prose
mentions). Any other hit, or a 2000-file / 16 MiB limit
breach, refuses: exit 1, no `EXPORT.md` success text, and
the generated tree is removed so a leaked snapshot cannot
be pushed by mistake; refusal messages name label + file,
never the leaked value. Canonical bundle pins are now
verified before the previous prepared tree is deleted.
Verified by simulation against the current tree (no
re-prepare): Phase 19 audit docs excluded, unexpected
hits exactly none, canonical pins 9.3.15 slim/full as
above; and end-to-end against a synthetic source tree in
scratch (clean prepare succeeds with audit docs excluded
and fail-closed stated in `EXPORT.md`; a leak doc with
synthetic phone/email/VIN/hero-URL refuses with the tree
removed). Nothing was re-prepared for real and nothing
pushed; RB19-04 stands — re-prepare + re-audit after
Phase 19 integration, before any push decision.

## RB19-02 — stale canonical doc surfaces — INTEGRATION-OWNED, not fixed here

Audit B Low: `framework/installable-routes/README.md`
phase/test-count labels, `design/NOTICES.md` phase label,
and Phase 18 docs carrying RB17-01 in its pre-fix form
(exe blockers restated as superseded embed + A18A-01/02/03
on current-truth surfaces). Those surfaces are
README/design/historical-doc scope, explicitly outside
this fix (installer/build_bundle/bundle tests +
prepare.py + this doc), so they are not edited here and
must not be read as closed. Integration checklist: restate
exe blockers and phase/test counts at bump/rebuild,
alongside the signing-tool outer-container mirror check
(A19A-02) and export re-prepare (RB19-04).

## Tests (exact, this run)

- New `framework/installable-routes/test_phase19_fix1.py`:
  **7/7 OK** (A19A-01 holder forms + no false claims,
  inventory forms + plan conflict, A19A-02 eight outer-zip
  mutations refuse + canonical loads, A19A-03 nested
  checker forms builder/installer-identical + symlink,
  recomputed-bundle traversal/symlink/gutted/missing-
  notice load refusal + canonical verify stale-exact,
  RB19-01 prepare exclusions/false-positives/synthetic
  clean-vs-leak end-to-end, synthetic foreign
  NbtAad/NBTApps byte-identical through install +
  rollback incl. symlink/FIFO/hardlink/modes).
- Canonical verify expectations updated to the exact
  stale-installer list in the bundle tests that asserted
  verify-clean (11 `P18 Fix1` markers + phase12-fix2,
  phase16/17-licence, phase17-fix1/framework,
  phase18-fix1); tmp-built-bundle verify-clean assertions
  unchanged. Canonical `verify()` is therefore stale by
  exactly one item in both variants:
  `bundled installer.py != current installer.py (stale
  bundle)` — the exact expectation until integration
  bumps/rebuilds.
- Superseded matrix re-proven with the new checks:
  install-load OK exactly canonical slim+full (2), refuse
  29; `allow_superseded=True` load OK 30 (canonical +
  28 superseded 9.3.0–9.3.14), refuse only format-1
  9.2.1-rc1.
- Bundle suite (`framework/installable-routes/` discover,
  loader census **236** = 229 + 7 new): **236 ran, 235
  pass, 1 error, 0 skipped** — the single error is
  `test_rb17_02_exe_truth_on_canonical_surfaces` stat-ing
  `framework/installer-exe/MDeck-Installer-9.3.14-rc1.exe`,
  absent because the separate exe scope has rebuilt the
  exe under a newer name in parallel (exe untouched by
  this fix; integration/exe scope owns updating that
  expectation). Every installer/bundle/export test
  present passes.

## Files changed

- `framework/installable-routes/installer.py` (A19A-01
  holder/inventory, A19A-02 outer-zip parity, A19A-03
  shared nested checker + load audit, header note).
- `framework/installable-routes/build_bundle.py`
  (nested checker delegates to installer; unused
  binascii/zlib imports dropped).
- `~/workspace/mdeck-github-export/prepare.py` (RB19-01
  Phase 19 audit exclusions + fail-closed audit; export
  tree itself untouched, nothing pushed).
- Tests: new `test_phase19_fix1.py`; canonical-verify
  expectation updates listed above; `test_phase10_fix.py`
  `make_bundle` fixture now writes the shipped outer
  census and licence/trademark notice text, so synthetic
  bundles renamed to a real mdeck-suite name meet the
  A19A-02/03 pins as builder-written bundles do (a
  stored/current-date synthetic-name bundle still loads
  under the ≤20 bound, regression-tested).
- This doc. No bundle, version, dist, exe, README,
  CHANGELOG, design, logic, native or signing change;
  canonical hashes re-verified unchanged.

## Remaining gated (unchanged)

Exe scope A18A-01/02/03 + superseded embed (do not hand
the exe to anyone; RB17-01 notice substance fixed in the
current exe per audit B, restate at rebuild — RB19-02);
signing ceremony/counter/seed + signing-tool container
mirror check at integration; slim conditional floor /
full personal-only (High ×2 redistribution-only, Medium
slim floor); native QNX 0/15; parked install session;
tune vendor; AirPlay GPL in/out; hero likeness/inclusion;
export push (re-prepare + re-audit first, RB19-04).
Car-proven 0/11. Integration: bump + rebuild bundles
(never reuse 9.3.15-rc1), recount bundle suite, doc
truth pass (RB19-02), then exe scope.
