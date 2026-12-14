# MDeck Suite Phase 12 — Re-auditor C: UI / touch / hero (independent)

Date: 2026-12-14. PC only; nothing installed, no fixes made (this
report is the only file written). Inputs read: `phase12-audit-c-ui`,
`phase12-team2-ui`, `phase12-fix2-ui`, `phase12-hero-artwork`,
`phase12-integration`, plus `design/HERO-LICENCE.md`,
`design/HERO-JUDGEMENT.md`, `design/GALLERY.md`, `design/DESIGN.md`
(current notes). Viewed myself full-size: 01, 03, 05, 06, 07, 10, 11,
13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 24, 25, hero-car,
states 01-day, 04-stale, 18-firstopen, 23-scan-busy, and the derived
hero lineart side/top/front/rear in `design/hero-art/`. Bundle and
hero-exclusion claims re-measured directly against the 9.3.7-rc1
zips, not taken from screens or docs.

## Checker re-run (by this re-auditor, exact)

`python3 design/src/check_ui.py` -> exit 0:

> RESULT: ALL CHECKS PASS (HU touch 18/18, installer 7/7, dims 26/26,
> contrast 36/36, focus 25/25, state focus 99/99 (+6 redirect, 20 N/A
> = 125), hero band PASS, day contrast 36/36, state dims 38/38,
> terminology/gallery PASS, grid PASS, focus-pixel 50/50,
> primary-fill/rail 56/56, font-floor PASS, self-test PASS)

Supporting lines confirmed in the same run: proven key row census
`49/92 HU targets extend outside it`; floor margin 45 HU targets
exactly 76px, 12 primaries exactly 88px, 03 grid 96x76/10px gaps;
night contrast worst 5.79:1 (dim on panel-focus), day worst 5.10:1
(day primary sub on accent); font floor >=14px, decision points
>=15px; bundle-truth clean vs dist manifest; negative self-tests
pass for HU/onboarding blue fill, installer unfilled primary,
destructive Restore filled, green step rail, unqualified blue-fill
phrase, proven-zone overclaim, AA-managed implication, mock-green
gateway, concept button without equivalent, 13px font and 14px
decision font. This matches the integration claim exactly. The
fix2/hero-era exit-1 (user-guide bundle relabel) is genuinely gone.

## Bundle truth 9.3.7-rc1 (re-measured)

- Slim `mdeck-suite-9.3.7-rc1-slim.zip`: 8,924,853 B, 120 entries,
  sha256 `1982d33de1abd5797f0dd191f3e2c5e01c80389f0613f780f619edd9c673f13c`.
- Full `mdeck-suite-9.3.7-rc1.zip`: 18,737,065 B, 215 entries,
  sha256 `d342735c163daedd54b28c3927b6db50e912ec1e89d0898eaabe118453267078`.
- Sidecars `sha256sum -c` OK both. Screens 13/14/15/16/17/18/19/20
  and GALLERY.md state 9.3.7-rc1, slim 8.9 MB/120, full 18.7 MB/215,
  default 260-270 = 67.0 MB/106 files, 271/272/105 personal-only,
  273 absent, 274 instead-of, exact-36 seed, Strobe (parked only)
  gates OFF. No stale 9.3.3-9.3.6 claim in current design docs
  (older numbers in README are labelled historical/superseded).

## C12-01..06 verification

### C12-01 blue-fill primary — CLOSED

Team 2's split language is what renders. HU/onboarding primaries are
dark tiles with a blue left spine (03 Rescan, 05 Apply, 06 Cancel,
07 Save snapshot, 10 Arm timer, 11 Start disabled with dim spine,
13 Check now disabled, 21 Start, 22 Next, 24 Use accent, 25 Open
Gauges); legends on 10 ("spine = primary") and 24 ("blue spine =
primary (no HU fill)") teach the rendered language. Installer PC
wizard retains blue fill (14 Review changes, 15 Make backup, 18
Done, 20 Close) with the three named dark safety exceptions visible
as drawn: 16 Start SSH copy locked, 17 Stop between folders,
19 Restore backup de-emphasised with Keep MDeck default-focused.
15 is the good edge case: Make backup is the filled primary but
Print plan holds default focus, so primary != default where the
consequential action sits. Step rails on 14-20/18-firstopen show no
green done steps; 18 Verify is the active step. Checker
primary-fill/rail 56/56 with negative tests, and the unqualified
"blue fill = primary" phrase now appears only installer-qualified
in GALLERY/DESIGN/SCREEN-SPECS/BINDING-CONTRACTS. The DescFile
evidence (no fill attribute exists upstream) makes this the truthful
fix, not merely a consistent one. Residual nit, not a reopen: blue
spine now shares the left edge with red fault spines (03 BDC/HU,
07 Head Unit), amber status-only spines (05) and the M-tricolour
spine on focused tiles (01 Gauges, 06 Cancel), so "spine" alone is
not unique — colour carries the meaning and the legend says so.

### C12-02 proven touch zone — CLOSED (wording); geometry still unproven

"Proven x180..1140" is gone from current docs; GALLERY.md header,
checker output and 22-onboard-touch itself now say design zone
x180..1140 inferred/NOT proven, proven key row x316..1124 only,
49/92 HU targets outside it, touch beyond the key row UNVERIFIED on
W20204I. That is exactly the audit's requested wording, on the
screen the maintainer would read, not only in docs. Nothing about the geometry
changed — 49/92 targets still sit outside proven geometry and
>=76px heights vs the proven 36px row remain unverified. Closed as
a truth defect; open as car evidence, correctly labelled.

### C12-03 spatial focus order — CLOSED

Defaults and order as drawn match spatial reading order: 03 ECU1
default, grid row-wise, Rescan last (spined, tap-direct); 05 Accent
default with swatches adjacent in order before Cluster map/
Diagnostics/Apply; 07 BDC default, Save snapshot last; 21 Skip
guide -> Start, 22 Tap demo -> Back -> Next, 25 Accent again ->
Open Gauges, each with the primary-right default-last exception
named; installer 14/18/20 default-last under Tab-wrap. Checker
enforces spatial order with a non-spatial negative test. Honest
limit: spatial order does not shorten 03 — Rescan is still up to 36
detents from ECU1 under the clamped model; tap-direct and BACK are
the mitigations, and the screen does not claim otherwise.

### C12-04 mock green — CLOSED

Headline/rail green is gone where the audit found it: states
04-stale rail reads "Mock" (amber), 05 Android Auto is amber
"Detected (ex.)" with no green dot, 03/06 Gateway (example) amber
and Scan Read-only blue, 23-busy Gateway/Fault codes amber,
18-firstopen connector numbers muted with "To open" rows and
0/11 subtitle, 17 done rows "done (example)" amber, 18 Matched
(ex.)/Kept (ex.) amber, 20 refusal wording muted, 10 rail/Last
example-labelled, clocks "20:43 ex."/"10:43 ex.". Remaining green
(03 clear cells, 01 "34 clear", 10 Best 3.4 s) sits inside
headline/example-labelled results, which is the stated rule.
Checker mock-green guard + negative test present.

### C12-05 legibility — CLOSED as stated; legibility itself UNVERIFIED

Font floor 14px / decision points >=15px is checker-enforced with
negative tests, disabled labels are muted with amber reason
sublabels (11 Start, 13 Check now, 16 Start), and GALLERY/DESIGN/
checker output all state contrast 36/36 is palette-pair arithmetic,
not legibility proof, glare/arm-length UNVERIFIED, day switch
trigger TBD. That is the honest disposition. It does not make 15's
dense optional/risk rows or HU footers proven-readable at 1440x540
in a car; no screen or doc now claims it does.

### C12-06 installer concept buttons — CLOSED

Every drawn concept button viewed names its CLI/manual equivalent
in its sublabel: 14 Check again "manual SSH inventory", Review
changes "CLI --dry-run next"; 15 Print plan "CLI prints diff · no
printer", Make backup "manual SSH copy out"; 16 Change folder "PC
folder you pick manually", Start SSH copy "locked · manual SSH, no
start button" with subtitle "CLI has no backup check"; 17 Stop
between folders "manual SSH: stop copy yourself"; 18/18-firstopen
Restore "manual SSH restore", Copy summary "no GUI · note hashes
yourself"; 19 Restore "manual SSH · no confirm screen"; 20 Copy
details "no GUI · note it yourself". Checker requires the
equivalent per button with a negative test. Shipped install remains
installer.py CLI + manual SSH, stated on every installer screen.

## NBT-AAD / Android Auto — status-only, verified

Everywhere viewed it is foreign and detection-only: 01 rail
"NBT-AAD foreign (ex.) / Detection only", 05 amber status strip
"Android Auto via NBTApps · detection only — NOT TAPPABLE" plus
Cluster map "Unknown · not AA sender", 13 "via NBTApps · detection
only · not updated by MDeck", 14/18/19 rows "never
installed/updated/removed/renumbered by MDeck", onboarding rails
"Detection only", installer rails likewise. No screen makes it a
target, toggle, Ready state or sender. Neither 9.3.7 zip contains
an nbt-aad/nbtapps entry (checked by name). Checker AA-managed
guard + required-phrase guard pass. No finding.

## Hero artwork — likeness, LCI, licence

What renders now is a true F90 sedan silhouette, a large step from
the programmatic grand-tourer profile: side view (01 night+day,
21, 25, hero-car) has correct sedan proportions, Hofmeister kink,
side gill, quad-exhaust suggestion; top view on 11 reads clearly
as the pattern preview with accent-front/red-rear glows; front and
rear views sit display-only in 11's left rail. Viewed at full size
the front lineart is unambiguously the LCI car — joined wide
kidneys, slim LCI lamps — and the rear shows LCI tails and quad
tips. Colour, wheels (multi-spoke, not the maintainer's S101SC or stock),
stance and badges are not his car; roundels are erased (blank nose/
plate area), though wheel-centre emblem-like marks survive at hero
size. Likeness remains UNVERIFIED and the maintainer judges — stated in
GALLERY, DESIGN, HERO-JUDGEMENT, README and on-screen footers
(21/25 "illustration, likeness unverified", hero-car caption).

Licence labelling in docs is strong and consistent: HERO-LICENCE.md
records no licence grant in PNGWing's terms, user-shared images,
downloader bears full responsibility, reference-only/personal use,
exclude from public export and slim bundle; NOTICES.md, GALLERY.md,
DESIGN.md and README repeat no-redistribution / LCI-not-pre-LCI /
likeness UNVERIFIED / out of bundles and public export / full-
personal inclusion not added, the maintainer decision pending. Exclusion
re-verified by this auditor: neither 9.3.7 zip contains a
hero/pngwing entry, and no zip entry is byte-identical to any file
in `design/hero-src/` or `design/hero-art/`; shipped
`extras-usb/mtools-picture.png` in both bundles is the original
programmatic art (42,098 B, sha256
`9bd86eb156366bca80ddd8be2272e1366d674888bc874a5d5020ad1a704f5208`),
matching the builder hash-pin in `build_bundle.py`.
`design/.gitignore` and root `.gitignore` cover hero-src/ +
hero-art/. The integration hazard (hero derivative overwriting the
payload picture) is genuinely fixed, not just documented.

### R-C12-1 (Medium) — LCI mismatch is documented everywhere except on the screens the maintainer judges from

The one place the known mismatch is not stated is the screens
themselves. 01 (night and day) heads the art "YOUR CAR ·
ILLUSTRATION" with caption "Your car pre-LCI · lineart illustration,
likeness unverified" — readable as the illustration being of his
pre-LCI car. 25 puts "M5 F90 · pre-LCI · twin DME" directly above
the LCI side art. 21, hero-car and 11 (whose front view is the most
obviously LCI of the set) carry likeness-unverified or nothing, but
no LCI note. Every doc correctly says the set depicts a 2021 LCI
car, not his 2019 pre-LCI; the screens, which are what the maintainer will
actually look at to judge likeness, imply pre-LCI. "Likeness
unverified" does not convey a known, specific, already-identified
difference. Fix direction (not done here): caption the art itself
as LCI lineart (e.g. "2021 LCI lineart · your car is pre-LCI ·
likeness unverified") on 01/21/25/hero-car/11, or drop "pre-LCI"
from the captions adjacent to the art.

### R-C12-2 (Low) — derivative renders are not gitignored; exclusion is procedural

`design/01/11/21/25*.png`, hero-car, their day/state variants and
the gallery/contact sheets embed the unlicensed artwork and are not
covered by either .gitignore (only hero-src/ + hero-art/ are).
Integration correctly states the public export must exclude or
re-render them and that the current export contains no hero files,
and the render fallback exists — but nothing mechanical stops a
future export/commit of `design/` from carrying derivative renders.
The checker has no guard for this. Procedural-only protection for
the exact asset class the licence note is most careful about.

### R-C12-3 (Low) — stale DESIGN.md table rows survive under the superseding notes

DESIGN.md's installer table still describes 19 as "confirm-first"
(the screen and fix2 truth: manual SSH, no confirm screen), and
earlier hero rows still describe a "pre-LCI headlight"/"unmistakable
pre-LCI F90 profile" for the fallback drawing. The Phase 12 notes
at the end supersede these, but a reader of the table alone gets
the pre-fix claim — the same propagation pattern C12-01/C12-02
were about. GALLERY.md (the generated index) is clean.

## Residuals unchanged by design (restated, not reopened)

C12-08 touch ergonomics: 03 packs 37 targets at the floor (96x76,
10px gaps), display-only rails invite dead taps on most HU screens
(mitigated by DISPLAY ONLY labelling), 01's six tiles still do not
map 1:1 to the 11-app install set (Live Data/Home no connector,
now labelled as such). Native HU/onboarding/installer screens
remain concepts; car-proven 0/11, MDeck-native QNX 0/15, touch
beyond the proven key row and rendered legibility UNVERIFIED, day
switch trigger TBD. None of these is claimed otherwise anywhere
viewed.

## Verdict

C12-01..06: all six CLOSED as truth/ergonomics defects, each with a
checker guard and negative self-test, verified on the rendered
screens rather than the fix reports. Checker exact: ALL CHECKS
PASS with the counts quoted above. Bundle truth 9.3.7-rc1 exact on
screens, gallery and zips. NBT-AAD foreign/detection-only held
everywhere, including bundle contents. Hero licence exclusion from
slim/full/public export verified by hash, builder pin in place.

Remaining: one Medium — the LCI-vs-pre-LCI mismatch is honest in
every doc but implied away on the hero screens themselves
(R-C12-1); two Lows — derivative-render exclusion is procedural
only (R-C12-2) and stale DESIGN.md table rows (R-C12-3). Counts:
High 0, Medium 1, Low 2, plus unchanged-by-design residuals.
Car-proven remains 0/11, native QNX 0/15, hero likeness UNVERIFIED
pending the maintainer, full/personal hero inclusion not added.
