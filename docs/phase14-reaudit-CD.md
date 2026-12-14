# MDeck Phase 14 — RE-AUDIT C+D (independent)

Date: 2026-12-14. PC only, read-only except this report. No fixes,
no rebuild, no push, no car contact, `framework/installer-exe/`
untouched (not read). Canonical audited: **9.3.11-rc1** slim
8,871,416 B / 120 entries, sha256 `039d6d42…a072891`; full
18,646,956 B / 215 entries, sha256 `0a9b1e3e…d53d9a9b` (re-measured
by this auditor, match `docs/phase14-integration.md`). Inputs:
`phase14-audit-C-ui.md` (C14-01..04), `phase14-audit-D-logic.md`
(H1-H2, M1-M6, L1-L5), `phase14-fix1-logic.md`,
`phase14-fix3-ui.md`, `phase14-integration.md`,
`docs/constraints.md` (no-Enavevo rule).

## Verdict

- **C14-01..04: all fixed** (evidence below). Checker re-run by
  this auditor: **ALL CHECKS PASS**. Design relabelled to
  9.3.11-rc1; hero LCI truth holds.
- **D H1-H2, M1-M6, L1-L5: all fixed.** This auditor's own probe
  script (`/tmp/p14reaudit_probe.py`, not in tree) re-ran the
  audit cases plus variants: **46/46 pass**. Parity
  `vectors_workers.txt` recounted directly: **1,358 total /
  1,026 unique**. `framework/ci.sh` re-run by this auditor:
  exit 0, **847 tests OK**, native + ASan/UBSan stages pass.
  `writeops.simulate_all()`: ok, 48 checks.
- **No Enavevo SSH shortcut exists** in UI, docs or logic (grep
  below). One residual explicitness gap remains (Low, CD14-01):
  the SSH-already-unlocked assumption is stated in
  `docs/constraints.md` + `docs/user-guide.md` but **not** in the
  installer concept screens or the shipped bundle `INSTALL.md`,
  where the operative step still just says "Enable temporary
  SSH (Bavarian SSH client)".
- Severity remaining: **High 0, Medium 0, Low 1** (host-fixable).
- Tiers unchanged, nothing raised: candidate 11/11, car-proven
  renumbered set **0/11**, MDeck-native QNX **0/15**, overall
  judgement **60-70%** (README / delivery-summary / integration
  all state this; no doc claims car or native proof).

## C — UI

Checker (exact, this auditor):
`PYTHONDONTWRITEBYTECODE=1 python3 design/src/check_ui.py` →
exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims
> 26/26, contrast 36/36, focus 25/25, state focus 99/99 (+6
> redirect, 20 N/A = 125), hero band PASS, day contrast 36/36,
> state dims 38/38, terminology/gallery PASS, hit-slop 18/18,
> parity 18/18, grid PASS, focus-pixel 50/50, primary-fill/rail
> 76/76, bundle-rail 11/11, font-floor PASS, self-test PASS)

Supporting lines unchanged in character: proven key row
x316..1124, **49/92 HU targets extend outside it** (touch beyond
key row UNVERIFIED), contrast is palette-pair arithmetic, day
switch trigger TBD. Viewed full-size by this auditor:
01-launcher, 05-settings, 14-installer-inventory,
16-installer-backup.

- **C14-01 (was Medium) FIXED.** `design/payload-resources/`
  no longer presents motif art as shipped or offers a live
  route: README + `manifest.json` state 9.3.11-rc1 truth
  (shipped `extras-usb/mtools-picture.png` is the motif-free
  derivative, 41,026 B, sha256 `f12c3ff2…5530`, builder
  hash-pinned — re-extracted from both 9.3.11 zips by this
  auditor, byte-identical in slim and full), design picture is
  a motif-free input (41,409 B, `d0582971…cbe2`), "do not
  install directly / do not copy to USB / do not swap into
  shipped image zips" on picture and all 11 previews.
  Generator `design/src/payload_resources.py` carries no
  `TRI`/parallelogram drawing and no `Install from USB`/`USB
  root` route (grep clean); manifest `bundle_target` is
  9.3.11-rc1. Manifest hashes/bytes re-verified against the
  actual files by this auditor: 12/12 match. Checker now scans
  this folder (ALL PASS above coexists with the fixed state,
  and FIX3's negative self-tests are in the checker self-test
  stage).
- **C14-02 (was Low) FIXED.** `design/HERO-LICENCE.md:100-112`
  Phase 14 addendum anchors on canonical 9.3.11-rc1, states
  neither zip contains the artwork, 2021 LCI vs the maintainer's pre-LCI,
  likeness UNVERIFIED, full/personal inclusion not added.
  This auditor re-verified exclusion: neither 9.3.11 zip has a
  hero/pngwing/lineart (or nbt-aad/nbtapps/enavevo) entry.
- **C14-03 (was Low) FIXED.** Viewed on 14 and 16 full-size:
  rail head `STEPS · DISPLAY ONLY`, amber line under every
  installer subtitle `Rows + steps: status only — not
  clickable · only the buttons below act (CLI/manual)`.
  Declared words carry it on every installer screen/state
  (`design/src/layout.py:404-409`); checker enforces it.
- **C14-04 (was Low) FIXED by labelling.** Viewed 05
  full-size: Cluster map row has no chevron, reads `Concept
  only · source unproven · not AA sender`, value `Unknown`;
  `Motif: concept only · shipped art motif-free` on 05 (and
  24 per source `render6.py:434`); DESIGN/BINDING-CONTRACTS/
  GALLERY/SCREEN-SPECS state the `///` header/spine + M Dark
  split are concept motif only and a native build must not
  carry the motif into shipped payload art without a the maintainer
  decision. The motif itself is still drawn on concept
  screens — that is the labelled, the maintainer-gated residual, not an
  overclaim; shipped bundle art is motif-free (C14-01).
- **Design 9.3.11 relabel: holds.** Installer rails viewed on
  14/16 read `Bundle 9.3.11-rc1 / slim 8.9 MB · 120 entries /
  full 18.6 MB · 215 entries`, matching the re-measured zips;
  onboarding 21/25, GALLERY, SCREEN-SPECS, payload-resources
  and HERO-LICENCE all state 9.3.11-rc1. Remaining 9.3.9/9.3.10
  mentions in `design/` are the historical
  `phase13-fix-ui.md` / `phase14-ui.md` era reports only.
- **Hero LCI truth: holds.** Viewed 01 full-size: eyebrow
  `ILLUSTRATION · 2021 LCI LINEART`, `2021 LCI lineart · your
  car is pre-LCI · likeness unverified`; same declared words
  on 11 (incl. front/rear rail `2021 LCI art` caption), 21,
  25 and day/state variants. Nothing calls it the maintainer's exact or
  pre-LCI car; exclusion from both bundles re-verified above.

## D — logic / write-ops

This auditor's probes (audit cases + variants, 46/46 pass):

- **H1 FIXED.** `request_clear` mid-sequence refused for the
  same bank and the other bank (`clear sequence outstanding
  (awaiting-reread on 0x12)`), other-bank snapshot blocked,
  outstanding step reply still feedable. Failed/malformed/
  empty re-read (`None`, truncated 59 02, `b""`) before the
  step reply recovers to `awaiting-reread` on the step reply.
  Caller-asserted zero-DTC re-read is label-only
  (`not-verified`, canonical state stays 6, unresolved
  retained), a later reply-parsed zero re-read reaches
  `verified`; abandon from the label emits the `10 01`
  hand-back restore.
- **H2 FIXED.** Adapter STOP (23 hand-back actions) passed as
  `actions` sends **23/23** under NBT-AAD active, no
  `gate_check`, and lease-held + background; mixed
  actuation+hand-back list under gate loss sends only the
  hand-back, replies index-aligned.
- **M1 FIXED.** `flap_handback_next(3,0,·)`: NRC 0x22 and
  no-answer are terminal, NRC 0x31 falls through to 60FD;
  unknown-variant positive-60FD → 611E is terminal. Adapter:
  regulated non-31 refusal sends no 60FD/60C1, pending banks
  retained.
- **M2 FIXED.** Out-of-phase 0x13 hand-back reply and
  duplicated 0x12 reply are dropped, record nothing, re-emit
  nothing. Every 60C1 action is `unverified=True` for
  variants 0/3/4, canonical and probe paths.
- **M3 FIXED.** Unknown current history file (`None`,
  non-bytes string/int) on failure → `needs-restore`, copy
  named, marker retained, no actions — for both 1-record and
  empty old history, no crash, no blind re-add.
- **M4 FIXED.** Gate loss (moving) with FLM on and no BDC
  session: `brake`, `timed_function`, `hold_output` and FLM
  whole-side all hand back the full 23-action STOP, FLM
  cleared, state `handing-back`.
- **M5 FIXED.** Accent `restore_factory` leaves probation
  armed at emit and does not claim it ended; `ack(False)`
  keeps probation + applied accent; `ack(True)` disarms.
- **M6 FIXED.** Canonical clear re-read exhaustion (5th
  failure) lands state 8 **with** hand-back `10 01`,
  `extended` cleared; adapter `pending_actions` carries it;
  recovery re-read verifies with no duplicate restore.
- **L1 FIXED.** Tune early 0x13 write reply dropped, nothing
  recorded; xDrive read-back during write phase dropped with
  pending retained, accepted after the write reply.
- **L2 FIXED.** `ServiceReset.evidence_saved` before `begin`
  is a structured refusal naming `begin`, no `TypeError`.
- **L3 FIXED.** Virtual 0x0D/0x0E and bulk 0xFE hand-back
  results record nothing pending; forged pending virtual
  output is skip-and-logged by `retry_handback`, no crash.
- **L4 FIXED.** `strobe_step(mask=0x80, pwm=0, ticks=100)`
  emits only the dark end step `2ed54200050001`,
  `handback=True`.
- **L5 FIXED.** `feature_manifest()` phase **14**; writeops
  prose names 9.3.11-rc1, no 9.3.9/9.3.10 strings remain.
- **Parity / CI:** `vectors_workers.txt` recounted:
  **1,358 total / 1,026 unique** non-comment lines.
  `framework/ci.sh` exit 0: **847 tests OK** (invariants,
  native gcc + ASan/UBSan stages included). Fix1 regression
  file carries 30 tests covering H1-H2/M1-M6/L1-L5.

## Enavevo / SSH-already-unlocked constraint

- **No shortcut built:** grep for `enavevo` across the tree
  (excluding `repos/` upstream checkouts and
  `framework/installer-exe/`, untouched) returns only the
  prohibitions in `docs/constraints.md:3-23` and
  `docs/user-guide.md:219-223`. No Enavevo/SSH-opening code,
  placeholder, UI route or doc promise anywhere in
  `framework/mdeck/`, `framework/native/`, `design/src/` or
  either 9.3.11 zip (entry names + text entries scanned).
  Framework logic contains no SSH code at all; install is
  PC CLI + manual SSH copy, NBT-AAD/NBTApps detection-only.
- **Explicit where it is stated:** `docs/constraints.md`
  (binding rule: SSH-already-unlocked assumption stated in
  install docs and installer UI copy; refusal, not a
  workaround, if not unlocked) and `docs/user-guide.md:218-223`
  (parked-install step names the assumption, Sq00ky issue
  #86, no Enavevo exploit without the L4 key, stop otherwise).
- **CD14-01 (Low, host-fixable) — assumption not yet explicit
  in installer UI copy or shipped INSTALL.md.** The concept
  screens that draw the SSH step say only `ENET + temporary
  SSH inventory` (14, viewed), `ENET in, temporary SSH` (16,
  viewed), `temporary SSH on` (14-nocar state), and the
  shipped `INSTALL.md` in **both** 9.3.11 bundles says only
  `Enable temporary SSH (Bavarian SSH client)`
  (`framework/installable-routes/build_bundle.py:2021-2022`).
  None states that MDeck does not open SSH, that SSH must
  already be unlockable via the user's existing legitimate
  tooling, or that there is no Enavevo route. Nothing implies
  MDeck opens SSH itself and the named Bavarian client is
  existing legitimate tooling, hence Low not Medium — but
  `docs/constraints.md` requires the assumption in installer
  UI copy, and INSTALL.md is the operative install doc a
  reader actually follows. Fix direction (not done): one
  explicit line on screens 14/16 (+ nocar state) and in the
  generated INSTALL.md, checker-guarded like the other
  installer truth phrases. Note the INSTALL.md change alters
  bundle bytes, so it needs the usual version bump + repin,
  never a silent 9.3.11-rc1 rebuild.

## Residuals (unchanged, not host-fixable here)

Car-proven 0/11, native QNX 0/15, overall 60-70%. Touch
beyond proven key row x316..1124 UNVERIFIED (49/92 targets
outside it), day switch trigger TBD, glare/arm-length
legibility UNVERIFIED, hero likeness + full/personal hero
inclusion pending the maintainer, concept motif in a future native
build pending the maintainer, Cluster map source unproven, flap S63
variant validity, DSC_G11 DBE1, CBS/tune twin mirroring, DID
scaling, tune vendor, accent/launch file workers, 273 +
signing key/counter, QNX SDP route, parked install session.
Nothing installed, pushed or rebuilt by this re-audit;
installer-exe untouched.
