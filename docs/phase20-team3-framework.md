# MDeck Phase 20 Team 3 — framework/native/signing

2026-12-14, PC only. Canonical unchanged **9.3.17-rc1** slim
(conditional/not clean, default 260–270, 8,913,996 B, 120
entries, sha256
`c5b2379d396fee8300916d3af0a130e4a3fcfafca96212a5a2d3d0ce5f1803bb`)
+ full (personal-only, do not redistribute, 18,689,911 B, 215
entries, sha256
`51050b3099ed6e7da99ac83263758a25886d7285594ccd568b7dfb803ee9225e`),
both **UNSIGNED**, hashes/sizes re-verified this run; candidate
11/11, car-proven **0/11**, MDeck-native QNX **0/15**, overall
60–70% — nothing here raises a tier. Scope honoured:
`framework/signing/`, `framework/native/`, porter/QNX gates
(`framework/release/release_core/porter_readiness.py`,
`framework/mdeck/native_readiness.py` needles,
`framework/QNX-PORT.md`), installable-routes builder/installer
code+tests (`installer.py`, `elf_audit.py`), `docs/signed-updates.md`
+ this doc. **No dist rebuild, no version bump** (coordinator
integration owns both; `build_bundle.VERSION`,
`installer.MIN_BUNDLE_VERSION` and signing
`MIN_SIGNABLE_VERSION` all still 9.3.17-rc1), no exe, README,
CHANGELOG or design change by this team; no push, no car, no
authors, no purchases, no real signing key. NBT-AAD foreign via
NBTApps, detection-only. Hero/PNGWing personal-use/design-only,
out of bundles/export. Inputs: Phase 19 FINAL integration
residuals (`docs/phase19-integration.md`) + Phase 19 Team 3
labelled residual (installer-side counter lock, bundle scope).

Provenance labels, exactly: **upstream** (pinned clone line does
this), **adapted**, **MDeck-added safety** (no upstream basis;
never presented as upstream), **opposite upstream**,
**divergence kept**.

## 1. Installer-side counter claim — Phase 19 residual closed in source

The labelled residual: sign-side `write_counter_state` got
validation/cap/lock in Phase 19; the installer-side write
(embedded in both bundles) had none. Probed before fixing, the
installer library path could brick anti-downgrade memory exactly
as the signer once could: bad/uppercase/int `signing_key_id`,
string/bool/float/negative/over-bound `release_counter`, empty
bundle, and a 20,000-char bundle label (20,141 B state) all
wrote a state `read_counter_state` then refused; a 15-key
long-label state plus one claim wrote 17,311 B, over the
16,384-byte read cap; missing keys crashed `KeyError`, a
non-dict `sig_info` crashed `AttributeError`; concurrent claims
for different keys could lose each other's entries
(read-check-replace, no lock). Read-side parity gaps: installer
accepted `format: true`/`1.0` (signer refused), and both readers
accepted an int `signing_key_id` (`str(1234567890123456)`
matched the hex shape) whose entry could never match a real
string key id in `check_counter_policy`.

Fixes (**MDeck-added safety**, mirror of the Phase 19 sign-side
shape; envelope/counter-state format and bounds unchanged,
counter 0..999999999, C02 allocation still the maintainer's decision):

- `installer._validate_counter_claim` before any disk touch
  (including parent-dir creation): `sig_info` dict, `signed`
  exactly `True` for a claim (unsigned/missing = no-claim
  `False`, truthy non-bool refuses), key id 16 lowercase hex,
  counter int non-bool in bounds, bundle non-empty ≤256 chars.
- `installer._CounterStateLock`: same `<state>.lock` file and
  `O_CREAT|O_EXCL|O_NOFOLLOW` semantics as the signer, held
  across read-check-replace, so installer/installer and
  installer/signer claims on one state file serialise and lose
  no per-key entry. Pre-existing lock refuses and is never
  silently broken; release unlinks only the inode created.
  Equal/lower counter still returns `False` (reinstall allowed;
  downgrade refusal stays `check_counter_policy`'s call).
- Serialised state capped at `MAX_COUNTER_STATE_BYTES` before
  replace; refusing rather than writing an unreadable state.
- `check_counter_policy` refuses a pre-existing claim lock for
  a signed claim, so dry-run preflight predicts the
  install-time claim refusal exactly.
- Type-strict reads both sides: installer `format` must be
  `type is int` (bool/float refuse, signer parity);
  `_valid_counter_entry` requires a string key id in
  `installer.py` and `signing/mdeck_sign.py`.
- Cross-parity test-pinned: signer claims counter 5, installer
  advances the same file/key to 6, both readers agree, signer
  then refuses reuse of 6; one shared lock file blocks both.

**Bundle-affecting**: `installer.py` bytes changed, so the
canonical 9.3.17-rc1 bundles now embed a stale installer.
Coordinator integration must rebuild + bump (never reuse
9.3.17-rc1) and repin ceremony/installer hashes and counts.
Until then the shipped bundles carry the pre-Phase-20 claim
behaviour; counter memory remains opt-in and journal checksum
remains integrity, not authentication.

## 2. Porter evidence — case-evasion closed, Go token bounded

`validate_evidence` forbidden-source wording was case-sensitive:
"Downloaded copy from the maintainer's HU", "SHARED/Public/Forum copy…",
"Bundled/DOWNLOADED …/pic/libgcc.a" and "absent; Bundled copy"
all validated OK. The three forbidden-word searches
(`pair_source`, `pic_libgcc`, `libscreen`) now match
case-insensitively (**MDeck-added safety**; the
never/not-bundled exemption was already case-insensitive and
stays allowed, test-pinned). Host-probe Go check was
`go1\.27\.3\b`, so `go1.27.3.1` read as go1.27.3; now a bounded
token like the qcc 4.4.2 rule (Phase 16 R-L1 shape).
Evidence remains attestation, not proof; no SDP/pair/libgcc
exists here and `--host` still reports NOT READY (below).

## 3. nm gates — weak-undefined symbols now refuse

All three post-link gates (Makefile `nm-gate`, Makefile
`qnx-stub`, CMake `cmake/nm_gate.cmake`) matched only
`[space]U[space]` undefined lines. A weak-undefined reference
(nm type `w`) to `mdeck_missing`/`__aeabi_idiv` compiled,
exported sole `pluginAppInfo`, and **passed** `make nm-gate`
(probed). Patterns are now `[Uw]` in all four Makefile sites
and both CMake sites (**MDeck-added safety**, stricter than
OwlDrive `tools/build.sh:91`, which prints the aeabi count
only; PIC libgcc basis remains OwlDrive-only
`tools/build.sh:32-33,85`). `native_readiness` aeabi needle
now pins the `[Uw][[:space:]]+__aeabi_` shape; gate counts
unchanged (Makefile **28** / CMake **23**). Clean stub still
passes; weak probe refuses both Makefile and CMake gates.
Stub success with real qcc/pair remains unexercised; native
stays 0/15.

## 4. ELF audit — bounds, duplicate sections, loader cross-check

Builder-side `elf_audit.parse_elf` (installable-routes scope):
a mutated `sh_link` (999) on `.dynamic`/`.dynsym`/
`.gnu.version_r` escaped `audit_entries` as `IndexError`
instead of a problem line, and the audit trusted section
headers alone — a crafted ELF whose sections lie about the
loader view (PT_DYNAMIC elsewhere, DT_SYMTAB/DT_STRTAB pointing
at other bytes) would pass. Also DT_RPATH/DT_RUNPATH were
last-wins, so an empty RPATH after a real RUNPATH reported
`rpath=""` and passed (probed by rewriting two inert dynamic
entries). Fixes (**MDeck-added safety**; shipped payload
unchanged):

- Every offset/size/link index bounds-checked; section/program
  header tables, non-NOBITS section extents, truncated
  `.dynamic`/`.dynsym`/`.gnu.version*` entries, unterminated
  or out-of-table strings all raise `ValueError` only, which
  `audit_entries` already turns into a problem line.
- Duplicate audited section names (`.dynamic`, `.dynsym`,
  `.dynstr`, `.gnu.version`, `.gnu.version_r`, `.shstrtab`)
  refuse instead of last-wins.
- Loader cross-check: exactly one PT_DYNAMIC at the `.dynamic`
  offset/size; DT_SYMTAB/DT_STRTAB virtual addresses map via
  PT_LOAD to the `.dynsym`/`.dynstr` offsets; DT_STRSZ exact,
  DT_SYMENT 16 if present; `.dynamic`/`.dynsym` string tables
  must agree; conflicting DT_SONAME/DT tag duplicates refuse.
- DT_RPATH and DT_RUNPATH both reported (joined); neither can
  hide the other. `audit_entries` also checks ELF type
  (`.so` = ET_DYN, worker/fsrender = ET_EXEC).
- All shipped ELFs still audit clean: slim 31 ELF entries,
  full 55, `audit_entries` problems `[]` for both canonical
  bundles' entry sets (read-only; dist untouched).

## Tests (exact, this run)

- New `framework/installable-routes/test_phase20_framework.py`:
  **15/15 OK** (invalid claims before disk ×16 shapes, no
  parent-dir creation, unsigned no-claim, bounds/equal/lower/
  advance/other-key, existing-state unchanged, stale lock +
  dry-run prediction, concurrent claims lose no key,
  serialised-cap refusal, type-strict reads; ELF shipped-clean
  31, bad-link problem-not-exception ×3, PT_DYNAMIC/DT_SYMTAB
  mismatch, duplicate section, RUNPATH-hiding, wrong ELF type).
- New `framework/signing/test_phase20_signing.py`: **3/3 OK**
  (int key_id refuses both readers, signer→installer claim
  parity, shared lock blocks both). Throwaway seed only.
- New `framework/tests/test_phase20_team3.py`: **6/6 OK**
  (capitalised forbidden source ×9, never-bundled exemption,
  Go bounded token, weak-undefined refuses make+CMake gates,
  clean stub passes, needle shape + counts 28/23).
- Signing suite: **56/56 OK** (53 + 3 new). Ceremony dry-run
  D01–D13 pass against the 9.3.17 pins, UNSIGNED.
- Porter suite: **10/10 OK** (count unchanged). Porter
  `--host`: NOT READY rc 2 correct here (5 items;
  sdp-qcc/framework-pair/pic-libgcc/go not ready, Pillow ready).
- Bundle/installer suite: **258 ran, 240 pass, 17 failures,
  1 error** (243 canonical + 15 new). Exactly accounted:
  16 failures are the single expected stale-embed line
  `bundled installer.py != current installer.py (stale bundle)`
  (verify-clean assertions; coordinator rebuild/bump closes
  them — not fixed here per scope); 1 failure was this team's
  concurrent-claim test spin-retry exhausting under suite load,
  since fixed to deadline+sleep pacing and re-run **5/5 OK**
  standalone; 1 error is exe scope changing under the run
  (`MDeck-Installer-9.3.15-rc1.exe` replaced by a 9.3.17 exe
  by that scope mid-run; untouched here).
- Full `framework/ci.sh`: **1052 tests, exit 0, CI OK** at run
  time (1030 canonical + 6 this team + 16 parallel-team tests
  already in tree; coordinator recounts). Invariants OK
  (writeops-19.0.1-rc1-273-absent-50).
- Native: `make test` vectors logic **2,843** + workers
  **1,417** lines at run time (workers +6 vs canonical 1,411
  from parallel logic work), `test-asan` OK, `nm-gate` OK on
  `out-host/libMDeckCodes.so`.

## Files changed

- `framework/installable-routes/installer.py` (Phase 20 header
  note, claim validation, claim lock, serialised cap,
  type-strict format/key-id reads, dry-run lock prediction).
- `framework/installable-routes/elf_audit.py` (bounds/duplicate/
  loader cross-checks, RPATH+RUNPATH, ELF-type check).
- `framework/signing/mdeck_sign.py` (string key-id read;
  header residual note updated to Phase 20 source closure).
- `framework/release/release_core/porter_readiness.py`
  (case-insensitive forbidden wording, Go bounded token).
- `framework/native/Makefile` (`[Uw]` nm patterns ×4 + comment),
  `framework/native/cmake/nm_gate.cmake` (`[Uw]` ×2 + comment),
  `framework/mdeck/native_readiness.py` (aeabi needle shape).
- `framework/QNX-PORT.md` §11, `docs/signed-updates.md`
  Phase 20 note.
- Tests: `test_phase20_framework.py`,
  `test_phase20_signing.py`, `test_phase20_team3.py` (all new).
- This doc. No dist/version/exe/README/CHANGELOG/design change.

## Remaining gated / coordinator handoff

- **Coordinator integration**: rebuild slim+full, bump version
  (never reuse 9.3.17-rc1), repin ceremony/installer
  size/hash/count pins and newer-bundle tests, re-run bundle
  suite to close the 16 stale-embed verify failures, recount
  ci/bundle/signing totals with parallel teams merged.
- README surfaces still stale on Phase 19/20 counter-claim,
  weak-nm and porter wording (`framework/signing/README.md`,
  `framework/native/README.md`, framework README) — out of
  this team's scope, integration should refresh.
- Signing C01 go / C02 counter allocation / C03 seed storage
  (the maintainer); counter memory opt-in until a key exists.
- Native QNX 0/15 (licensed SDP 6.5 + real pair + PIC libgcc
  on a porter host + RHMI C++ plugin/SDK/DescFiles + worker
  mains + HSFZ/lease + parked proof; stub success with real
  qcc/pair unexercised); slim conditional floor; parked
  install session; tune vendor; AirPlay GPL; extras/launcher;
  hero likeness; export push. Car-proven 0/11.
