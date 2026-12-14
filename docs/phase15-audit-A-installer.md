# MDeck Phase 15 AUDIT A — installer/security (independent)

2026-12-14, PC only. Read-only except this report: no code or
other docs edited, no bundle rebuilt in the tree, nothing on
the car, nothing pushed, no authors contacted, no purchases.
`framework/installer-exe/` was not touched, read, listed or
copied (separate scope). Inputs read: `docs/constraints.md`,
`docs/phase14-integration.md`, `docs/phase14-reaudit-AB.md`,
`docs/phase14-reaudit-CD.md` (plus Phase 14 audit A / FIX2 for
fixed-vs-remaining lineage). All probes synthetic in `/tmp`:
mutated bundle copies with their own correct external sha256,
synthetic Plugins/backup, throwaway signing seed
(`bytes(range(32))`, `/tmp` only, no real key). Suites were
re-run in a `/tmp` copy of `framework/` excluding
`installer-exe/`, with `dist/`/`repos/`/`inputs/`/`design/`/
`docs/` symlinked read-only, so the workspace tree was not
written by the test runs.

Scope boundary calls, as tasked: **AB14-01 is in scope**
(signing tool is installer/security surface) and is audited
below. **CD14-01 is in scope for the generated bundle
`INSTALL.md`** (builder output); the installer concept-screen
copy half of CD14-01 is Auditor C's surface and was not
re-audited here.

## Verdict

Canonical 9.3.11-rc1 is byte-exact as claimed, honestly
UNSIGNED, exact-version gated, and preserves foreign
NBT-AAD/NBTApps byte-identical through dry-run + install +
rollback (re-proven below). A14-A1..A5 remain fixed under
direct probe; A14-A6 is fixed in-tree. **AB14-01 and
CD14-01 both remain open** (Low each, fail-closed / wording
only). One **new Medium**: a foreign manifest claiming a
selected connector with a >4300-digit leading-zero id is
invisible to the holder scan when any other parseable id is
present (A15-01) — the scan's stated fail-closed property
does not hold for that syntax. Five further new Low
(unhandled-input crashes, dry-run prediction gaps, zip
container differentials, builder publish-before-verify) and
two Info. Nothing here is a blocker for the canonical
bundles as they stand, and nothing raises the tiers:
candidate 11/11, car-proven **0/11**, MDeck-native QNX
**0/15**, overall **60–70%**.

**Severity remaining in this scope: Critical 0 · High 0 ·
Medium 1 (A15-01) · Low 6 (AB14-01, CD14-01, A15-02..
A15-05) · Info 2 (A14-A7, A15-06)** + carried residuals
(A13-A2 signing counter allocation, the maintainer decision, blocks
ceremony; bundles UNSIGNED, authenticity = out-of-band
sha256; journal checksum = integrity, not authentication;
counter-state memory opt-in while no key exists; slim
conditional / full personal-only substance is Auditor B's
scope, unchanged).

## Canonical truth re-measured

| Bundle | Size | Entries | sha256 |
|---|---:|---:|---|
| slim (conditional 260–270, not clean) | 8,871,416 B | 120 | `039d6d42552b1643d4ec1c0a8dd9f88c8407e5e89dacef22710e953b8a072891` |
| full (personal-only, do not redistribute) | 18,646,956 B | 215 | `0a9b1e3ea08d67a8a0f91daeab687085295d3e121efe66360a896541d53d9a9b` |

- All **23** `dist/*.zip.sha256` sidecars `sha256sum -c` OK.
  Builder `verify()` = `[]` (0 problems) for both bundles.
- Embedded `installer.py` byte-identical in slim, full and
  on disk: 208,518 B, sha256
  `9f57c59a6c98d2cee5b88f43409f029e58723ea75a0fad4391dd2160a78f43df`.
  `build_bundle.py` sha256 `49173a68…f35845`,
  `mdeck_sign.py` sha256 `905ec2fa…1532` (audit-start =
  audit-end; tree did not move under this audit).
- Outer entries: slim 120 / full 215, all mode `0100644`,
  create_system 3, deflate, no flags/comments/extras.
  Manifests list 118 / 213 files; connectors slim exactly
  260–270 (11 apps), full 105/112/118 + 260–272×3/274
  (19 apps, **273 absent**). No `nbt-aad`/`nbtapps`/
  `diagbridge`/hero/PNGWing entry names in either bundle.
- Nested zips: slim 18 zips / 1,100 entries, full 33 /
  1,329, no absolute/`..`/backslash entry paths, no
  duplicates, no flags/extras/comments in any canonical
  nested zip (but see A14-A7: nothing enforces this).
  Full nested perms include 30 entries at `0666`
  (AirPlay source zip) — manual extraction of that nested
  zip yields world-writable files; the installer never
  extracts it.

## Counts — independently re-run

- `framework/ci.sh` in the `/tmp` copy: **exit 0, 847 tests
  OK** (invariants OK; native vectors 2,839 lines, workers
  1,358 lines, ASan/UBSan stages pass).
- Bundle/installer suite **164 ran, exit 0** (test_bundle 16
  + phase10_fix 19 + phase10_fix2 20 + phase10_fix2_licence
  9 + phase11_fix1 19 + phase11_framework 16 + phase12_fix1
  13 + phase12_fix2 10 + phase12_framework 15 +
  phase13_framework 10 + phase14_fix2 9 + phase14_framework
  8; per-file counts also verified by loader).
- Signing suite **26 ran, OK**. Porter readiness **6 ran,
  OK**.
- **847 + 164 = 1011** reproduced; signing 26 and porter 6
  separate, as claimed. Denominators unblurred; car-proven
  0/11, native 0/15, overall 60–70% unchanged.

## Fixed — re-probed

- **A14-A1 Medium FIXED.** 240 kB of unclosed `<!--` +
  `<id>260</id>` resolves in 3.4 ms and still claims 260
  (linear `_strip_xml_comments`).
- **A14-A2 Low FIXED (gap/fake-first).** 256 hidden gap
  bytes before the central directory (CD offset adjusted,
  own correct sha256) refuse: "local data does not end at
  the central directory". (Residual container differentials
  are A15-04, a different field set.)
- **A14-A3 Low FIXED.** `check_counter_policy()` refuses
  `--counter-state` inside `Plugins/NbtAad/`, at
  `backup/mdeck-install-journal.json`, and on an HU prefix
  (`/var/opt/hmi/…`), before any write.
- **A14-A4/A5 Low FIXED** (not re-probed end-to-end this
  round; covered by the 164-suite re-run above, which
  includes the phase14_fix2 quarantine-symlink and
  FIFO/dir/mode tree-hash tests, all passing).
- **A14-A6 Low FIXED in-tree.** Throwaway-key envelope over
  canonical slim (counter 1): in-tree
  `mdeck_sign.py verify --fingerprint <grouped>` prints
  `OK: … authenticated by trusted key 56475aa75463474c,
  release_counter 1; installer pin/revocation slots checked
  (slots empty, UNSIGNED era)`, exit 0. The standalone-copy
  residual is AB14-01 below.

## Foreign / NBT-AAD preservation + superseded — re-proven

Synthetic rehearsal with the **embedded** slim installer
(extracted to `/tmp`, sha256 above): `NbtAad` (136) +
`NBTApps` (137), each with nested binary, symlink, FIFO,
hardlink (shared inode) and a 0751 file, plus a marked old
`MTools` (marker + manifest claiming 266, empty dir, FIFO,
0751 file). Default 11-app install, pinned sha256:

- Dry-run exit 0 (`KEEP NBTApps`, `KEEP NbtAad`), install
  exit 0, rollback dry-run + real rollback exit 0, second
  rollback exit 2 ("no active install journal").
- Both foreign trees **byte-identical (content, symlink
  target, FIFO, hardlink inode, modes) after dry-run,
  install and rollback**; old `MTools` restored identical
  including FIFO/empty dir/modes; backup copy of `MTools`
  was identical to the original during install.
- A user-added `MTools/user-added.txt` was quarantined to
  `backup/mdeck-rollback-quarantine/MTools/user-added.txt`
  (reported in both dry-run and real rollback), journal
  invalidated to `mdeck-install-journal.done.json`.
- NBT-AAD stays foreign/detection-only; neither bundle
  contains it; no second Android Auto path in installer,
  builder or signing code (grep clean, below).

Superseded matrix (each bundle with its own correct
sha256, current installer): 9.3.11-rc1 slim+full
install-load OK; **9.3.10-rc1 slim+full and 9.3.0-rc1 slim
refuse install-load** (exact-version message) and load
under `allow_superseded` for rollback recovery;
**9.2.1-rc1 full refuses both** (format-1), matching
`dist/SUPERSEDED.txt`. See A15-06 for two undocumented
acceptances on the rollback-load path.

## AB14-01 Low — sign-tool standalone labelling (REMAINING, in scope)

Reproduced exactly as the Phase 14 re-audit described.
`mdeck_sign.py` copied **alone** to `/tmp` (no
`installer.py` beside it), throwaway-key envelope over
canonical slim, verify with the correct grouped
fingerprint:

```
REFUSED: malformed signature envelope (ValueError)   exit 2
```

The envelope is not malformed: `check_signature()` sets
the promised `slots_note` ("installer pin/revocation NOT
checked … pin-consistency only"), then
`validate_real_bundle()` raises "installer.py not found
beside signing tool", and the generic handler at the end
of `check_signature()` mislabels it. Controls: the same
standalone copy verifying a **synthetic** bundle prints the
correct NOT-checked label and exits 0; standalone `sign`
of the real bundle refuses with the clear unvalidated
message (correct, fail-closed); in-tree verify is correct
(above). Nothing is ever blessed standalone — hence Low —
but the one output a ceremony operator would read when the
tool is copied without the tree is wrong about why.

Two adjacent standalone/parser defects in the same family,
probed this round:

- **Standalone `keygen` always refuses with a false
  reason.** `PROJECT_ROOT = parents[2]` of the copied file
  is `/` for `/tmp/mdeck_sign.py`, so every `--out` is
  "inside the project tree (/)". Fail-closed, but the
  message is untrue and there is no standalone keygen path
  at all. (Copied deeper, e.g. `/tmp/a/b/`, the "project
  tree" silently becomes `/tmp`.)
- **Pin-slot parser differential.** `_installer_pin_slots`
  reads only top-level plain `Assign` literals. An
  installer variant using `PINNED_PUBKEYS_HEX += (…,)`
  (AugAssign) or a module-level conditional reassign parses
  as **empty slots** here while the installer runtime
  would pin the key — sign-tool verify could then print
  "authenticated" for a key the installer refuses, the
  exact A14-A6 failure mode, via source form rather than
  absence. AnnAssign and spaced-hex pins fail closed
  (refuse), which is safe but inconsistent with the
  installer's own spaced-hex acceptance.

Fix direction (not done): in `check_signature()`, surface
the `validate_real_bundle` ValueError reason verbatim (or
skip real-bundle validation standalone and return the
NOT-checked label with the signature result); add a
standalone-copy test that copies only `mdeck_sign.py` to a
temp dir and verifies a real-named bundle (the shipped
test mocks `_installer_pin_slots` in-tree and never
exercises this path). Detect the project tree by layout
marker (signing tool under `framework/signing/` with
`installable-routes/installer.py` beside the framework
root); standalone, refuse keygen with an accurate
"project tree unknown" message or require an explicit
outside-tree acknowledgement. In `_installer_pin_slots`,
require exactly one top-level plain assignment per slot
and refuse any other module-level Assign/AugAssign/
AnnAssign to those names (including inside module-level
`If`/`Try` bodies).

## CD14-01 Low — generated INSTALL.md SSH explicitness (REMAINING, builder half)

`docs/constraints.md` (binding) requires the
SSH-already-unlocked assumption "in install docs and
installer UI copy", with refusal — not a workaround — if
SSH is not already unlocked, and no Enavevo route anywhere.
Current state, re-measured:

- **No Enavevo shortcut exists.** Case-insensitive grep
  for `enavevo` across `framework/installable-routes/*.py`,
  `framework/signing/*.py`, `docs/constraints.md`,
  `docs/user-guide.md`, README, CHANGELOG returns only the
  prohibitions in constraints + user-guide. The only `ssh`
  hits in installer/builder/signing code are the two
  generated INSTALL.md lines below. No SSH-opening code,
  placeholder or promise; install is PC CLI + manual copy;
  NBT-AAD/NBTApps detection-only.
- **Explicit where stated:** `docs/constraints.md:17-24`
  and `docs/user-guide.md:219-223` ("SSH-already-unlocked
  assumption (explicit): MDeck does not open SSH… no
  Enavevo exploit for opening SSH without the L4 key… SSH
  must already be unlockable via your existing legitimate
  unlock tooling before this step, otherwise stop").
- **Not explicit in the shipped operative doc.** Both
  9.3.11 bundles' `INSTALL.md` (slim 14,704 B, sha256
  `4f36bb76…f44b8`; full 19,430 B, sha256 `dbe01bc0…d504da`)
  contain exactly one SSH step, generated at
  `build_bundle.py:2021-2022`:

  > 1. Park, HU on, ENET cable in. Enable temporary SSH
  >    (Bavarian SSH client). Note head-unit IP + gateway IP.

  Zero occurrences of `enavevo`, `already-unlocked` or
  "does not open SSH" in any text entry of either bundle.
  Nothing implies MDeck opens SSH and the named client is
  existing legitimate tooling, hence Low — but INSTALL.md
  is the doc a reader actually follows at the car, and the
  constraint names install docs explicitly.

Fix direction (not done): replace the two generated lines
in `install_md()` with the explicit form, e.g. "1. Park,
HU on, ENET cable in. SSH-already-unlocked assumption
(explicit): MDeck does not open SSH and there is no
Enavevo exploit for opening SSH without the L4 key
(Sq00ky issue #86); enable temporary SSH only via your
existing legitimate unlock tooling (Bavarian SSH client),
and if SSH cannot already be enabled that way, STOP — no
workaround. Note head-unit IP + gateway IP." Add a
builder `verify()` phrase gate (like the existing
NBT-AAD wording gate) requiring `SSH-already-unlocked`,
`does not open SSH` and `no Enavevo` in INSTALL.md, plus a
test, so it cannot regress silently. **This changes bundle
bytes: it needs the usual version bump + repin**
(builder `VERSION`, installer `MIN_BUNDLE_VERSION`,
signing `MIN_SIGNABLE_VERSION`, ceremony/design pins),
never a silent 9.3.11-rc1 rebuild. Concept-screen copy
(screens 14/16) is the other half of CD14-01, Auditor C.

## New findings

### A15-01 Medium — leading-zero connector id invisible to holder scan

`_connector_ids_stripped()` converts each `<id>` token
with `int(token)` inside `try/except ValueError: continue`.
Python's int-string limit (4300 digits) makes a token of
5000 leading zeros + `266` raise ValueError, so the claim
is dropped. Probed:

- `connector_ids('<id>136</id><id>000…0266</id>')`
  (5000 zeros) returns `{136}` — the 266 claim is gone.
- End-to-end: `Plugins/NbtAad/NbtAad.manifest` claiming
  136 plus the leading-zero 266, slim `--only MTools
  --dry-run` exits **0** with `ADD 266 Tools` and
  `KEEP NbtAad`, no conflict. The foreign folder is
  preserved (never touched), but the connector-clash gate
  the scan exists for is bypassed for any lenient HU
  parser that reads leading-zero decimal (C `atoi` does).
- A manifest whose *only* id is leading-zero form returns
  no ids and does trip the no-parseable-id problem
  (fail-closed); the bypass needs one other parseable id,
  which a real foreign manifest always has (its own
  connector). Hence Medium, not Low: this is a silent
  false-clean dry-run on the exact conflict class H2
  fail-closed scanning was built for. No integrity impact
  on the bundle itself; exploitation needs a crafted or
  corrupted Plugins copy, and whether the HU loader would
  honour the second id element is unproven — the scan's
  own stated standard is "a missed holder is a connector
  clash", and by that standard this is a miss.

Fix: normalise before converting — strip leading zeros
(and `+`), and if the significant-digit count exceeds,
say, 6, record a sentinel/problem instead of converting;
never `continue` silently on a numeric token. Same for
hex tokens (strip leading zeros; cap significant digits).
Add tests: 5000-zero 266 alone and beside a parseable id,
both must claim/conflict.

### A15-02 Low — unhandled crashes on crafted inputs (traceback, exit 1)

Three probed inputs crash with a Python traceback instead
of the installer's `REFUSED:`/exit-2 contract. All fail
closed in effect (nothing installs/deletes), hence Low,
but one can burn a signed counter and one strands
rollback planning:

- **Huge decimal entity in a foreign manifest.**
  `<id>&#000…050;60</id>` (5000 zeros) or `&#999…;`:
  `_sub` in `_connector_ids_stripped` calls `int(token)`
  unguarded → ValueError propagates through
  `_scan_plugins`/`plan`/preflight; CLI exits 1 with
  traceback. (Preflight, before counter claim/journal;
  nothing written.) Fix with A15-01 normalisation: strip
  leading zeros, cap significant digits, return `?` for
  out-of-range codepoints without converting huge strings.
- **Huge gateway octet.** `_check_gateway('169.254.1.' +
  '9'*5000)` raises ValueError from `int(part)` instead of
  refusing; same via a journal whose `gateway` field
  carries it (checksum recomputed) — `_journal` crashes
  rollback before any deletion, journal kept. Fix:
  length-check each octet (`len(part) <= 3`) before
  `int()`. Audit the remaining `int()` sites the same way:
  `_bundle_version` components in installer + signing
  (currently caught generically / mislabelled, fail-closed)
  should length-cap too.
- **Non-UTF8 symlink target in a replaced tree.**
  `_tree_hashes` does `sha(os.readlink(path).encode())`;
  a symlink to `bad-\xff-target` in a marked `MTools`
  makes dry-run exit 0 (`REPLACE … [backup first]`) and
  install crash with `UnicodeEncodeError`, exit 1, before
  the journal (Plugins intact, backup empty in the probe;
  a signed install would already have claimed/burned its
  counter). The same crash in rollback backup verification
  would strand rollback with journal kept. Fix:
  `os.fsencode(os.readlink(path))` (surrogateescape-safe),
  and add a non-UTF8 symlink-target test through
  install + rollback. Note the journal format change is
  nil for UTF-8 targets (same bytes hashed).

### A15-03 Low — dry-run does not validate exactly what install validates

The exactness claim is stated in installer docstring,
`preflight_install` docstring, CLI dry-run output and
generated INSTALL.md ("Dry-run validates exactly what
install validates"). Two deterministic counterexamples
probed (plus A15-02's symlink case):

- **Parent is a file.** `--plugins /tmp/…/afile/Plugins`:
  dry-run exits 0 (`ADD 266…`, "install would create it",
  NEXT line invites the same command without `--dry-run`);
  install exits 2 `ERROR: [Errno 20] Not a directory`.
  Same shape for `--backup` under a file. The
  counter-state placement check already validates its
  nearest existing ancestor is a folder (A14-A3 fix);
  plugins/backup do not.
- **Replaced tree over the hash cap.** Marked `MTools`
  containing a 513 MiB sparse file: dry-run exits 0;
  install refuses `tree … over size cap for hashing`
  after creating dirs (and, signed, after claiming the
  counter). `_tree_hashes` on replaced folders runs only
  in `install()`, never in preflight. (Entry-count cap is
  already predicted via the 5000-file scan cap; the
  512 MiB byte cap and unreadable-file cases are not.)

Fix: in `preflight_install`, validate nearest existing
ancestor of plugins/backup is a directory (mirror
`_check_counter_state_placement`), check writability of
existing plugins/backup (or nearest ancestor) with
`os.access`, and compute `replaced_hashes` in preflight,
returning them to `install()` so dry-run and install hash
the same trees once (also removes the install-time
re-hash race window). If hashing replaced trees in
dry-run is judged too slow, soften the exactness claim in
all four places instead — but the claim is a stated design
invariant, so preflight hashing is the consistent fix.
Add dry-vs-install prediction tests for both cases.

### A15-04 Low — zip container differentials beyond A14-A2

`_check_zip_container` (installer + signing mirror)
ignores the EOCD entry counts, and `_check_bundle` /
`bundle_identity` ignore central-directory disk/system
fields. Mutations of canonical slim, each with its own
correct external sha256, all **load**:

- EOCD `n_total=1` (120 entries present) — an extractor
  honouring the count sees only `INSTALL.md`.
- EOCD `n_disk=1`, `n_total=120`, disk fields 0.
- First central entry `disk_number_start=1`
  (`info.volume == 1`).
- First central entry `create_system=0` with DOS
  attributes `0x27` in the external-attr low byte
  (readonly/system/hidden/archive on DOS extractors),
  perm bits still `0644`.
- Central `internal_attr=1`.

Control: 256 junk bytes appended inside the CD region
(cd_size adjusted) **refuse** (zipfile bad-magic), so the
CD tail is anchored in practice. The external sha256
covers exact bytes, so exploitation needs the crafted
bundle's hash pinned and a different extractor used —
exactly the differential class A12-L5/A14-A2 exist to
prevent, hence Low. Fix in both tools: require
`n_disk == n_total == len(infos)`, and per entry
`info.volume == 0`, `info.create_system == 3`,
`info.internal_attr == 0`, external-attr low byte 0.
Canonical bundles already satisfy all of these (above),
so no rebuild is forced by the check itself — but the
installer change still rides the next version bump.

### A15-05 Low — builder can publish a failed-verify bundle under the canonical name

`build()` does not validate variant/groups consistency,
and `main()` writes zip + sidecar first, verifies after,
and leaves both in place on failure. Probed in the `/tmp`
copy:

- Library: `build(out, groups=('apps',), variant='custom')`
  writes `mdeck-suite-9.3.11-rc1.zip` (8,871,243 B,
  sha256 `2d63bf4b…ad9a6a6a`, slim content under the full
  name) + correct sidecar; `verify()` then reports
  `real mdeck-suite bundle variant must be full or slim,
  not custom`. Artefact and sidecar remain.
- CLI: `build_bundle.py --out …/mdeck-suite-9.3.11-rc1.zip
  --groups apps,optional-extras` exits 1 with
  `verify_problems: [full bundle must contain all
  groups…]`, leaving the 9,716,324 B zip
  (`833e7396…22a`) and its matching sidecar in place.

With `--force` aimed at `dist/`, this overwrites the
canonical bundle with a failed-verify one whose sidecar
matches its own bytes; only the exit code and
`verify_problems` JSON say it is bad (the 9.3.8-rc1
failed-verify history shows this failure mode is real).
Installer exact-version/filename/label gates refuse to
install such bundles, hence Low, not higher. Fix:
validate in `build()` before reading inputs — `slim` iff
groups == `('apps',)`, `full` iff groups == all groups,
`custom` refused for a real `mdeck-suite-<VERSION>` name
(or renamed synthetic) — and make `main()` build to a
temp name, verify, and only then publish (or delete/
quarantine zip+sidecar on verify problems). Add tests for
both probed invocations.

### A14-A7 Info — nested holder/payload opacity (REMAINING, optional)

Re-probed, unchanged: a foreign folder whose nested
DescFile (`Foreign/sub/F.xml`) claims 266 is invisible to
the scan (dry-run exit 0, `ADD 266` + `KEEP Foreign`;
only top-level `*.xml` and manifest-like names at any
depth are scanned), and a chain-repaired slim whose
nested `SportDeck_ALL_Images.zip` contains `../../evil`
+ `/abs` entries loads via `load_bundle` (nested zips are
hash-pinned opaque files, never extracted by the
installer). Canonical nested zips are clean (census
above). Defence-in-depth only: consider scanning nested
`*.xml` fail-closed like manifest-like names, and a
builder-side nested-zip path/mode audit in `verify()`
(which would also catch the full bundle's 30 nested
`0666` entries). Optional; not a blocker.

### A15-06 Info — rollback-load/history acceptances wider than documented

- `_history_counters` reads only the first 100 sorted
  `mdeck-install-journal.done*.json` names and silently
  ignores the rest: probed with 100 counter-1 records +
  one counter-99 record sorting last, it returns max 1.
  The backup dir is trusted and `--counter-state` is the
  durable memory, so this is Info; still, anti-downgrade
  history should refuse/warn loudly past the cap rather
  than truncate silently (mirror `_journal_done_name`,
  which refuses past 99).
- Rollback-load (`allow_superseded`) accepts **newer**
  bundles, not only superseded ones: a chain-repaired
  `mdeck-suite-9.3.12-rc1-slim` refuses install-load
  ("newer bundle…") but loads under `allow_superseded`
  with era-label exemption. Journal bundle+sha256 identity
  and the folder/file allowlists still bind deletion
  scope, and recovery with an older installer is arguably
  a feature — but `SUPERSEDED.txt` and the installer
  header describe only the 9.3.0–9.3.10 rollback range.
  Either document newer-bundle rollback recovery as
  intentional or bound `allow_superseded` to
  version < current. Synthetic-named bundles likewise
  roll back without the install-side
  `--allow-synthetic-bundle` gate (warning printed;
  journal identity still binds) — document or gate for
  symmetry.

## Host-fixable vs gated

- Host-fixable now (next version bump + repin where
  bundle bytes/installer change): A15-01 (holder-scan
  normalisation), A15-02 (int-length caps + `fsencode`),
  A15-03 (preflight ancestor/writability/replaced-hash),
  A15-04 (EOCD/central field strictness, both tools),
  A15-05 (builder variant/groups + verify-before-publish),
  AB14-01 (standalone labelling + keygen root + pin-slot
  parser), CD14-01 builder half (INSTALL.md explicit line
  + verify phrase gate), A14-A7/A15-06 (optional Info).
  Every installer/builder change above alters the embedded
  installer or INSTALL.md, so they must ride one bump
  (never reuse 9.3.11-rc1) with sidecars, ceremony pins
  and design relabel updated at integration.
- the maintainer/upstream gated (unchanged): A13-A2 counter
  allocation + ceremony go/seed storage; parked install
  session; hero inclusion; export push; installer-exe
  rebuild for 9.3.11 (separate scope, untouched here).
- Car/SDP-gated (unchanged): car-proven 0/11,
  HealthOwlFS W20204I load, native QNX 0/15, connector
  273, MStrobe gates.

## Bottom line

9.3.11-rc1 slim/full are byte-exact, honestly UNSIGNED,
exact-version gated (9.3.10 refused for install, rollback
recovery intact, 9.2.1 format-1 refused both ways), and
preserve NBT-AAD/NBTApps byte-identical detection-only
through dry-run + install + rollback; the 1011-test claim
(847 ci + 164 bundle, signing 26, porter 6) is
independently reproduced. AB14-01 (sign-tool standalone
labelling) and CD14-01 (generated INSTALL.md
SSH-already-unlocked explicitness) remain open Low in
this scope, with no Enavevo shortcut anywhere. New this
round: one Medium holder-scan bypass (leading-zero
connector id, A15-01), five Low (crafted-input crashes,
dry-run prediction gaps, zip container differentials,
builder publish-before-verify, plus the AB14-01/CD14-01
pair), two Info. All are host-fixable on the next bump;
none blocks the canonical bundles as they stand, and
tiers stay candidate 11/11, car-proven 0/11, native 0/15,
overall 60–70%.
