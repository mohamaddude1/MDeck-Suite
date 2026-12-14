# MDeck Phase 14 FIX2 — installer / export (auditors A + B)

2026-12-14, PC only. Fixes Auditor A A14-A1..A6 and Auditor B
B14-4 wording residuals on top of Team 3 framework (bundle
155, signing 19, phase14-slim prepared flag off). Nothing
installed on a car, nothing pushed, no authors contacted,
`framework/installer-exe/` untouched, NBT-AAD foreign via
NBTApps, detection-only, untouched.

**Canonical bundles unchanged 9.3.10-rc1** slim conditional
(default 260-270, 8,862,743 B, sha256 `f00c1730…f6a1`) +
full personal-only (18,638,237 B, sha256 `72e8b1f2…092b`),
both **UNSIGNED**; candidate 11/11, car-proven **0/11**,
MDeck-native QNX **0/15**, overall 60-70% unchanged. No
bundle rebuild, no version bump: these fixes are prepared
in on-disk `installer.py` / `mdeck_sign.py` only, exactly
like the phase14-slim pins. Builder `verify()` on dist
still reports only the prepared stale-installer marker;
coordinator integration must bump + rebuild before any of
this ships (never reuse 9.3.10-rc1 for new bytes).

## A14-A1 Medium — quadratic comment strip → linear

`_strip_xml_comments()` in `installer.py` replaces
`re.sub(r"<!--.*?-->", …)` in `connector_ids()` and
`_scan_manifest_file()`. It is regex-equivalent for closed
comments (first `<!--`, earliest `-->` at/after its end,
repeat) and preserves an unclosed tail verbatim, so ids or
DTD entities after an unclosed comment still claim/refuse
fail-closed exactly as before. The foreign scan strips
once and shares the result (`_connector_ids_stripped`)
instead of stripping twice. Measured: 240 kB of `<!--`
repeats + `<id>260</id>` now resolves in ~5 ms (was ~2 min
extrapolated, twice per manifest).

## A14-A2 Low — zip polyglot anchoring

`_check_local_headers()` (installer and signing tool mirror)
now anchors both ends: first central-directory entry must
start at offset 0 (fake-first-header `evil.sh` polyglot
refuses) and the last entry's data must end exactly at the
central directory offset from the EOCD (hidden gap bytes
refuse). Empty central directory with hidden bytes refuses
too. `_check_zip_container()` returns the CD offset so
callers do not re-read it. Canonical slim/full still load.

## A14-A3 Low — counter-state placement

`_check_counter_state_placement()` runs in
`check_counter_policy()` (preflight passes plugins+backup,
so dry-run predicts install): `--counter-state` refuses
inside Plugins, inside backup (including the journal path,
whose write previously destroyed the claimed memory),
through a symlinked parent into either, by descendant-inode
alias (bind mount), on HU prefixes, or under a non-folder
parent. Outside Plugins/backup passes and preflight writes
nothing. CLI help states the placement rule.

## A14-A4 Low — quarantine symlink dry-run prediction

`_check_quarantine_ancestors()` refuses if any existing
ancestor of a quarantine destination under backup
(quarantine root, per-folder parent, intermediate) is a
symlink or non-folder. It runs at rollback plan time — so
dry-run refuses exactly what real rollback refuses — and
again at execution before and after `mkdir`, so nothing is
moved through a planted symlink. Journal and user files
stay intact on refusal.

## A14-A5 Low — tree_hashes FIFO/dir/mode

`_tree_hashes()` records every entry with mode: `.` root
and dirs `dir:<mode>`, files `file:<mode>:<sha256>`,
symlinks `symlink:<mode>:<target sha256>`,
`fifo|socket|char|block|special:<mode>` (never opened;
regular files open O_NONBLOCK|O_NOFOLLOW + fstat so a
swap-to-FIFO cannot block). Symlinked dirs are recorded,
never descended. Journal schema validation accepts the new
formats plus legacy. `_tree_hashes_match()` requires exact
match for current-format recordings (FIFO/empty-dir/mode
loss in backup refuses rollback) and verifies legacy
recordings (bare-hex / `symlink:<hex>` from a pre-FIX2
installer) by projection, so rollback recovery of an old
install is not stranded; legacy blindness to
specials/modes is inherent to those journals. Hardlink
identity, ownership, xattrs, timestamps still unrecorded.

## A14-A6 Low — sign verify revocation/pin

`mdeck_sign.py verify` / `check_signature()` now parses the
installer's `PINNED_PUBKEYS_HEX` / `REVOKED_KEY_IDS`
literals with `ast` (never executed; `frozenset({…})`
handled; malformed/non-literal slots fail closed). A
revoked key or a key outside a non-empty embedded pin
refuses here exactly as the installer refuses it, even with
a matching `--fingerprint`. A key inside the embedded pin
authenticates without a CLI pin and says so. Empty slots
(UNSIGNED era) are reported as checked; if `installer.py`
is not beside the tool, output labels itself
pin-consistency only / pin-revocation NOT checked.

## B14-4 Low — export wording residuals

In `mdeck-github-export/prepare.py` (no re-prepare, no
push — snapshot still predates Phase 14 and must be
re-prepared + full-tree re-audited at integration):

- Sanitization prose now states the intentional MIT
  copyright-name exception (LICENSE + generated
  `LICENSE_TEXT`); maintainer-name audit hits are exactly
  those. The one incidental maintainer-name comment was
  removed, so hits drop from 3 to the 2 intentional ones.
- Known false positives are labelled on each audit line
  (sanitized fake VIN, QNX symbol email, hero-artwork prose
  mentions, intentional copyright), and the audit patterns
  are split-concatenated / non-capturing so `prepare.py` no
  longer matches itself — the old private-key self-match
  line is gone (clean unless a real hit exists).
- `docs/installer-exe-research.md` included /
  `framework/installer-exe/` excluded split is confirmed
  and stated in the generated EXPORT.md (research notes
  only, no code/binaries).
- `docs/phase14-audit-B-licence.md` added to
  `EXCLUDED_DOCS`, consistent with prior B-licence audits,
  so the integration re-prepare does not publish it.

## Tests (exact)

- Bundle/installer suite: **164/164** (was 155;
  `test_phase14_fix2` +9: prepared-state guard, A1 linear/
  equivalence/foreign-scan, A2 gap+fake-first, A3 placement
  matrix incl. journal path/symlink/HU, A4 dry+real
  quarantine symlink, A5 FIFO/dir/mode + tamper-refuses +
  legacy-journal rollback, B14-4 prepare wording/inclusion).
- Signing suite: **26/26** (was 19;
  `test_phase14_fix2_signing` +7: empty-slot
  self-consistency, revoked refuses, non-pinned refuses,
  embedded-pinned authenticates, no-installer labelling,
  pin-slot parser, A2 gap+fake-first in signing tool).
- ci.sh (791) not re-run by this team: no `framework/mdeck`,
  `framework/tests`, native or installer-exe files touched;
  coordinator integration should re-run the full set
  (791 + 164 bundle-inclusive, signing 26, porter 6).

## Coordinator integration additions

1. Bump + rebuild per Team 3 checklist (visual-QA RoadJet
   fringe delta, flip/drop phase14 flag, revert
   PHASE14-PREPARED assertions to `[]`, update truth pins).
   The rebuilt embedded installer then carries A14-A1..A5;
   journals written by it use the A5 tree format.
2. Re-prepare GitHub export + full-tree re-audit after the
   bump (B14-4a); confirm EXPORT.md audit lines show the
   labelled false positives and no private-key self-match.
   Push remains maintainer-gated.

Residuals unchanged: A14-A7 Info (nested DescFile scan /
builder nested-zip audit, optional, not in FIX2 scope),
A13-A2 counter allocation + ceremony decisions (maintainer),
UNSIGNED bundles, HealthOwlFS W20204I load unproven,
MStrobe gates OFF, native QNX 0/15, SDP route UNVERIFIED,
273 absent.
