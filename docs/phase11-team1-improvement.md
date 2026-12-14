# MDeck Suite Phase 11 — Team 1 improvement / F90 logic

2026-12-14, PC only. Nothing on the car, nothing pushed, no authors
contacted, NBT-AAD untouched, licences preserved. Installer/bundle
builder, design PNGs and licence files untouched (other teams).
Canonical bundles remain **9.3.1-rc1 slim (conditional) + full
(personal-only)**; this team's changes do not alter bundle bytes
(see §7). Car: 2019 F90 pre-LCI, NBTevo_W20204I, 1440x540 touch,
twin DME 0x12/0x13, KAFAS 0x5D.

Triple-check basis: changelogs/code first — CalgonDD v1.8.9
(`e1c34a20`), iDriveDeck (`9c947a55`), OwlDrive v2.34 (`13c2ecd0`)
read as text; reuse working fittings, new code only for F90 gaps.

## 1. Fixed: CBS refusal-reason routing was wrong (writeops parity)

Phase 10 D-M3b added `cbs_refusal_plan` reading `22 10 02` at the
**item owner**. Upstream does not do that: CalgonDD `cbs.h` says
"22 10 02 (CBS 6 clusters)" and `mservice_worker.c` `do_cbs_reset`
reads it at the **cluster 0x60, only when the cluster is CBS 6**.
On the maintainer's car an oil-item refusal read would have gone to 0x12 and
learned nothing (or an NRC misread as "no reason").

Fix, canonical in all three layers:
- `workers.cbs_refusal_plan(item, cluster_version=None)`: routes to
  0x60; unknown/5/non-int cluster version returns `(GATE, [])` —
  no read offered, matching upstream's version check.
- Native `mw_cbs_refusal_plan(item, cluster_version, plan)` same.
- `writeops.ServiceReset.request(..., cluster_version=None)` stores
  it; `refusal_read_action()` emits nothing until a CBS-6 cluster
  version has been captured. Full write capability unchanged; the
  read is simply not offered on unproven evidence.
- Parity hole closed: `cbs_refusal`/`cbs_before` had **no shared
  vectors**. Added 11 vectors (946 total, was 935) + harness kinds
  in `native/tests/test_workers.c` and the Python canonical mirror.
- One Phase 10 test pinned the wrong routing; corrected to pass
  `cluster_version=6` and assert ecu 0x60 (not weakened — stricter).

## 2. DA2E capture readiness (`framework/mdeck/capture.py`, new)

Was: `da2e_calibration` + witness plan existed, but the capture
sheet (`rehearsal.validate_capture`) had no engine-state dimension,
no 5542/speed witness cells, 1-byte synthetic DA2E payloads, and —
found this phase — validated **COMPLETE when Park bytes collided
with N** (only all-four-identical was PARTIAL), although no
calibration can distinguish Park then.

Now:
- `da2e_capture_plan()`: per cell, read-only `01 0D` speed (0x12),
  `22 DA2E` (0x18), `22 5542` on **both** banks (0x12 gate witness,
  0x13 sidedness probe, never copied across).
- `validate_da2e_capture(doc)`: 8 cells (P/R/N/D x engine
  running/off), strict reply parsers (positive echo + length),
  per-state calibration via `workers.da2e_calibration`, COMPLETE
  only when **both** states calibrate and every cell has a speed-0
  witness; a moving speed witness INVALIDates the sheet; bank
  selector mismatch is a named finding; reply-length variance and
  state-dependent Park bytes are warnings with the gate rule.
- `da2e_park_calibrated(...)`: state-unknown decode **fails closed**
  when Park bytes differ by engine state (OwlDrive 00 01 running /
  00 06 off shape) until an engine-state witness is proven — no
  DID for engine state is cited, none invented.
- Synthetic fixtures for the three upstream candidate shapes
  (calgon 00 06, owl-dev 00 00+witness, owl-running) plus ambiguous
  and empty-trap shapes that must never calibrate. Labelled
  synthetic; no car values anywhere.
- `rehearsal.validate_capture`: Park-collision and <2-byte DA2E
  payload are now PARTIAL; synthetic fixture uses 2-byte payloads.

Remaining: the capture itself (parked session Block 5), plus a
proven engine-state witness if Park bytes turn out state-dependent.

## 3. CBS capture readiness (same module)

Was: reset bytes/owners/offered set mock-tested, but no capture
validator, version was caller-asserted, twin mirroring a label.

Now, mirroring upstream `mservice_worker.c` read flow:
- `cbs_capture_plan()`: `22 F150` + `22 10 01` at 0x60/0x12/0x29
  (upstream set) + 0x13 twin probe last. `22 10 02` deliberately
  not in the capture plan (post-refusal cluster read, §1).
- F90 slice of the upstream family table (MIT): KOMB_G11,
  DME8FF_R, DSC_G11 all CBS 6; **DME8FF_L has no upstream entry**,
  so 0x13 version is unknown/read-only by construction.
- `validate_cbs_capture(doc)`: family must match the module's
  expected F90 family; a `claimed_version` disagreeing with the
  F150 derivation is an error, never an override; item-list parse
  is stricter than upstream (ragged tail / duplicate ids flagged,
  upstream silently ignores the tail); `offerable_items` is the
  UI-offerable set (offered + owner version 5/6 + cluster-listed);
  twin verdict reported as seen-in-this-capture only — reset
  routing stays 0x12 whatever the probe shows.
- Synthetic fixtures: twin absent/mirrored/different.

Remaining: F150 indices + lists from the car; whether 0x13 mirrors
CBS; CBS version read on car (expected 6, unproven until F150).

## 4. Exact-36 presentation routes within config

`payload_config.exact36_presentation()` pins what the seeded
HealthOwlFS will actually show: 36 tiles in candidate order (cap
42), compiled-in `HU_SHORT/HU_LONG` names transcribed for the 36
(0x13 = "DME 2"/"ENGINE 2", 0x5D = "FRONT CAMERA", 0x08 = "LCW"
although the registry unit is radar rear right — honest mismatch,
no config renames a tile), primary scan asks 11 (7 quick-17 ECUs
full-only, 0x5E primary-but-not-quick), at most 16 codes/ECU shown
four at a time, VIN/readiness info page with no hide switch,
pre-first-scan stale primary-12 tiles until startScan/joinScan
reloads the seed.

Config routes that do exist: units.prefs seed, screen.txt,
gateway-ip.txt, DescFile label, and `dtc_<AA>.txt` fault
descriptions — now with `validate_dtc_text`/`build_dtc_text`
mirroring upstream parsing (sorted 6-hex TAB lines; unsorted files
silently hide entries upstream, fgets 200-byte split, 112-byte
description buffer). **No description file ships**: texts come
only from the user's own ISTA export (BMW texts never bundled).

Not config (SDP only): tile names/order, primary set, group/
single/faulty selective modes, registry/SGBD labels, scan-age UI,
hiding the VIN page.

## 5. Twin-bank bounded routes + MStrobe gate limits

`twin_bank_routes()`: per-channel claim levels with addresses and
caveats (boost single 0x12, knock twin via TuningOwlFS page,
misfire single despite 8 counters, flap twin via CalgonDD,
CBS-oil single pending twin capture, bank-balance headline =
none in payload). No config file in any suite selects a DME
address; labels stop single-bank screens overclaiming.

`strobe_gate_limits()`: each shipped-OFF alternative with its
failure mode — menu label, buttons/badge files, argv/env and
binary patch **cannot** block actuation; wrapper script is
unproven (pipe/STOP-kill/hand-back semantics on unverified HU
shell; needs its own parked proof); only SDP rebuild
`MSTROBE_GATES=1` + DA2E capture can gate. Shipped gates remain
OFF upstream, label `Strobe (parked only)` stands, parked
discipline is the maintainer's until SDP.

## 6. HealthOwlFS load-risk reduction, logic side

`healthowl_risk_register()` (7 risks: foreign diagbridge prewarm
adoption, framework-pair mismatch, gateway auto-discovery,
screen geometry, stale first-open tiles, VIN page, seeded-0
never asked) each with the config/logic mitigation available now
and the car-proof residual. New pre-stage checks:
`gateway_ip_verdict()` mirrors `gw_resolve()` (valid IPv4 pins;
garbage/missing silently becomes auto-discovery — surfaced before
staging, not discovered on the HU) and `screen_txt_verdict()`
(exactly 1440 540 or a finding). Staged sequence unchanged:
264 alone, gateway-unreachable first open, primary (11) then
full (exact 36). Load on W20204I remains unproven; staged restart
is the proof.

## 7. Bundle impact: none from this team (for Team 3/coordinator)

- `writeops.FEATURES` manifest text unchanged, `simulate_all`
  still 41 checks: host RC 10.0.0-rc1 bytes unaffected in
  principle (coordinator re-verifies at integration).
- `capture.py`/`payload_config.py` additions are host logic, not
  staged payload; native C change is host-parity only (MDeck-native
  QNX still 0/15).
- If the coordinator wants capture plans / dtc-text / risk register
  text in INSTALL.md or the user guide inside a bundle, that is a
  bundle-text change: **version bump required**, never reuse
  9.3.1-rc1 bytes. Precise suggested additions: DA2E 8-cell +
  CBS F150/list capture tables (parked pack Block 5 extension),
  "dtc_<AA>.txt: your own ISTA export only, none shipped",
  gateway-ip/screen.txt pre-stage checks, VIN info-page note.
- Do not ship any `dtc_*.txt`, units.prefs change, or TuningOwlFS
  extra on this team's say-so; those remain the maintainer/coordinator calls.

## 8. Tests and honest tiers

- New `framework/tests/test_phase11_improvement.py`: **29 tests**
  (DA2E shapes/calibration/fail-closed/adversarial, CBS capture/
  twin/version-claim/ragged-tail, refusal routing, presentation,
  dtc text, twin routes, strobe limits, load-risk logic).
- Adversarial fuzz (ad hoc, seed 20261214): 3,000 mutated capture
  docs + 2,000 dtc/gateway/screen strings, 0 crashes.
- Native workers vectors **946** (935 + 11 CBS refusal/before),
  `make -C native test` green (2,839 + 946 lines).
- `./ci.sh` **exit 0**; discover **647 tests OK** at run time —
  that count includes a concurrent team's +5 signing tests landed
  in-tree during the run (613 Phase 10 + 29 this team + 5
  concurrent). Bundle/installer suite not run by this team
  (disjoint scope; coordinator integrates).
- Tiers unchanged and not blurred: candidate **11/11** default
  260-270, car-proven **0/11**, MDeck-native QNX **0/15**,
  273 absent, overall judgement stays **60-70%** — this phase
  removes host-side capture/routing risk (a real CBS routing bug,
  a DA2E COMPLETE overclaim) but adds no car proof, no SDP build,
  and no payload change, so the cap basis is unchanged.

## 9. Remaining (host-fixable vs car/SDP)

Host-fixable next, if wanted: capture-sheet JSON dump/load with
VIN scrub (mirroring rehearsal), CBS poll-module selection logic
(owner-or-cluster) as a tested plan, dtc-text generation from a
user ISTA export file shape once the maintainer supplies one.
Car/SDP only: DA2E/CBS captures, engine-state witness, FLM01 map,
flap variant, DSC_G11 xDrive, HealthOwlFS load, MStrobe gates
compiled in, twin-bank gauges/headline, registry presentation,
273 Updates, signing. the maintainer decisions unchanged: parked session,
extras/launcher, tune vendor, AirPlay, hero.
