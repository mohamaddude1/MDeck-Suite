# QA Phase 6 — Framework triple-check record

Scope: `framework/` only. Local files only, nothing installed on the
car, no public push, no author contact. Host/simulated evidence only.

## Counts (personally run)

- Baseline (before any Phase 6 change): **405 tests OK** via both
  `./ci.sh` (exit 0, ~19.4 s) and `python3 -m unittest discover -s
  tests` (405 OK, 18.6 s). Matches the babysit-verified 405.
- Final: **462 tests OK** (+57 new Phase 6 tests) via `./ci.sh`
  (exit 0, 462 tests, ~19.9 s) and independently via
  `unittest discover` (462 OK, ~20.0 s).
- Native parity: **2,839 shared vectors** (2,784 + 55 Phase 6 edge
  vectors), gcc output == clang output == Python canonical, exact.
  Vector-output sha256
  `27d37da36f868d0fd4d0fa0ec3955c010aa421700b8e551f8b79f582438c8f4d`.
  `make test` in a temp copy of `native/`: host-stub build OK,
  nm gate OK, 2,839 vector lines. Toolchain present: gcc 13.3,
  clang; ASan+UBSan edge build ran clean.
- Bundle reproducibility: version 6.0.0 built twice in-process and
  in two subprocesses with different `PYTHONHASHSEED` (1 and 42):
  byte-identical. sha256
  `bff07823210b5f98cf70f0131bea8329062f352c1ff82904ac1ec84c1c300fe5`,
  chain_root
  `80de101a8c9d2c4a13bbef35564c5a205a4f7a130e0b42671c6d200e2df7789d`,
  size 27,187 B. UNSIGNED hash-chain: internal consistency only,
  no authenticity (unchanged, stated in bundle NOTICE).

## Triple-check

1. **Self-check**: every fix has a regression test in
   `tests/test_phase6_*.py` naming the bug; full suite green;
   adversarial sweeps run ad hoc (StrobeGate 200×50 random ops —
   virtual/forbidden outputs never emitted, STOP always hands back
   to zero-held; ClearFlow random ops found the unresolved-rearm
   bug below; demo CLI 13/13 checks, foreign byte-identical).
2. **Cross-build compare**: bundle hashes across processes/hash
   seeds (above); C vs Python over 2,839 vectors under both gcc
   and clang (byte-identical canonical output); installer-core CLI
   publish-local → rollback and release CLI build/verify/corrupt
   exercised end-to-end in temp dirs (corrupt bundle verify exit 1
   with problems list, no traceback).
3. **Independent re-run**: full `unittest discover` and `./ci.sh`
   re-run after all fixes (462 OK both), plus native `make test`
   in a fresh temp copy.

## Bugs found and fixed, by class

### False evidence / safety semantics
- `soak.tcp_scan_soak` never called `connect()`: every exchange
  raised "not connected", 36/36 no-answer in ~0.6 ms, and the soak
  claimed a TCP framing path it never touched. Now connects, uses a
  healthy 36-ECU fixture, asserts the 36-ok pattern. (Also fixed
  the ~80 ms/ECU Nagle+delayed-ACK stall with TCP_NODELAY on both
  HSFZ ends: healthy TCP scan 2,914 ms → ~4.5 ms on loopback.)
- Crafted `Plan(retire=[NBT-AAD as "legacy"])` moved the foreign
  folder into backup on publish/apply, then wrote a journal its
  own validator refused — foreign folder stranded, rollback
  impossible. `_validate_plan` now enforces allocation-exact adds
  and superseded-legacy-only retires before any move.
- ClearFlow: ambiguous clear → failed re-read → new snapshot reset
  the single-send flag and re-armed a second clear to the same
  ECU. Unresolved sends are now tracked per ECU until a successful
  re-read.
- Collector sharing a lease object scanned under another holder's
  lease (idempotent acquire) and released it on exit. Pre-held
  lease on entry is now busy.
- `recover_transaction` with no journal deleted the install lock —
  including a live publish's lock in its lock→journal window. Now
  returns `lock-held-no-journal` and leaves it (manual clear).
- Existing MDeck app folder with wrong/missing connector planned
  as add + not-touch (incoherent; publish refused later). Plan now
  refuses, named. Selection generator was consumed by validation
  then seen empty; sets (nondeterministic order) now refuse.
- Stale reply as the post-0x78 "final" answer was a malformed
  refusal; now dropped and the wait continues (bounded, only after
  an actual pending, preserving the bounded-stale semantics).

### Crashes on adversarial input (all now clean refusals/verdicts)
- Huge-int class: `math.isfinite(10**400)` OverflowError crashed
  voltage/balance/gate/lease/input/scan-timeout guards; float −
  huge-int age subtraction overflowed in voltage/gate/balance/
  clear/strobe; `repr(10**5000)` crashed refusal messages.
- `wait_reply` returning None/str/int/list crashed `scan_one`.
- Accent probation parse: 5,000 leading zeros crashed `int()`;
  Unicode digits parsed in Python but not C (parity divergence) —
  ASCII-only now, matching C.
- Bundle verify: corrupt deflate (`zlib.error`), unsupported/
  encrypted method (`NotImplementedError`/`RuntimeError`) escaped
  as tracebacks. Now problems list.
- Installer-core: `selection=123`, unhashable train, `Path(123)`,
  unknown-step `screen_state` all raised raw TypeError/
  AttributeError out of the structured-result core.
- Registry faulty re-scan with unhashable address; bench
  PASS-SCAN on malformed report; payload_files for foreign
  app-shaped objects; rehearsal tabletop with non-dict evidence;
  float bank/DID in DID-capture parsing; circular capture doc.

### Hang / unbounded allocation
- FIFO manifest blocked inventory forever; FIFO inventory/journal
  likewise. Regular-file + size caps (manifest 1 MiB, inventory/
  staging/journal/capture 16 MiB) everywhere a file is parsed.
- FaultTransport `("raw", 10**9)` zero-fill allocated 1 GB at
  exchange; `("huge-dtc", 10**9)` unbounded reply; SimEcu bad
  fixtures crashed the gateway thread. Scripts validated up front.
- Bundle: per-entry cap but no total/entry-count cap on verify
  (contents dict unbounded); build accepted >64 MiB extra files
  verify would refuse. Caps both sides; case-insensitive name
  collisions (`notice.txt`, `mdeckgauges/…`, `Docs/` vs `docs/`)
  and BOM/whitespace-shebang / junk-prefixed-zip content now
  refused; build output to a directory / through symlinked parent
  refuses structured and leaves no `.tmp`.
- Staging manifest `format: true` verified as format 1; unknown
  manifest/app/entry keys smuggled. Strict shape now. Capture
  sheet unknown keys / `version: true` / duplicate JSON keys /
  NaN constants / >10k records refused. SaveDiag section-size
  generator, fair-queue names/queue, soak/fuzz case counts,
  scan timeout (≤600 s) and max_pending (≤100) capped.
- Snapshot hashing streamed (was whole-file `read_bytes`).

### Lease / concurrency
- `acquire()` claimed a lease whose socket was closed under it
  while another holder could bind. Dead socket now re-acquires.
- Broken/huge clock leaked the bound socket (mutex held,
  `until=None`). Clock validation is float-convertible + bounded,
  socket released on refusal. Heartbeat yield boundaries
  (140 ms minimum, 165 ms retry) and uncontended renewal pinned
  by fake-clock tests; backwards clock never yields to nobody.

### Native C
- NULL guards on balance/voltage/accent/savediag entry points
  (previously assumed non-NULL and crashed).
- Accent serialize `-INT_MIN` signed-overflow UB; `healthy ==
  INT_MAX` increment UB. Fixed (unsigned magnitude, saturate),
  proven under ASan+UBSan with a dedicated edge program.
- +55 parity vectors: gate/balance extremes (1e308, subnormal,
  −0.0, inf/nan), alloc INT_MIN/INT_MAX, out-of-byte reply
  ecu/sid, config debounce INT_MAX, DA D6 boundaries, voltage
  hysteresis edges, savediag LLONG_MAX/inf/nan, accent
  1000-count/unicode-digit/huge-leading-zeros, VIN boundaries.

## UNVERIFIED (unchanged, not claimed)

- On-car anything: no car was connected; all evidence is host/sim.
- QNX payload: no licensed SDP/framework libs here; `make qnx`
  refusal is the correct result, host-stub only.
- DID scalings (4205/4201/586F candidates, DA2E Park encoding,
  DA D6 voltage abort thresholds 12.4/12.7 V placeholders) remain
  UNVERIFIED design values.
- FLM01 channel→lamp map remains unproven; per-channel control
  still refused in code, whole-side only.
- Bundle authenticity: UNSIGNED hash-chain only; a fully
  re-chained extra document verifies (known, documented limit) —
  authenticity needs out-of-band sha256/chain_root comparison.
- Residual races stated in code: cooperative install lock (an
  actor ignoring it can mutate during moves); recover vs a live
  publish in the lock→journal window now refuses to delete the
  lock but cannot distinguish stale from live — manual inspection.
