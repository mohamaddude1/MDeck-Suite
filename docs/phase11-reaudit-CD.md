# MDeck Phase 11 RE-AUDIT C+D — UI/touch + F90 logic (independent)

2026-12-14, PC only, read-only except this report. Nothing installed,
no car, no push. Inputs: `phase11-fix3-ui.md`, `phase11-fix2-logic.md`,
`phase11-integration.md`, audits C/D. Screens re-viewed full-size:
14, 15, 16, 10, 23, 24, 01, 03. Logic re-probed with independent
adversarial scripts (in /tmp, not shipped), not only the fix tests.

## Verdict

No High remaining in C or D scope. C11-01/02 fixed as designed;
C11-03 fixed on installer/onboarding but **incomplete on HU screens**
(one Medium residual, R-CD-1). Logic H1–H4 all verified fixed by
independent probes. Tiers unchanged and honest: candidate 11/11
(260–270), car-proven **0/11**, MDeck-native QNX **0/15**, hero
illustration not the maintainer's exact car.

## Checker / suites re-run by this auditor

- `cd design && python3 src/check_ui.py` → exit 0:
  `RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
  26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
  redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
  state dims 38/38, terminology/gallery PASS, grid PASS,
  focus-pixel 50/50, font-floor PASS, self-test PASS)`.
  Bundle-truth line: 9.3.3-rc1, slim 120 / full 215 entries,
  default 67.0 MB / 106 files — matches integration.
- `python3 -m unittest framework.tests.test_phase11_fix2_logic`
  → 20 tests OK.
- Parity recount: `vectors_workers.txt` = **1,016** non-comment
  lines, as claimed.
- `make -C framework/native test` → exit 0, 2,839 + 1,016 vector
  lines ("host-stub build OK; QNX compile unverified").
- `make -C framework/native test-asan` → exit 0, workers
  ASan/UBSan OK, output byte-identical. (Clang ASan not re-run;
  fix2 documents missing runtimes on this box.)

## UI: fixed, verified on pixels

- **C11-01 fixed.** 15 retitled "Review plan — choices are CLI
  flags", no checkboxes anywhere (checker fails on `[ ]` in render
  sources; grep confirms none drawn), six separate optional risk
  rows (271/272/274/105/112/118, each own risk label, 105/112/118
  ungrouped), 14 slim/full row labelled "CLI choice … pick the zip
  in the CLI", 15 default focus Print plan (blue ring), Make backup
  blue-fill primary unfocused. Honest concept: selection is CLI,
  stated on screen. Operable in-wizard selection still not built —
  correctly, since shipped installer is the CLI.
- **C11-02 fixed.** 16 default Back (ring), Start SSH copy
  visible-disabled "locked until backup verified", amber
  Not done / Not yet / Rollback path **Not ready**, subtitle "no
  backup verified yet", example-train chip amber. 10 default is the
  selected 0–100 chip (ring + inner outline + SELECTED tag), Arm
  unfocused. 23 default Later (ring), Run first scan primary fill
  unfocused, "First scan (example)?", gateway "not checked yet",
  amber dots. `NEVER_DEFAULT` checker-enforced.
- **C11-03 fixed where claimed.** One language visible on 15/16/23/
  24/10-chip: blue outer ring = focus, blue fill = primary
  unfocused, white inner outline + SELECTED tag = selected. 24
  M Dark selected+focused inside ring, Use accent primary
  unfocused, legend on screen. 14 Review changes is primary+focus
  (fill + ring) — consistent.
- **C11-06 headline labelling verified** on 01 (every tile/rail
  value "example", "Native concept · example", likeness
  unverified), 03 ("Example result", example faults), 14/15/16
  (amber example-train chip), 10/23 example headers.

## Logic H1–H4: fixed, independently re-probed

- **H1 history 0x63 + bounds — verified.** Items 1–13 (27–123 B,
  step 8) all OK with action ECU 0x63 (99) and
  `31 01 A0 81 + record`; 0/14/15 items, count-byte mismatch,
  count 0 at 27 B, day 0, status 9, item code 0, erase carrying a
  record, bool op, preview mismatch all refused (INVALID, no
  actions). Erase = `31 01 A0 80` at 0x63.
- **H2 native/Python xDrive bounded polls — verified.** After
  write→readback transition, unknown read-backs 1–7 poll (OK,
  state 3, one read action), 8th = UNRESOLVED state 4 no action,
  9th = INVALID. Same bound for invalid values (7, True, 1.0 —
  all treated unknown, bounded identically). Native mirror code
  (`mw_xdrive_reply`, polls>=8) matches; parity vectors pass.
- **H3 clear completion — verified.** Exhaustive canonical probe:
  all reply-code sequences length ≤5 over codes 0–6; state 7
  verified reachable only via full erase-ok + info-ok + zero-DTC
  re-read (minimal `0,0,0`), session variant `2,0,0,0,0`, or
  bounded re-read retries then zero — never from refused/failed/
  malformed steps or faults-remain. Adapter strict parsing:
  `54 FF FF FF 00`, `54 FF`, `7F 14 78 00` all malformed →
  re-read only, never positive. (Bytearray `54` accepted as
  bytes-like — reasonable, not a finding.)
- **H4 timed allowlist — verified exhaustively.** All 256 function
  bytes × ticks {1,2,0,65536}: accepted exactly for allowlist
  {01,03,04,05,09,0A,0C,0D,0E,0F,12,13,14,19} with ticks 1–2,
  dipped 0x03 ticks=1 only; zero mismatches. Parking-chime traps
  0x10/0x11, 0x00/0x02/0x15/0xFF refused both directions.

## Remaining, by severity

### Medium

- **R-CD-1 (C11-03 residual): HU "primary" buttons have no blue
  fill.** On 10, Arm timer is declared `primary` in
  `design/src/layout.py` and sublabelled "primary · parked only",
  but renders dark like Reset/Back (`render3.bigbtn` has no accent
  variant). The stated language "blue fill = primary" (24 legend,
  SCREEN-SPECS) therefore does not hold on HU screens; a user
  scanning for the blue primary finds none on 10 (same pattern
  presumably on 11 Start / 13 Check now, declared primary, not
  re-viewed here). Safer-looking for Arm, but it breaks the one
  language C11-03 was meant to establish, and the checker cannot
  see it (focus-pixel checks rings, not primary fill). Fix is
  small: accent-fill variant for declared primaries, or drop
  "primary" from HU declarations/labels and state the exception.
  Concept-only impact; no car risk.

### Low

- **R-CD-2: installer step rail shows green "done" steps against
  example state.** 15 shows step 1 green, 16 shows steps 1–2 green,
  while 14 says "nothing checked yet" and 16 "no backup verified
  yet". Plausible as wizard progression, but as example screens
  the green done state is live-looking (C11-06 residual class).
- **R-CD-3: unlabelled example values inside example screens.**
  10 rail Gear/Speed/Oil and "Last 3.6 s · 4 runs"; 03 rail
  "Gateway Free / Read-only" green and left-rail counts. Header/
  footer example labels cover them, but per-value labelling (as
  done well on 01) is not uniform.
- **R-CD-4: 15 density.** Optional rows and the blue footer line
  are readable full-size but tight to the card border; contact-
  sheet scale remains unreadable by construction (stated in
  GALLERY.md). Font floor ≥13px checker-enforced; glare/arm's-
  length legibility still unproven (no car).
- **R-CD-5 (C11-08, unchanged by design):** 03 grid 36 cells
  96×76, dial reach up to 36 detents, display-only rails both
  edges, 01 tiles not 1:1 with shipped 11 apps (Live Data/Settings
  are native-concept faces, labelled). Needs a layout decision,
  not a relabel.

### Car / SDP / the maintainer-gated (not host-fixable, unchanged)

- **Hero (C11-10):** still a stylized illustration — long rear
  overhang, short front deck, tiny kidney ovals, hexagonal
  headlights, two exhaust tips, oversized thin-spoke wheels.
  Honestly labelled "YOUR CAR · ILLUSTRATION / likeness
  unverified" on 01. **Not the maintainer's exact pre-LCI F90**; the maintainer judges.
- Logic M2 live witness acquisition (DA2E/speed/ignition/engine)
  still caller-asserted, fail-closed; FLM01 map, flap variant,
  DSC_G11 xDrive, CBS version/twin mirroring, HealthOwlFS load on
  W20204I, service-history/clear on car — all parked-session
  evidence. MStrobe gates compiled in, twin-bank gauges, 273,
  signing, native QNX payload (0/15) — SDP items.
- Native screens/day mode/touch beyond key row remain concept;
  shipped install is installer.py CLI + manual SSH.

## Tier honesty

Candidate 11/11 default 260–270; car-proven as renumbered set
**0/11**; MDeck-native QNX **0/15**; overall 60–70% band basis
unchanged. Phase 11 C/D fixes remove host-side blockers; they add
no car proof. No claim in fix2/fix3/integration was found inflated
except the C11-03 "one language" claim, qualified by R-CD-1.
