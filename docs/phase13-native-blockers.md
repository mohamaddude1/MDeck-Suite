# MDeck Suite Phase 13 — native readiness: blocked items update

> **Phase 14 addendum (2026-12-14):** canonical bundles are
> now 9.3.10-rc1; no blocker changed status (native 0/15,
> SDP UNVERIFIED). Porter evidence is now machine-checkable
> (`framework/release/release_core/porter_readiness.py`).
> Record: `docs/phase14-team3-framework.md`.

2026-12-14, PC only. Research update from the pinned clones in
`repos/` only (CalgonDD v1.8.9 line `e1c34a20`, iDriveDeck
`9c947a55`, OwlDrive v2.34 `13c2ecd0`): no web, no author
contact, no purchases, nothing on a car. Canonical bundles
remain **9.3.9-rc1 slim (conditional 260-270) + full
(personal-only)**, UNSIGNED; candidate **11/11**, car-proven
**0/11**, MDeck-native QNX **0/15**, overall **60-70%
unchanged**. NBT-AAD foreign/detection-only throughout;
full write capability stands, nothing here makes anything
read-only. Prior records: `framework/QNX-PORT.md`,
`docs/qnx-host-options.md`, `docs/phase12-team1-improvement.md`.

Every load-bearing upstream claim below is machine-checked:
`native_readiness.verify_sdp_evidence()` (15/15 SDP citations)
plus the new `verify_blocker_evidence()` (22/22 blocker
citations, `framework/mdeck/native_readiness.py` §2b). A clone
update that removes a needle fails
`framework/tests/test_phase13_flm01_native.py` loudly instead
of leaving a stale claim. Costs no clone states stay
**UNVERIFIED**; no dollar figure is invented.

## Mechanical state on this box (unchanged split)

`audit_native()`: **4 pass / 0 gap / 5 blocked**.

- Pass: workers header 58/58 declared functions defined and
  harness-exercised, **1,261 vectors (971 unique)**, 57 kinds;
  logic 24/25 exercised + 1 classified edge-only
  (`mdeck_voltage_config_default`), **2,839 vectors (2,663
  unique)**; Makefile QNX flag/refusal/nm gates 15/15.
- Blocked: no `qcc` (licensed SDP 6.5 absent — the correct
  refusal state), no porter framework pair
  (`framework/native/frameworks/` absent by design, never
  bundled), no Go, no real RHMI C++ plugin (0 `.cpp` in
  `native/src/`, only `plugin_stub.c`), no parked-car proof.
- Payload gap matrix unchanged: 16 gaps = 1 closed-by-config
  (exact-36 asked set), 4 bounded-in-payload, 1 label-only,
  6 SDP-only, 3 car-capture, 1 the maintainer-decision.

## Blocked items (16, by class)

`BLOCKED_ITEMS` in code; classes: sdp 1, framework-pair 3,
toolchain 2, build-work 5, car-capture 3, moe-decision 2.
Nothing on this list is host-fixable effort on this box.

| # | item | class | unblocks when |
|---|---|---|---|
| 1 | Licensed QNX SDP 6.5, `qcc` 4.4.2 `gcc_ntoarmv7le` (+`_gpp`) | sdp | the maintainer decision + QNX licensing answer (routes A/B below); cost UNVERIFIED |
| 2 | HU framework pair `libAppFramework.A.so` + `libCoreFramework.A.so` (link input, never bundled/redistributed) | framework-pair | Porter copy from the maintainer's HU, parked/read-only, hash = pinned W20204I pair |
| 3 | Runtime sonames `libm.so.2`/`libsocket.so.3`/`libstdc++.so.6` + PIC `libgcc.a` | framework-pair | Porter-supplied from authorized unit / SDP |
| 4 | `libscreen.so.1` (only if full-screen renderer built) | framework-pair | HU-dump link input; car provides runtime copy |
| 5 | Go 1.27.3 desktop-installer toolchain | toolchain | Installed on build PC (absent here; both upstreams pin 1.27.3) |
| 6 | Python + Pillow RHMI resource generation | toolchain | Porter host setup; image bytes can differ by host |
| 7 | RHMI C++ plugin + DescFiles (real, not stub) | build-work | SDP + pair + DescFile schema from upstream XML |
| 8 | HSFZ transport + diagnostic-lease client + worker mains | build-work | SDP build of missing pieces — not compile-only |
| 9 | Witness acquisition (DA2E Park + engine state) | car-capture | Parked capture; decode fails closed uncalibrated |
| 10 | History/CBS sequence C ports + accent file worker | build-work | SDP build; host logic is the contract |
| 11 | MStrobe gates compiled in (`MSTROBE_GATES=1`) + FLM01 routine in payload | build-work | SDP rebuild; shipped gates OFF (below) |
| 12 | Twin-DME bank-balance + 36-registry presentation in payload | build-work | Native Codes/gauges; asked set already closed by config |
| 13 | 273 Updates verify-only Ed25519 + signing ceremony | moe-decision | the maintainer's ceremony (Phase 13 dry-run ready, `docs/phase13-signing-ceremony.md`) + SDP build |
| 14 | HealthOwlFS load on W20204I (early beta) | car-capture | Staged 264-alone first-open, parked |
| 15 | Gateway reachability / foreign inventory / touch / DID captures | car-capture | the maintainer-approved parked session, PASS-SCAN first |
| 16 | Tune vendor / AirPlay GPL in-out / extras / hero | moe-decision | the maintainer decisions; AirPlay GPL separate/personal-only |

## Evidence update (triple-check, Phase 13)

### All three upstreams still agree on the toolchain wall

Licensed SDP 6.5 + ARM GCC 4.4.2, private framework pair from
a head unit, no free/legit shortcut documented anywhere:
CalgonDD `source/docs/BUILD.md:3` (licensed SDP 6.5) and
`:83` (pair: do not redistribute); iDriveDeck
`source/docs/BUILD.md:17-36` (obtain through QNX/authorized
source, myQNX entitlement check, legacy availability must be
confirmed, SDP 8.0 evaluation does not establish SDP 6.5
entitlement/compatibility, keep SDK/BMW inputs out of public
commits) and `AgentReadMe.md:24` (legitimately licensed);
OwlDrive `tools/build.sh:2-6` (real SDP 6.5 qcc, not a clang
approximation, no header shim/soname stubs/soft-FP, drvfs
EOVERFLOW trap), `:132` (licence check exits), `:32` (PIC
libgcc), `:113` (libscreen from HU dump, link input only).
SDP routes A-F and their verdicts are unchanged from
`docs/qnx-host-options.md`: A licensed via QNX (documented,
unconfirmed for the maintainer, cost UNVERIFIED), B existing entitlement
(free check first), C host-only holding state ($0, current),
D prebuilt upstream as-is (not an MDeck route), E shim
approximation (closed, upstream-discouraged), F someone else
builds (not pursued, no author contact without the maintainer's go).

### W20204I framework evidence is stronger than "unknown" — and still not MDeck proof

iDriveDeck `source/docs/COMPATIBILITY.md:139`: W20204I both
frameworks match V20153I (exact-hash alias), installer profile
submitted, BoostDeck/ShiftDeck/Engine Fault Codes reported
working on an F90. `:41` changelog: installer qualifies
firmware by two matching framework hashes. But `:101`: pairs
other than the reference are offered as **early beta**, and
`source/docs/BUILD.md:67`: static ABI similarity alone does
not establish runtime compatibility — a parked load/lifecycle
test is still required. So: the framework pair the maintainer's car
carries is a known exact-hash pair (good for the porter hash
check, item 2), while MDeck's renumbered set and HealthOwlFS
on W20204I remain unproven until the staged parked restart.
Car-proven stays 0/11; upstream F90 reports do not transfer.

OwlDrive says the same from its side: installer
`car_install.py:237` — other known framework versions are
"expected to load, but that is unproven", early beta only with
explicit allowance. And the pinned OwlDrive itself is
`CHANGELOG.md:9` v2.34 (2026-12-13) **not yet tested on the
car**, where `:7` defines that as host tests / HMI emulator
only. The shipped HealthOwlFS bytes therefore carry two
unproven layers (upstream version + W20204I framework), which
is exactly why the staged 264-alone proof (item 14) gates it.

### MStrobe gates and FLM pacing, upstream-confirmed

CalgonDD ships gates OFF by owner choice:
`source/docs/MSTROBE_PATTERNS.md:16` (no Park/speed check
since 2026-11-18, `MSTROBE_GATES=0`) and
`source/native/src/mstrobe_worker.c:84` (`#define
MSTROBE_GATES 0`). MDeck's compiled-in gate (item 11) is
therefore a rebuild, not a config flip, in the shipped
payload. Same doc `:88`: steps much shorter than about
**250 ms are untested** because each lamp is a separate
request — independent upstream support for the host
250 ms/side FLM pacing bound (a host bound, not a car fact;
the maintainer saw occasional FLM timeouts toggling fast). The FLM01
channel map itself is no longer a car-capture unknown: it is
car-proven 2026-12-14 symmetric 0x43/0x44 (DRL CH1+10, low
CH2+3+9, high CH5+7, cornering CH6, side CH4, none
CH8/11/12, no front-indicator channel) and Phase 13 verifies
it mechanically across workers/native-C/f90logic
(`framework/mdeck/flm01_verify.py`, F01-F07). What remains
blocked is putting that routine + gates into a native payload
(item 11), not knowing the map.

### Host proof limits, stated by upstream themselves

CalgonDD `source/docs/BUILD.md:11`: host wall-clock results do
not establish QNX head-unit timing; `:22`: host worker tests
do not exercise BMW PluginApp, MOST/RHMI rendering, real ECU
timing or physical actuators. That is the honest ceiling of
MDeck's 1,261 + 2,839 parity vectors too: byte/logic parity is
measured, HU load/timing/actuation is not. iDriveDeck
`source/docs/PORTING.md:13` split-node (`hu-jacinto` vs
`hu-omap`, Qnet paths) remains a parked-session fact to
establish on the maintainer's car before any staging path is trusted
(item 15).

### Signed updates: upstream future, MDeck host-ready

iDriveDeck `CHANGELOG.md:34` adds ID6 App Updates "for future
signed USB updates" — upstream signing is also not a shipped
proof to copy. MDeck's host side is further along (Ed25519
keygen/sign/verify + installer pin/counter semantics +
Phase 13 ceremony dry-run), but 273 itself is still absent
0/1 and bundles UNSIGNED until the maintainer's ceremony + SDP build
(item 13). OwlDrive `tools/build.sh:96` diagbridge (standalone
QNX executable beside every plugin) stays excluded: MDeck is
HSFZ-only with NBT-AAD present, detection-only, and no second
diagnostic bridge is ported. AirPlay receiver remains a
separate GPL-3 program (CalgonDD BUILD.md:103),
personal-only/separate-or-not-at-all (item 16). Go 1.27.3 is
pinned by both desktop installers (`go.mod:3` in each clone);
RHMI resources need Python+Pillow and host fonts
(iDriveDeck BUILD.md:50), so resource bytes are a porter-host
variable, not a canonical constant (items 5-6).

## Build order once SDP + pair legitimately exist (unchanged)

Per `docs/qnx-host-options.md` Phase 10 order, each step
host-tests -> nm gate -> elf audit -> staged `--only` install
-> parked restart proof: (1) `qcc -V` + framework-pair hash
check; (2) MStrobe rebuild `MSTROBE_GATES=1` with the
car-proven FLM01 map; (3) native Codes 264 (exact-36, removes
HealthOwlFS early-beta dependency); (4) twin-DME gauges 260;
(5) 273 Updates + signing; (6) UI/launcher 274. Until then the
slim bundle + staged rollout is the installable route and
needs no SDP. No route changed status in Phase 13; what
changed is that the blocker claims are now citation-checked
(22/22 + 15/15) and the FLM01 map left the unknown list.
