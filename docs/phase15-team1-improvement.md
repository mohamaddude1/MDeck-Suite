# MDeck Phase 15 Team 1 — improvement / logic / signing / native

2026-12-14, PC only. Scope: `framework/mdeck`,
`framework/native`, `framework/signing`, `framework/release`,
`framework/tests`, plus `docs/signed-updates.md` reconciliation
and this file. Not touched/read by this team:
`framework/installer-exe/`, `design/`,
`framework/installable-routes/` (Team 3), no dist rebuild, no
version bump (coordinator integration), no car, no push, no
authors, no purchases, no real signing key. Canonical remains
**9.3.11-rc1** slim/full UNSIGNED; car-proven **0/11**,
MDeck-native QNX **0/15**, overall 60-70% — nothing here
raises a tier or claims car/native proof. Hand-back always,
fail-closed and honest labels preserved throughout.

Inputs: `docs/constraints.md` (no Enavevo SSH shortcut;
SSH-already-unlocked assumption — no SSH code added anywhere
in scope), `docs/phase15-audit-D-logic.md` (H1-H2, M1-M6,
L1-L6), AB14-01 from `docs/phase15-audit-A-installer.md`.

## Findings fixed

- **H1 clear resolve-other-bank** (`mdeck/f90logic.py`):
  `_resolve_blocked()` refuses `resolve_unresolved_reply` and
  the caller-asserted twin for any address while a canonical
  sequence is outstanding unless it is the outstanding ECU in
  a resolvable state; `_addr`/`_snapshot`/`state` are never
  overwritten mid-sequence. Two-bank audit probe is a
  regression test; the outstanding step reply stays feedable.
- **H2 snapshot consumption** (`mdeck/f90logic.py`): confirm
  consumes the snapshot (`_snapshot_consumed`); request/
  confirm after verified/still-present/not-verified refuse
  until a fresh `record_snapshot_reply`. Age-fresh is no
  longer outcome-fresh. Fresh snapshot with faults re-arms;
  resolve-by-fresh-read re-arms its own snapshot.
- **M1 collector order** (`mdeck/collector.py`,
  `mdeck/writeops.py`): bound path runs `actions` in caller
  order through `run_sequence` (per-actuation gate, hand-backs
  ungated); partitioning remains only for early-refusal
  extraction. `run_sequence` skips remaining actuations after
  a failure but still extracts every remaining true hand-back.
  Mixed `[handback, actuation]` order preserved; STOP-as-
  actions 23/23 under contention unchanged (existing tests).
- **M2 handback_actions flag** (`mdeck/writeops.py`): every
  `handback_actions=` entry must have `handback is True`;
  unflagged entries refuse structured (index-aligned, named),
  send nothing, remaining true hand-backs still run. Collector
  inherits it on both paths.
- **M3 tune read-back phase/tier** (`mdeck/writeops.py`):
  placeholder pending read-back records bank state at most,
  never `current`/confirmed, withdraws a contradicted stale
  claim; sendable read-back is dropped before the primary
  reply and before the second-bank reply; after a refused/
  unknown primary, both-at-wanted is labelled unresolved/not
  confirmed with restore offered (split/mismatch judging
  unchanged). `simulate_all` updated, still 48 checks.
- **M4 counter-plan validator** (`signing/counter_plan.py`):
  bound is the signer's `MAX_RELEASE_COUNTER = 999999999`
  (pin-equal test against `mdeck_sign`), `start+1` and
  `floor_counter` in bound, type-strict `version`, real
  calendar date, `--check` reads capped (64 KiB), no-follow,
  regular-file, duplicate-key refusing. the maintainer's A13-A2/C02
  decision itself remains his.
- **M5 porter readiness** (`release/release_core/
  porter_readiness.py`): `--host` presence is
  present-unverified, never READY — qcc must report 4.4.2,
  Go must report 1.27.3, pair must hash to the pinned
  W20204I pair (symlink pair refused). Evidence validates
  `libscreen` (absent-or-HU-dump-link-input; bundled/
  redistributed/downloaded refuse, "never bundled" negation
  honoured), `pair_source` HU wording, python/pillow version
  shapes, real date, type-strict version; `--check` read is
  capped/no-follow/duplicate-refusing.
- **M6 Makefile qnx honesty** (`native/Makefile`,
  `native/README.md`): `make qnx` refuses (no real RHMI
  plugin/DescFiles/worker/HSFZ sources; 0/15) after
  `qnx-check`; the stub build is `make qnx-stub` with a
  "STUB link-shape only, NOT a payload, do not stage"
  banner. `qnx-check` parses `qcc -V` for 4.4.2 and
  sha256-checks the pair against the pinned hashes; runtime
  soname absence is noted, not silent; QNX and host nm gates
  cover `mdeck_` + `mw_` undefined and sole-export
  `pluginAppInfo`.
- **L1 / AB14-01 standalone sign-tool** (`signing/
  mdeck_sign.py`): standalone verify of a real-named bundle
  refuses naming the missing installer + pin/revocation
  NOT-checked label, never "malformed envelope", never
  blessed; synthetic standalone verify keeps the
  pin-consistency-only label. Project tree is detected by
  layout marker (`framework/signing/` + `docs/constraints.md`
  + `framework/mdeck/`); standalone keygen refuses with an
  accurate project-tree-unknown message and creates nothing.
  Pin parser requires exactly one plain top-level assignment
  per slot — AugAssign/AnnAssign/Delete/duplicate/conditional
  (If/Try) reassign refuse; spaced hex normalised; installer
  read capped/no-follow. Standalone-copy subprocess test
  added (the shipped suite only mocked in-tree).
- **L2 accent `factory`** (`mdeck/writeops.py`): name reserved
  (case-insensitive); probation can no longer be disarmed by
  acking an accent write.
- **L3 type/shape** (`mdeck/f90logic.py`, `mdeck/writeops.py`):
  DA2E provenance case/whitespace-normalised (non-string
  provenance refuses); `ScanPlan.accept_reply` requires the
  expected address in the plan (0x50 dropped); strobe
  `on`/`ok` type-strict bool/`is True` in front/rear/beam and
  handback/timed/FLM results; flap `tick` validates finite
  numeric `now`/`last_sent`, broken clock hands back with no
  re-send.
- **L4 shape** (`mdeck/workers.py`, `mdeck/writeops.py`):
  history `copy_name` refuses `.`/`..`/backslash/control;
  CBS header-only cluster relist lands unresolved with bounded
  retry/finish recovery, not `done`; xDrive capability is
  exact 4 bytes.
- **L5 signing strictness/labelling** (`signing/mdeck_sign.py`):
  envelope `format` type-strict int (also pin-file and
  counter-state formats, envelope/pin field types);
  `expected_pub`/`expected_fingerprint` caller errors name
  the input; bundle-identity and real-bundle validation
  refusals are distinct from envelope malformation.
- **L6 ceremony/docs/native-audit labelling**
  (`signing/ceremony_dryrun.py`, `docs/signed-updates.md`,
  `mdeck/native_readiness.py`): D01 scan widened
  (`seed.txt`, `rehearsal*`, `*.seed`, `*seed*`, `*.pem`,
  `*pin*.json`, broken symlinks via lexists); D03
  `signature_beside` uses lexists; ceremony D02 reuses the
  sign tool's strict pin parser. Signed-updates Design
  reconciled to the implemented detached `.sig.json`
  envelope format 1 (manifest-format-3/`bundle-manifest.sig`
  marked superseded). Native audit strips C/Makefile comments
  before regex/needle checks and labels itself textual;
  MSTROBE gate renamed to state the macro is not referenced
  by C sources; SDP route E cost fixed to "not worth it".

## Partial / remaining

- Nothing in H1-H2/M1-M6/L1-L6 is left partial host-side.
- Remaining, unchanged and not host-fixable here: car-proven
  0/11 and native QNX 0/15 (licensed SDP 6.5 + framework pair
  + RHMI/DescFiles/HSFZ/worker build-work + parked proof);
  signing ceremony C01-C03 the maintainer decisions (go, counter
  allocation, seed storage) — bundles stay UNSIGNED, pin
  slots empty, no real key; tune vendor/AirPlay/extras/hero
  decisions; dist rebuild + version bump are coordinator
  integration. The Makefile `qnx-stub` compile itself is
  still unexercised (no qcc on this box; refusal verified).

## Files changed

- Logic: `framework/mdeck/f90logic.py`,
  `framework/mdeck/writeops.py`, `framework/mdeck/collector.py`,
  `framework/mdeck/workers.py`, `framework/mdeck/native_readiness.py`
- Native: `framework/native/Makefile`, `framework/native/README.md`
- Signing: `framework/signing/mdeck_sign.py`,
  `framework/signing/counter_plan.py`,
  `framework/signing/ceremony_dryrun.py`,
  `framework/signing/test_phase15_team1_signing.py` (new)
- Release: `framework/release/release_core/porter_readiness.py`,
  `framework/release/test_porter_readiness.py` (+3 tests)
- Tests: `framework/tests/test_phase15_team1.py` (new, 18
  tests); old tests updated to the new interlocks in
  `test_phase10_logic_fix.py` (H2 fresh snapshot),
  `test_phase11_fix2_logic.py` + `test_phase12_fix3_f90.py`
  (M3 placeholder), `test_phase12_fix2_f90.py` +
  `test_phase13_fix_logic_installer.py` (M3 second-bank reply)
- Docs: `docs/signed-updates.md`, this file

## Tests (exact counts)

- `framework/ci.sh`: **CI OK** — invariants OK, native
  vectors **2,839** lines, workers **1,358** lines,
  ASan/UBSan OK, test stage **865 tests OK** (847 + 18 new
  Phase 15 Team 1). `writeops.simulate_all()` 48 checks.
- Signing suite (`framework/signing`, unittest discover):
  **33 tests OK** (26 + 7 new). Includes ceremony dry-run
  D01-D13 against canonical identity as designed; no bundle
  signed, throwaway key deleted.
- Porter suite (`framework/release`, unittest discover):
  **9 tests OK** (6 + 3 new). `--host` on this box remains
  NOT READY (no qcc/pair/Go), which is correct.
- `make -C framework/native qnx` and `qnx-stub` both refuse
  here with "REFUSED: qcc not found" (exit 2 from make), no
  `out-qnx` produced.
