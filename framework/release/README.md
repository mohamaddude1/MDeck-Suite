# release/ — reproducible RC packaging (phase 5, RC phase 7)

Versioned host-rehearsal bundle: generated manifests/descriptors/
notices + complete licence bundle (`licenses/`: full MIT texts for
CalgonDD/iDriveDeck/OwlDrive at pinned copyright lines, Barlow OFL
1.1 text -- font itself not included -- and excluded-component
notices for the GPL AirPlay receiver and PolyForm NBT-AAD,
notice-only) + sha256 hash manifest + NOTICE generated from the
payload policy and pins (CalgonDD v1.8.9, iDriveDeck 9c947a55,
OwlDrive v2.34). Payload classes **A=0 B=12 C=1 E=2** — no QNX
binary exists, so the builder refuses binary/excluded payloads
outright (`.so`, `*-qnx`, `packages/*.zip`, AirPlay receiver,
NBT-AAD, framework libs, traversal/symlink entries, forged
`licenses/` content) and `verify_bundle` re-checks a built zip for
the same exclusions, canonical NOTICE/licences, policy, pins, class
counts, hashes, hash chain, and the exact canonical zip encoding
(local/central headers, EOCD, level-9 deflate bytes).

RC version **13.0.0-rc1** (`bundle.RC_VERSION`, CLI default;
Phase 13 INTEGRATION bump because audit-D tier wording
altered writeops-manifest bytes — 12.0.1-rc1/12.0.0-rc1/
10.0.0-rc1/9.0.0-rc1/7.0.0-rc1 never reused; 36,937 B, sha256
`6e4d873bb16ec9c28e63353507cda0629482e8a0e30d92dd13c6e3f9bccdc0b7`,
65 entries), `-rc1` because no QNX
payload exists and the bundle is **UNSIGNED** — hash-chain internal
consistency only, no authenticity claim; compare the bundle sha256
out-of-band. Exact hash/size/chain: `../RELEASE-RC.md`.
Reproducible: sorted entries, fixed 1980-01-01 timestamps, fixed
attrs, deterministic JSON, per-entry deflate level 9. Build twice
(across processes/`PYTHONHASHSEED`) → byte-identical zip.

```sh
cd framework/release
python3 -m release_core.cli build --out /tmp/mdeck-13.0.0-rc1.zip
python3 -m release_core.cli verify --bundle /tmp/mdeck-13.0.0-rc1.zip
# Install/rollback rehearsal FROM the packaged bundle (synthetic HU):
python3 -m release_core.cli rehearse \
    --bundle /tmp/mdeck-13.0.0-rc1.zip \
    --inventory ../fixtures/both-collisions.json \
    --workdir /tmp/mdeck-rc-work
```

Licences: MIT notices preserved for all three cores; iDriveDeck
rebuild-from-source (never redistribute `packages/*.zip`); AirPlay
GPL-3 separate/excluded, 271 notice-only; NBT-AAD PolyForm excluded,
foreign via NBTApps, detection-only, never staged/installed/
updated/removed/renumbered/managed. Canonical installable
candidate is 9.3.10-rc1 slim/full (candidate 11/11, car-proven
0/11, native QNX 0/15, overall 60-70%; `docs/phase13-integration.md`);
PNGWing hero lineart is design-only reference/personal, out of
this bundle, slim/full and public export. No BMW/QNX proprietary material is included.
`--apply` is refused (exit 2) on every subcommand.
