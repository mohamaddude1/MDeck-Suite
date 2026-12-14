# MDeck Phase 17 Team 1 — framework/installer

2026-12-14, PC only. Canonical stays **9.3.13-rc1**
(1074 tests at Phase 16 integration: ci 878 + bundle 196);
car-proven **0/11**, MDeck-native QNX **0/15**, overall
**60–70%**, connector 273 absent — all unchanged. No
bundle rebuilt, no version bump (coordinator integration
does both), `framework/installer-exe/` untouched (not
read/listed/copied), `design/` and native UI/logic
untouched, README/CHANGELOG untouched. Scope: the
host-fixable residuals from
`docs/phase16-reaudit-A-installer.md` (RA16A-01/02/03).
NBT-AAD remains foreign via NBTApps, detection-only;
SSH-already-unlocked precondition unchanged, no Enavevo;
licences/notices preserved (no bundle content touched).
Bundles remain UNSIGNED; authenticity is the out-of-band
sha256 only.

## RA16A-03 (Low) — bundle-suite fixture/count — ALREADY FIXED, re-verified

The Phase 16 integration fix2 had already landed before
this team started: `test_phase11_fix1._named_bundle` sets
`manifest["provenance"] =
installer.expected_provenance(variant)` (comment marked
RA16A-03), and the integration doc corrected the count to
196/196 = 1074 exact. This team re-verified the fixture
is present and the test passes in the bundle-suite run
below. No Team 1 change needed; no bundle bytes involved.

## RA16A-01 (Info) — pin-slot called-body/dynamic/mutable forms — FIXED, not bundle-affecting

`framework/signing/mdeck_sign.py` `_installer_pin_slots`.
The Phase 16 parser refused rebind forms in
module-executed scope but trusted that function/lambda
bodies do not execute at import. A crafted installer
could call a body at import (direct call, applied
decorator, descriptor `__set_name__`, metaclass
`__init__`, immediately-invoked lambda) and rebind a slot
via `setattr(sys.modules[__name__], …)` or
`exec(…, globals())`, reach exec via
`__import__('builtins').exec` /
`getattr(__import__('builtins'), 'exec')` /
`importlib.import_module('builtins').exec`, or mutate a
list/set slot literal via `.append`/`.add`/alias — all
parsing as `((), frozenset())` while the runtime pinned
a key. Narrowing, all fail-closed:

- **Dynamic-rebind primitives refused in every scope**
  (any body may be called at import; a static call graph
  cannot prove otherwise): `exec`/`eval`/`globals`/
  `locals`/`vars`/`compile`/`__builtins__`/`__import__`/
  `setattr`/`delattr` names; `builtins`/`importlib`/
  `ctypes`/`gc` imports (plain or from-import, incl.
  importing a banned name); `exec`/`eval`/`__dict__`/
  `__globals__`/`__setattr__`/`__delattr__`/
  `__subclasses__`/`__code__`/`__closure__`/`__loader__`/
  `__spec__`/`__base__`/`__bases__`/`__mro__`/
  `import_module`/`__builtins__`/`__import__`/
  `f_globals`/`f_locals` attributes; `getattr` with a
  constant dangerous/slot attribute name; and
  attribute/subscript stores naming a slot anywhere
  (previously module-executed scope only).
- **Module-executed scope** additionally refuses any
  `getattr`/`importlib`/`builtins` name (the dynamic-
  import spellings above) and any attribute/subscript
  access on a slot itself (`PINNED_PUBKEYS_HEX.append`,
  `REVOKED_KEY_IDS.add`, `PINNED_PUBKEYS_HEX[0] = …`).
- **Exact immutable slot literals**: `PINNED_PUBKEYS_HEX`
  must be a tuple literal; `REVOKED_KEY_IDS` must be
  `frozenset(...)` of a tuple/set literal (or empty).
  List/set/bare-tuple/frozenset-for-pinned literals
  refuse, so no alias can mutate a slot after assignment.
- Real installer still parses `((), frozenset())`: it
  uses `getattr` only inside function bodies (os-flag
  lookup, variable name) and none of the refused
  primitives anywhere (measured: zero occurrences).
  Class-body/comprehension/function locals named like a
  slot still allow. One Phase 16 allow-form changed:
  `exec` inside a never-called body now refuses
  (`test_phase16_signing.py` updated, comment marked
  RA16A-01) — the installer has no legitimate need for
  dynamic-rebind primitives in any scope, and the
  ceremony pin fill only changes the literal.

Residual, stated in the docstring: a static parser still
cannot cover all of Python — dynamic `getattr` aliasing
with a **computed** attribute name inside a called body
(e.g. `getattr(m, 'set' + 'attr')(…)`) still parses as
empty slots (probed, confirmed). Full closure needs
reading slots by importing the installer in an isolated
subprocess, or hash-comparing the beside-tool installer
against the bundle-embedded one; that is a signing-tool
design change for the coordinator/the maintainer, not done here.
Defence-in-depth only: install still fails closed, the
shipped installer is hash-pinned inside both bundles,
and `validate_real_bundle` executes that same file.

**Bundle-affecting: NO** (signing tool only, no bundle
bytes; `installer.py` untouched by this team).

## RA16A-02 (Info) — nested-zip local-header fields + version crash — FIXED, not bundle-affecting

`framework/installable-routes/build_bundle.py`:
`_nested_zip_problems` audited central-directory + EOCD
fields only and never read entry data or local headers;
central `version_needed` 99 raised `NotImplementedError`
uncaught, so builder `verify()` would traceback instead
of reporting. Now:

- Unreadable archives report `nested zip unreadable`
  and never raise: `BadZipFile`, `LargeZipFile`,
  `NotImplementedError` (version 99), `EOFError`,
  `struct.error`, `RuntimeError`, `ValueError`, `OSError`.
- Central census gates (shipped census measured on
  canonical slim 18 packs/1,100 entries + full 33/1,329):
  compression method stored/deflate only (shipped: all
  deflate; method 99 refuses); extract/create version
  ≤ 20 (shipped: 20 everywhere; local-only 99 and
  central create 99 refuse); file type regular or
  type-0 under either create_system (shipped cross-tab:
  slim 3/regular 1004 + 0/type-0 96; full 3/regular
  1037 + 3/type-0 22 + 0/type-0 240 + 0/regular 30
  AirPlay 0666) — symlink `0120644`, FIFO `010644`,
  directory/device entries refuse (the old perm mask
  let them through); case-variant duplicates
  (`A.txt`/`a.txt`) refuse alongside exact duplicates.
- **Local-header tiling** (`_nested_local_problems`):
  local records in `header_offset` order must exactly
  tile `[0, cd_offset)` — a hidden local entry spliced
  before the central directory, an 8-byte junk gap, and
  a `header_offset` repointed at the second local header
  all refuse. Each local name (cp437/UTF-8 per flag),
  extra field (must be empty; local-only zip64 extra
  refuses), flags (local-only encrypted bit refuses),
  method, version, DOS time/date (shipped: local equals
  central for all 2,429 nested entries), CRC and sizes
  must match its central entry — a local filename
  `../../x/` under a clean central name refuses.
- **Entry data verified**: stored bytes or raw-deflate
  decompression (capped at central size + 1; central
  size > 16 MiB refuses, shipped max 483,271 B) must
  match central size and CRC, independent of zipfile's
  central-driven reader — corrupted data and a central
  uncompressed-size lie refuse.
- Canonical packs audit clean: builder `verify()` on
  both canonical bundles reported `[]` at Team 1 start
  (before a concurrent team's bundle-affecting installer
  edit; see concurrency note).

**Bundle-affecting: NO** (builder `verify()` only;
output bytes unchanged, no dist rebuild).

## Tests

New regression tests (11):

- `framework/signing/test_phase17_signing.py` — **4
  tests**: RA16A-01 called-body forms (called def +
  setattr, decorator, `__set_name__`, metaclass
  `__init__`, exec-in-called-def, IIFE lambda, plus
  never-called-body primitives, `__dict__` store,
  slot attribute/subscript stores in bodies, body
  importlib/builtins imports, constant-name getattr);
  dynamic-import spellings (`__import__`, getattr-of-
  `__import__`, `importlib.import_module`, ctypes/gc,
  `f_globals`, `object.__setattr__`); mutable slot
  literals (list/set/bare-tuple/frozenset-for-pinned,
  append/add/alias/subscript-store/del on slots); exact
  tuple/frozenset literals + body-getattr shape + real
  installer still parse. Refuse/allow forms are subTests.
- `framework/installable-routes/test_phase17_framework.py`
  — **7 tests**: clean deflated/stored × create_system
  0/3; canonical bundles verify (see concurrency note);
  version-99 crash reports not raises (central/local/
  create, truncated/random); local name/extra/flag/
  timestamp/method differentials; hidden entry/junk
  gap/repointed `header_offset`; corrupted data +
  central size lie (deflated and stored); file types
  (symlink/FIFO/directory/char/block, directory name,
  shipped type-0 clean) + case-variant duplicate.
- `framework/signing/test_phase16_signing.py` — 1
  allow-form updated (exec-in-body now refuses, above);
  test count unchanged.

Suites run (exact counts, this tree):

- Signing (`framework/signing/`, discover): **44 ran,
  OK** (40 prior + 4 new).
- Bundle/installer (`framework/installable-routes/`,
  discover): **212 ran, OK** on the settled tree (196
  Phase 16 + 7 Team 1 framework + 9 concurrent Team 2
  licence). An earlier mid-edit run (203 ran, 14 failed)
  is fully classified: 11 stale-verify `[]` assertions
  loaded before Team 2's installer edit landed, 2
  input-pin counts (177 != 174, Team 2 pins), and 1
  Team 1 timestamp mutation that was a no-op (base local
  time 00:00:00; fixed to 00:00:02 and re-proven). No
  failure was a logic failure in RA16A-01/02.
- `framework/ci.sh` is outside Team 1's changed paths
  (signing/builder-verify only); not re-run by Team 1,
  coordinator integration owns the combined count.
- `py_compile` clean on all touched/new Python files.
- Adversarial probes beyond the tests: fullwidth-
  identifier walrus refuses (NFKC normalisation),
  starred/multiplied tuple slot refuses, `frozenset`
  string-arg refuses, `sys.modules[__name__].PINNED…`
  store in a body refuses, `object.__setattr__` refuses;
  computed-name `getattr` aliasing in a called body is
  the one confirmed residual (disclosed above).

## Concurrency note

Other Phase 17 teams were editing the same tree during
this work. Team 2's prepared licence work changed
`installer.py` (phase17 marker/pins, `PHASE17_DEFAULT =
False` in `build_bundle.py`) after Team 1's canonical
`verify() == []` measurement, so canonical dist verify
now reports exactly `['bundled installer.py != current
installer.py (stale bundle)']` — expected until the
coordinator bumps + rebuilds, and Team 2 adapted
`test_phase17_framework.py`'s canonical test to assert
exactly that stale list (coordinator reverts it to `[]`
at integration). Team 1 markers (RA16A-01/02) were
re-verified present and functional after those edits.
Canonical dist bundles themselves are untouched by
Team 1 (slim `5e355786…a48`, full `2fd7935d…df8`,
re-measured); `installer.py` at Team 1 start was the
canonical embedded `21d2ae18…61a`.

## For coordinator integration

1. RA16A-01/02/03 need no bundle action from Team 1
   (signing tool + builder verify + already-landed
   fixture). Any version bump/rebuild is for the other
   teams' bundle-affecting work; never reuse 9.3.13-rc1
   if `installer.py` bytes ship changed.
2. Revert `test_phase17_framework.py` canonical verify
   assertion from the stale list to `[]` after rebuild.
3. Update README/CHANGELOG test counts (signing 44,
   bundle 212 at Team 1 doc time incl. Team 2's 9;
   ci 878 unchanged by Team 1) — left untouched here.
4. Optional signing-tool design change if the maintainer wants
   RA16A-01 fully closed: subprocess-import slot read
   or beside-tool vs bundle-embedded hash comparison
   (computed-name getattr residual).
5. Gated residuals unchanged: A13-A2 signing counter
   allocation/ceremony/seed storage (the maintainer decision),
   parked install session, hero likeness/inclusion,
   tune vendor, AirPlay GPL in/out, extras/launcher,
   RoadJet name, public export push, installer-exe
   rebuild. Car-proven 0/11, native 0/15, overall
   60–70% — not raised.
