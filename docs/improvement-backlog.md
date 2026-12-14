# MDeck Suite — improvement backlog (Team 1)

Ranked v1 / v1.1 / phase 2. Effort = engineering on top of reused upstream
mechanisms (manifest §0), assuming QNX build path exists (framework team
gate — no licensed SDP/framework libs on this box, `docs/audit.md` §7).
Risk = car/user risk if shipped wrong, not schedule risk. Every item:
host mock-gateway tests first, PASS-SCAN before car, read-only default.

## V1 (ship in first car-proven bundle)

| # | Item | Effort | Risk | Evidence / gate |
|---|---|---|---|---|
| V1-1 | Connector renumber 260-273 + one installer inventory/refusal/backup/rollback | M | Med (menu loss) | Collisions manifest-verified; installer patterns reused (manifest §0/§2) |
| V1-2 | Touch key-row (OwlDrive invisible-button pattern) on every FS page + focus sync; RHMI touch verification | M | Low | OwlDrive v2.23 car-tested; x316..1124 geometry `fs_screens.c:41-44` |
| V1-3 | Fault codes 264: 36-ECU registry scan, selective modes, no learned-skip, 0x78-extends, late-reply drop, masked VIN | M-L | Low (read-only) | Health Owl design + F90 registry; PASS-SCAN gate |
| V1-4 | Twin-DME bank-balance boost in Gauges 260 (4205 both banks, lower-bank headline, delta info-only) | M | Low | 4205 corroborated scaling; alert threshold UNVERIFIED until baseline |
| V1-5 | MStrobe gates compiled in, no track bypass, DA2E Park verified on F90, per-output hand-back | M | **High if wrong** (actuation) | `mstrobe_worker.c:83-84,206,245`; parked test only, the maintainer present |
| V1-6 | FLM01 routine path replacing refused D6DC; whole-side labelled; virtual-indicator routing via mirrors | M | High if wrong | MLights PROVEN-F90 externally; on-HU untested |
| V1-7 | MTools sole accent owner, accent-apps.map extended, second writer refused by installer | S-M | Med (boot loop) | Auto-revert + factory backup reused |
| V1-8 | HSFZ-only diagnostics + MOST fallback disabled when NBT-AAD detected; lease discipline suite-wide | S | Med (MOST contention) | Merge-plan NBT-AAD rules; Supra-fork precedent |
| V1-9 | Action-ID registry + duplicate-refusal test (Owl v2.32 / CalgonDD fda27ae lesson) | S | Low | Silent dead buttons otherwise |
| V1-10 | F90 profile assertion fail-closed (W20204I exact, 1440x540, twin DME, FLM01 probe) | S | Low | Profile §1.2; framework-pair gating reused |
| V1-11 | Dedupe merges: Shift+gear, Warm-up targets, Launch Ready state, EngineCodes re-read | S-M | Low | Merge-plan dedupe table |
| V1-12 | Mock-gateway F90 fixtures (36 ECUs, KAFAS 0x5D, silent/refusing/late/0x78, twin-DME split codes, lease contention) | M | Low | OwlDrive harness pattern |
| V1-13 | DID verification capture vs ProTool, both banks, pre-registered tolerances (§5.2 manifest) | M (car time) | Low parked | Only 4205/586F corroborated today |
| V1-14 | AirPlay optional with GPL separation + source, or dropped by the maintainer | S | Low (licence if mishandled) | GPL-3 separate program |
| V1-15 | Tune slot 272 empty until vendor confirmed; installer one-tune-app enforcement | S | Low | Vendor unknown — do not assume |

## V1.1 (after v1 car-proven)

| # | Item | Effort | Risk | Gate |
|---|---|---|---|---|
| 1.1-1 | Exhaust flap tile (264 or tune app, one owner) after parked S63 both-bank verification | S-M | Med | Diagnostics pulled, hand-back proven |
| 1.1-2 | Bank-balance delta alert with threshold from the maintainer's baseline logs | S | Low | V1-4 data |
| 1.1-3 | Per-bank rail/AFR/oil-pressure gauges for DIDs accepted in V1-13 | M | Low | Scaling fixtures |
| 1.1-4 | Sport 269 signal validation on S63/G30 (tiles blank until proven) | S-M | Low | Capture vs known source |
| 1.1-5 | MService history write enablement (exact-bytes preview + restore rehearsed) | M | Med | Read-first v1 evidence; CBS reset still excluded |
| 1.1-6 | Updates 273 with signed USB design (no unsigned path) | M-L | Med (supply chain) | Signing design review |
| 1.1-7 | FLM01 channel→lamp map (the maintainer mapping session) → per-element MStrobe patterns | M (car time) | Med | One-channel-at-a-time, parked |
| 1.1-8 | DTC description import UX (user-generated files only) | S | Low | No bundled BMW texts |
| 1.1-9 | Gauge layout presets for F90 (bank-balance default page) | S | Low | the maintainer preference |

## Phase 2

| # | Item | Effort | Risk | Gate |
|---|---|---|---|---|
| P2-1 | Single-launcher shell on 274 over proven workers (MApps pattern generalised) | L | Med (crash domain) | V1 car-proven; action-ID audit; step-aside per worker |
| P2-2 | Tuning page in Gauges: target/actual/knock/misfire with wrong-DME fix (§5.3 manifest) + DID probe | L | Low read-only | All DIDs §5.2-accepted both banks |
| P2-3 | Read-only xDrive torque-split tile | M | Low | A155 scaling + F90 ratio validation |
| P2-4 | xDrive RWD switch (OwlDrive gating pattern, HSFZ, parked, engine-off question resolved) | M | **High** | Fault picture clear, PASS-SCAN, the maintainer explicit go-ahead, DSC_G11 proof |
| P2-5 | All-ECU fault clear (per-ECU, parked, confirm, re-read) | M | Med-High | Scan proven read-only over time |
| P2-6 | CBS/service reset | M | High | Missing-service fault understood first |
| P2-7 | Cluster/HUD features | L | High | PASS-CLUSTER (currently failing) — blocked |
| P2-8 | M Memory / Game Room re-evaluation | S | Low | Upstream car-tested at 1440x540/W20204I |

## Explicitly never / excluded

Second Android Auto path; HUD gauges while NBT-AAD present; learned
not-fitted ECU suppression; MOST diagnostics while NBT-AAD uses MOST;
unsigned USB updates; bundled BMW DTC/SGBD/CAFD data; redistributing
iDriveDeck `packages/*.zip`; linking GPL AirPlay receiver into MIT code;
trial-sending tune commands to identify vendor; MStrobe track bypass in
F90 profile; presenting 0x12-only values as whole-engine.

## Phase 7 disposition (2026-12-13/14)

Every item above is dispositioned closed/deferred with owner/gate
in `docs/phase7-improvement.md` §2 (no silent open items). New
archaeology items from `docs/phase6-improvement-audit.md` §1 are
rows A1–A12 there (NRC 0x72 tune branch, 16-font budget, ECHILD
supervision, picture-list lookup, coupled outputs/end-reason,
service-reset deferral, busybox tool limits, 230 citation,
speed-lost/freshness/format-rejection, GS7D36SG/locale/ENET-edge,
telemetry port registry, split-node/Jacinto, ABI export-diff,
low-oil clamp, tape-function warning, link-test wording,
link-retention, grouped reads, skip-scope, 12 s attach/dimmed
peaks, sentinel replies).

## QA effort/risk sanity (Team 1B, 2026-12-13)

- V1-3 is the long pole: treat M-L as L until the mock-gateway fixtures
  (V1-12) exist; V1-12 should land before V1-3/V1-4, not in parallel.
- V1-5+V1-6 are one car-test session, not two: gate verification (DA2E)
  and FLM01 whole-side control must be proven together, parked, before
  any pattern ships; combined risk stays High until that session passes.
- V1-2 touch key-row is M only if the OwlDrive slot geometry transfers
  unchanged to CalgonDD/iDriveDeck FS renderers; RHMI native-touch
  verification is a separate unknown that could add an overlay pass
  per menu app (budget +S-M contingency).
- V1-13 effort is mostly the maintainer's parked car time, not code; schedule it
  as one session with the capture sheet in `docs/QA-improvement.md`.
- No item depends on PASS-CLUSTER; P2-7 correctly stays blocked.
