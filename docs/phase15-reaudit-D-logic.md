# MDeck Phase 15 RE-AUDIT D — logic / signing / native (independent)

2026-12-14, PC only, read-only except this file. No car contact,
no push, no authors contacted, no purchases, no real signing
key or ceremony, `framework/installer-exe/` not touched or
read. Canonical audited: **9.3.12-rc1** slim/full UNSIGNED,
candidate 11/11, car-proven renumbered set **0/11**,
MDeck-native QNX **0/15**, overall **60-70%** — nothing here
raises a tier. Inputs: `docs/phase15-audit-D-logic.md`
(H1-H2, M1-M6, L1-L6), `docs/phase15-team1-improvement.md`,
`docs/phase15-integration.md` (A15-04), AB14-01 as carried in
Audit D L1. Probes synthetic only (`/tmp/p15rd/probe.py`,
~120 checks incl. variants beyond the shipped regressions;
throwaway seed `bytes(range(32))`, fake qcc/go, dummy pair;
canonical bundles read-only for hash/entry/unsigned checks).

## Verdict

**H1-H2, M1-M5, L1-L6: closed** (evidence per finding below).
**M6: closed for the Makefile, one Medium residual** — the
CMake mirror of the native build was not brought under the
same honesty rules and still builds the stub under
`MDECK_QNX=ON` on presence alone (R-M1). AB14-01 standalone
labelling and the A15-04 signing zip mirror both hold under
independent probes. Signing readiness/counter mechanics and
porter/Makefile native blockers are honest; three Low
labelling/parser residuals and four Info notes remain, all
host-fixable.

**Severity remaining: Critical 0 · High 0 · Medium 1 ·
Low 3 · Info 4.** All residuals host-fixable; the gated list
at the end is unchanged. No residual, fixed or not, moves
car/native proof.

## Counts (independently re-run, /tmp copy excl. installer-exe)

- Signing suite: **37/37 OK**, exit 0 (33 + 4 A15-04).
- Porter suite: **9/9 OK**, exit 0.
- Ceremony dry-run: **D01-D13 all pass**, exit 0; canonical
  pins re-measured by this auditor — slim 8,873,902 B / 120
  entries / sha256 `b333ef91…a0`, full 18,649,825 B / 215 /
  `56a2f1e4…1e`, both UNSIGNED (no `.sig.json` beside, broken
  symlink included), no hero/PNGWing entry names; pin slots
  `PINNED_PUBKEYS_HEX=()`, `REVOKED_KEY_IDS=frozenset()`.
- `writeops.simulate_all()`: ok, **48 checks**.
- Native audit re-measured: checklist **4 pass / 0 gap /
  5 blocked**; workers **61/61/61** declared/defined/
  exercised, **1,358 total / 1,026 unique** vectors, 60
  kinds; logic **25/24** declared/exercised (+1 classified
  edge-only `mdeck_voltage_config_default`), **2,839 /
  2,663**, 22 kinds; Makefile gates **15/15**; SDP citations
  **15/15**, blocker citations **22/22**, blocked items
  **16** (sdp 1, framework-pair 3, toolchain 2, build-work
  5, car-capture 3, moe-decision 2). No qcc, no Go, no pair
  on this box; porter `--host` correctly NOT READY
  (qcc/pair/Go not ready, Pillow ready).
- `framework/ci.sh` test stage count is **865** as claimed
  (invariants OK, native vectors 2,839, workers 1,358,
  ASan/UBSan OK in both runs). Honest caveat: this auditor
  did not get one clean exit-0 ci run in the /tmp copy —
  run A was 864 pass + 1 error from a copy omission
  (`framework/QNX-PORT.md` not copied), run B 862 pass + 3
  errors from `/tmp` ENOSPC (tmpfs 99% full, not this
  tree's doing). All 4 affected tests pass individually.
  Integration's exit-0 claim is consistent with that, but
  it is not independently reproduced end-to-end here.

## Closure, finding by finding

- **H1 FIXED.** Two-bank probe: resolve-other-bank (reply
  and caller-asserted twin) refused with "outstanding",
  `_addr`/`state` untouched, outstanding 0x13 step reply
  still feedable; resolve after `abandon()` works and
  re-arms its own snapshot. `_resolve_blocked` also refuses
  sequence-incomplete resolves.
- **H2 FIXED.** Verified, still-present, caller-labelled
  not-verified and abandon outcomes all refuse re-request/
  direct confirm on the consumed snapshot; a fresh
  reply-parsed snapshot with faults re-arms and confirms.
  Age-fresh is no longer outcome-fresh.
- **M1 FIXED.** Mixed `[handback, actuation, handback]`
  runs in caller order; gate flipping false mid-list and
  transport failure mid-list both extract every remaining
  true hand-back, skip later actuations, replies stay
  index-aligned.
- **M2 FIXED.** `handback_actions=` entries unflagged,
  `handback=1`, `handback="yes"` and `None` all send
  nothing, refuse structured, remaining true hand-backs
  still run; collector early-refusal path inherits it
  (only the true hand-back in `actions` sent).
- **M3 FIXED.** Placeholder read-back (complete, split)
  never confirms and never claims `current`; sendable
  read-back before primary reply and before second-bank
  reply is dropped with pending retained; refused-primary
  both-at-want is unresolved/not-confirmed with `current`
  withdrawn. (Info R-I3 on the incomplete-placeholder
  label; second-bank-refused + both-at-want read-back
  confirms on caller-asserted evidence — the stated
  contract limit, not a phase bypass.)
- **M4 FIXED.** Counter bound pin-equal to signer
  `MAX_RELEASE_COUNTER = 999999999`; start 1.5e9, start=MAX
  distinct, floor=MAX+1, `version: true`, `2026-99-99`,
  `2026-02-31`, bool/float start, non-the maintainer `decided_by` and
  unknown keys all refuse; start=MAX-1 distinct and
  sign-one-form start=MAX validate. `--check` read refuses
  duplicate keys, symlink, oversize and FIFO. the maintainer's
  A13-A2/C02 decision remains his.
- **M5 FIXED** (Low R-L1 on version parsing). Evidence:
  missing/bundled `libscreen`, forum `pair_source`,
  banana python/pillow, `2026-99-99`, `version: true`,
  SDP 8.0 and wrong Go all refuse; good evidence passes;
  read refuses duplicate/symlink/oversize/FIFO. Host probe
  on this box NOT READY with present-unverified labelling.
- **M6 Makefile FIXED; CMake residual R-M1.** `make qnx`
  and `make qnx-stub` both refuse here (no qcc, exit 2, no
  `out-qnx`); stub target/banner, `qnx-check` 4.4.2 parse +
  pinned-pair sha256, soname-absence note, nm gates over
  `mdeck_`+`mw_` and sole-export `pluginAppInfo` all
  present in source and text-pinned by the Phase 15 test.
  Fake qcc + wrong-hash dummy pair refuses at the pair
  hash. `qnx-stub` compile itself remains unexercised
  (no qcc) — gated, stated in integration.
- **L1 / AB14-01 FIXED.** Standalone copy of
  `mdeck_sign.py` alone in /tmp: verify of a real-named
  synthetic bundle refuses rc 2 naming "installer.py not
  found" + pin/revocation NOT checked, never "malformed
  envelope", never blessed; synthetic standalone verify
  passes with the NOT-checked label; standalone keygen
  refuses "project tree unknown" and creates nothing;
  standalone sign of a real bundle refuses with the same
  named message, no envelope written, counter-state not
  created (counter not burned). In-tree verify labels
  "slots empty, UNSIGNED era". Pin parser refuses
  AugAssign/AnnAssign/Delete/duplicate/conditional forms
  and normalises spaced hex (Low R-L2 on remaining rebind
  shapes).
- **L2 FIXED.** `factory`/`FACTORY`/`Factory` accent names
  reserved; copper ack applies and probation stays armed.
- **L3 FIXED.** DA2E provenance `da2e`/` DA2E ` blocked
  uncalibrated, non-string provenance refused; scan
  `accept_reply(0x50, 0x50)` dropped, 0x5D accepted;
  strobe `on`/`ok` type-strict (`1`, `"true"`, `0`,
  `"false"` all refuse, nothing emitted); flap `tick`
  with NaN/inf/string `last_sent` and NaN/inf `now` hands
  back with no re-send (fresh-flap probes).
- **L4 FIXED.** History `copy_name` `..`/`.`/backslash/
  control/`/` refused (Info R-I2 on colon); CBS
  header-only cluster relist lands unresolved with retry
  recovery; xDrive capability exact-4-bytes only.
- **L5 FIXED.** Envelope `format: true`/`1.0` refused;
  `expected_pub`/`expected_fingerprint` caller errors name
  the input; counter bool refused.
- **L6 FIXED.** Ceremony D01 catches `seed.txt`,
  `SEED.TXT`, `rehearsal`, `x.seed`, `.seed`, `my-pin.json`,
  nested `sub/seed.txt` and broken-symlink envelopes
  (real signing/+dist scan: no stray material); D03
  lexists; `docs/signed-updates.md` Design reconciled to
  detached `.sig.json` format 1 with manifest-format-3
  marked superseded/must-not-build; native audit strips
  C/Makefile full-line comments, labels itself textual,
  MSTROBE gate renamed to state the macro is unreferenced,
  SDP route E cost "not worth it" (Low R-L3 on remaining
  textual-audit shape).
- **A15-04 FIXED.** Signing mirror predicate is identical
  to the installer's (same EOCD count check, same central
  `volume`/`create_system`/`internal_attr`/external-low-byte
  predicate — compared against `installable-routes/
  installer.py`, not installer-exe). Probes refuse: EOCD
  n_disk/n_total individually and both-wrong, EOCD disk/
  cd_disk nonzero, central volume/internal_attr on first
  **and second** entries, `create_system` 0 and 10,
  external low byte on second entry; clean synthetic
  identity passes. External-attr mid byte (bits 8-15) is
  accepted by signer and installer alike — parity, not a
  differential.

## Signing readiness / counter (honest)

Bundles UNSIGNED, pin slots empty, no real key, ceremony
C01-C03 still the maintainer decisions. `MIN_SIGNABLE_VERSION =
(9, 3, 12, 1)` matches canonical; counter-plan validator
(M4), counter-state reuse refusal (dry-run D09/D13),
standalone labelling (AB14-01) and zip mirror (A15-04) all
hold. Nothing in the signing path claims authenticity
without an out-of-band pin; self-consistency-only and
NOT-checked labels are explicit wherever they apply.

## Porter / Makefile native blockers (honest)

Native remains **0/15** everywhere it is stated: porter
host probe tier, evidence validator, Makefile refusal/
stub banner, native audit checklist (RHMI/parked hard-
blocked, present-but-unverified = gap), blocked-items
16 with citations 22/22. SDP cost/entitlement UNVERIFIED,
pair is link-input-only/never bundled, libscreen
absent-or-HU-dump. The one dishonest-by-omission surface
is CMake (R-M1).

# Residuals

## Medium

### R-M1. CMake `MDECK_QNX=ON` builds the stub on presence alone

- `framework/native/CMakeLists.txt` still calls itself
  "CMake mirror of the Makefile" but was not updated for
  M6: any `qcc` on PATH (no `-V` version/licence parse),
  pair files merely `EXISTS` (no pinned W20204I sha256),
  no `qnx` refusal, no stub banner. Probe: fake qcc
  reporting "qcc 8.0.0 evaluation" + dummy wrong-hash pair
  `.so`s → configure and build both exit 0, producing
  `libMDeckCodes.so` (sole export `pluginAppInfo`, the
  link-shape stub) with zero stub/not-a-payload warnings
  in the output. A porter using the CMake route gets
  exactly the stageable-looking stub M6 removed from the
  Makefile route, against a wrong toolchain/pair the
  porter gate would refuse.
- Fix (host): mirror M6 in CMake — refuse `MDECK_QNX`
  outright until real plugin/worker sources exist, or
  rename to a stub option with version parse (R-L1 shape),
  pair hash check and a configure/build-time
  "STUB link-shape only, NOT a payload, do not stage"
  banner. Native payload stays 0/15 either way.

## Low

### R-L1. qcc version check is substring, porter + Makefile

- `porter_readiness.host_probe`: `"4.4.2" in out` — fake
  qcc reporting `14.4.20` or `4.4.20` marks the sdp-qcc
  item ready/verified. Makefile `qnx-check`:
  `grep -q "4\.4\.2"` — same fake passes the version stage
  (then refuses on pair hash, probed). Backstops keep this
  Low: pair sha256 still gates both routes, `make qnx`
  refuses regardless, and a real wrong qcc would refuse
  the `-V4.4.2,gcc_ntoarmv7le` compile target. Go parsing
  is already word-bounded (`go1.27.30` correctly not
  ready); align qcc to a bounded version token.

### R-L2. Pin-slot parser misses non-assignment rebind forms

- `_installer_pin_slots` refuses Assign/AugAssign/
  AnnAssign/Delete/conditional reassigns, but probed
  forms still parse as the plain empty slots while the
  installer runtime would rebind: walrus
  `(PINNED_PUBKEYS_HEX := (…))`, `from … import … as
  PINNED_PUBKEYS_HEX`, class-body `global` assignment,
  `globals()['PINNED_PUBKEYS_HEX'] = …`, and `for
  PINNED_PUBKEYS_HEX in […]`. Same shape as the AugAssign
  case the parser was hardened for: signer could label
  slots empty/embedded-pinned differently from the
  installer. Low because the shipped installer uses one
  plain assignment per slot (D02-verified) and
  `validate_real_bundle` executes that same installer
  file, so this is drift/labelling risk, not an attacker
  boundary. Fix: refuse any other module-level Name
  store/import/walrus/for-target touching the slot names,
  or compare against the executed module's values.

### R-L3. Native textual audit: string/trailing-comment needles, M6 gates unlisted

- Comment stripping covers C comments and full-line
  Makefile comments, but `_declared` still counts a name
  inside a string literal (`"mw_fake(int);"` declares
  `mw_fake`, probed) and Makefile gates still pass on a
  trailing comment (`FOO=bar # -V4.4.2,…`, probed). The
  15 Makefile gate needles also do not include the M6
  surfaces (qnx refusal text, qnx-stub banner, pair-hash
  check, 4.4.2 parse), so `audit_native` alone would not
  catch an M6 regression — the Phase 15 test text-pins
  those, so ci would. Audit is labelled textual/not-a-
  compiler-proof and counts are correct today; Low
  labelling completeness. Fix: strip string literals for
  declared/used, strip trailing Makefile comments, add
  the M6 needles (and CMake, per R-M1) to the gate list.

## Info

- **R-I1.** Porter evidence negation is narrow:
  "HU-dump link input, never bundled/redistributed"
  (libscreen) and "porter copy from the maintainer's HU, never
  bundled/redistributed" (pair_source) both refuse —
  the negation strip removes "never bundled" but leaves
  "/redistributed". Fail-closed false positive on honest
  wording; widen the negation pattern.
- **R-I2.** History `copy_name` accepts `a:b` (also
  `...`, `a..b`, `.hidden`, `a b` — safe filenames),
  emitting `history-copy:a:b:` where colon is the plan
  delimiter. Traversal/control shapes (the L4 finding)
  are refused; refuse `:` before a file worker inherits
  the encoding.
- **R-I3.** Tune placeholder incomplete read-back
  (`{0x12: 2, 0x13: None}`) records bank state and keeps
  pending unresolved, but leaves `current=1` claimed
  while `bank_current[0x12]=2`; the sendable incomplete
  path withdraws `current`. Label inconsistency only —
  nothing confirms, set/restore stay blocked while
  unresolved.
- **R-I4.** Standalone sign of a real bundle refuses
  correctly (named installer-missing, no envelope, no
  counter burn) but via the generic `ERROR: ValueError:`
  prefix rather than `REFUSED:` like verify/keygen.
  Labelling polish only.

# Verified good (probed, no finding)

- Registry/FLM01/twin-DME and Phase 14 D fixes hold via
  ci invariants + 865-test stage; `simulate_all` 48/48.
- No Enavevo SSH shortcut in `framework/mdeck/`,
  `framework/native/`, `framework/signing/`,
  `framework/release/` (grep clean); NBT-AAD foreign/
  detection-only, HSFZ-only, no second AA path.
- Signing in-tree: envelope binds bundle name + bundle/
  manifest sha256 + counter; revoked/non-pinned refuse;
  counter-state refuses reuse; dry-run D01-D13 pass with
  throwaway key deleted; canonical 9.3.12-rc1 pins exact.
- Native blockers honest: 0/15, SDP UNVERIFIED, citations
  15/15 + 22/22, host vectors labelled host parity.

# Host-fixable vs car/SDP/the maintainer-gated

Host-fixable now: R-M1, R-L1-L3, R-I1-I4 (all above;
R-M1 is build-entry labelling/gating, not the SDP build).

Car/SDP/the maintainer-gated, unchanged: car-proven 0/11 (renumbered
set, HealthOwlFS W20204I load, touch beyond key row,
DA2E/speed/ignition/engine witnesses, flap S63 variant,
DSC_G11 DBE1, CBS/tune twin mirroring, DID scaling);
native QNX 0/15 (licensed SDP 6.5 + framework pair +
RHMI/DescFiles/HSFZ/worker mains/history-CBS C ports/
accent file worker/273 build, `qnx-stub` compile
unexercised without qcc); signing ceremony (the maintainer C01 go,
C02 counter allocation A13-A2, C03 seed storage);
tune vendor, AirPlay GPL in/out, extras/launcher, hero,
parked install session, export push, installer-exe
rebuild. Overall 60-70% unchanged.

# Recommended fix order

1. R-M1 CMake mirror of M6 (only Medium; same porter
   trap M6 closed for Make).
2. R-L1 bounded qcc version token (porter + Makefile),
   R-L2 pin-parser rebind forms.
3. R-L3 audit string/trailing-comment stripping + M6
   gate needles; R-I1-I4 polish.
