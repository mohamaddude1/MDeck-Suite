# MDeck Suite Phase 13 — signing ceremony readiness (dry-run)

> **Phase 14 addendum (2026-12-14):** canonical bundles are
> now 9.3.10-rc1 slim/full (Phase 13 integration), still
> UNSIGNED, no real key. C02 now has a plan validator
> (`framework/signing/counter_plan.py`) and the dry-run
> gained D13 pair rehearsal + pinned canonical hashes.
> Record: `docs/phase14-team3-framework.md`. The 9.3.9-rc1
> figures below are the Phase 13 prepared-state record.

2026-12-14, PC only. **No real/release key was created, pinned
or published.** Canonical bundles remain **9.3.9-rc1 slim
(conditional, default 260-270, 8,931,691 B, 120 entries,
sha256 `fe0b71a6bf40ac5d7588238cb98a2a695117d31dce90cbc22622b9901c291ea1`)
+ full (personal-only, 18,743,910 B, 215 entries, sha256
`bdcf3e7884690deed1b4731b806b81c821eca9061e4edc7830e208bd653f090b`)**,
both **UNSIGNED**; authenticity today is the sha256 value
verified out-of-band only -- the `.zip.sha256` sidecar beside
the zip is not out-of-band (whoever can replace the zip can
replace the sidecar). Candidate 11/11, car-proven 0/11,
MDeck-native QNX 0/15, overall judgement 60-70% unchanged.
Nothing was installed on a car, pushed, or sent to an author;
NBT-AAD remains foreign via NBTApps, detection-only. Bundle
version was not bumped and bundles were not rebuilt — that is
coordinator integration work if/when a real ceremony happens.
Design record: `docs/signed-updates.md`; tool:
`framework/signing/mdeck_sign.py` (Ed25519, RFC 8032, stdlib).

## What Phase 13 added

`framework/signing/ceremony_dryrun.py` — a host-side rehearsal
of the whole ceremony mechanics plus the ceremony checklist as
data (`CEREMONY_CHECKLIST`, C01-C14), with tests in
`framework/signing/test_ceremony_dryrun.py` (9 tests).

```sh
python3 framework/signing/ceremony_dryrun.py --checklist  # creates nothing
python3 framework/signing/ceremony_dryrun.py              # full dry-run
python3 framework/signing/ceremony_dryrun.py --json       # machine report
python3 -m unittest discover -s framework/signing -p 'test_*.py'
```

A full dry-run creates a 0700 temp workdir **outside** the
project tree (a named `--workdir` must not already exist and
must not be inside the tree; both refuse), generates a
**throwaway** key there, signs a **synthetic** bundle only,
runs the negative cases, then deletes the workdir seed-first
(best-effort zero overwrite; SSD wear-levelling means that is
hygiene, not proof of erasure). The report's throwaway
fingerprint is labelled DO NOT PIN OR PUBLISH. The canonical
bundles are only read (hash/sidecar/unsigned check), never
signed.

Dry-run checks, all passing at Phase 13 (D01-D12):

| id | check |
|---|---|
| D01 | no `.key` / `.sig.json` / `pin.json` material in `framework/signing/` or `dist/` |
| D02 | installer `PINNED_PUBKEYS_HEX` and `REVOKED_KEY_IDS` still empty (parsed read-only, installer not edited) |
| D03 | slim+full present, sha256 matches sidecar, no signature beside either (UNSIGNED) |
| D04 | throwaway keygen outside tree, seed file mode 0600 |
| D05 | pin JSON shape, `key_id`/fingerprint recompute, no seed in pin |
| D06 | synthetic bundle signed at release_counter 1 with counter-state |
| D07 | verify OK against pin file and against grouped fingerprint |
| D08 | tampered bundle refuses; wrong fingerprint refuses |
| D09 | counter reuse refuses (see finding below) |
| D10 | missing envelope reports UNSIGNED (exit 3), sidecar-only authenticity |
| D11 | throwaway workdir deleted; nothing kept/pinned/published |
| D12 | no seed material in the report |

## Finding: slim+full counter allocation must be decided first

The sign-side counter-state is per key and refuses reuse, so
the slim and full envelopes of one release **cannot share one
counter value** under one state file (D09 proves the refusal).
Distinct monotonic counters per envelope work, but then an
installer that recorded the higher counter will treat the
lower-counter sibling bundle as a downgrade unless the install
side is given a floor / explicit allow-downgrade. Checklist
item **C02 (blocking, coordinator)** requires the allocation
plan — start value, slim/full order, install-side implication
— to be written down before any key is generated, or the
envelope/counter format changed in an integration phase first.
This team did not change installer/signing semantics.

**Decision owner: the maintainer (A13-A2, deliberately not decided by
the Phase 13 fix team).** Options to choose between before
any real key exists: (1) distinct monotonic counters per
envelope with a written slim/full order plus an install-side
floor/allow-downgrade rule for the lower-counter sibling;
(2) change envelope semantics (e.g. per-bundle counter
namespaces) in an integration phase, then re-audit;
(3) sign only one bundle form per release. Until the maintainer picks,
C02 stays blocking and no ceremony starts.

Second honesty note (C03): `keygen` writes a raw hex seed file
(0600) and refuses in-tree paths and overwrites, but it does
not encrypt. Encryption is the storage layer's job: the real
seed belongs on encrypted/offline storage the maintainer controls, with
a sealed offline backup verified before anything is published.

## Ceremony checklist (C01-C14, 13 blocking)

Full text with evidence per item: `--checklist` above. Shape:

- **decide** (C01-C03): the maintainer's explicit go; counter plan (C02);
  seed storage + sealed backup chosen, passphrase the maintainer's alone.
- **prepare** (C04-C05): dry-run green on the ceremony
  machine; pin slots empty, bundle version current, suites
  green at exact counts.
- **generate** (C06-C07): offline, outside the tree, the maintainer
  present; abort on any refusal; backup verified readable
  before publication. Losing the seed = new key + manual
  re-trust, never silent rotation.
- **publish** (C08): grouped fingerprint + pin JSON out-of-band
  through a channel the maintainer controls, read back
  character-for-character. Publication is what makes later
  signatures authenticity.
- **integrate** (C09, coordinator): version bump (never reuse),
  embed public key in installer `PINNED_PUBKEYS_HEX`, rebuild
  slim+full byte-identical, builder verify 0 problems, fresh
  sidecars. From that build destructive installer runs refuse
  unsigned/other-key bundles.
- **sign-release** (C10-C11): allocated strictly-increasing
  counters + counter-state (a failed envelope write burns its
  counter; back the state file up with the pin); verify each
  envelope against the published pin, not the embedded key
  alone — self-consistency is not authenticity.
- **verify-install** (C12): installer dry-run with signature +
  pinned fingerprint + counter-state on a plugins copy;
  unsigned/wrong-key refuse; rollback stays counter-exempt.
  Parked-car steps remain the maintainer-gated, not ceremony steps.
- **rotation** (C13, non-blocking until needed): new key the
  same way, both pinned during transition, old `key_id` to
  `REVOKED_KEY_IDS`; an installer that never receives the
  revocation build cannot know — stated, not hidden.
- **abort** (C14): seed ever in repo/chat/car/bundle, seed
  group/world-readable, fingerprint readback mismatch, counter
  reuse attempted, superseded/misnamed bundle, or any dry-run
  check failing. After keygen, abort = treat seed as exposed,
  destroy it, restart from C01 with a fresh key.

## What this does not prove

The dry-run proves the mechanics (keygen/pin/sign/verify/
refusals/cleanup) on this PC today. It does not create
authenticity, does not sign or pin anything real, does not
build connector 273 Updates (still absent 0/1, SDP build), and
does not raise car-proven 0/11 or native 0/15. Until the maintainer runs
the real ceremony, every bundle stays UNSIGNED and the
out-of-band sha256 is the authenticity check.
