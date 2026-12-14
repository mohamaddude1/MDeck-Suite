#!/bin/sh
# MDeck framework CI (phase 3): compileall + full tests + invariants.
# Stdlib only, no network, no car. Exit 0 only if every stage passes.
set -eu
cd "$(dirname "$0")"
echo "== compileall =="
python3 -m compileall -q mdeck tests release installer-core installer-app
echo "== invariants =="
python3 - <<'PY'
import ast, pathlib, sys
sys.path.insert(0, ".")
from mdeck import installer, input as inp, registry
# connector allocation: unique, 260-273, 274 reserved, weights descending
conns = [a.connector for a in installer.APPS]
assert len(conns) == len(set(conns)) and min(conns) >= 260 and max(conns) <= 273, conns
assert installer.RESERVED_CONNECTORS.keys() == {274}
weights = [a.weight for a in sorted(installer.APPS, key=lambda a: a.connector)]
assert weights == sorted(weights, reverse=True), weights
assert not ({243, 244, 245, 246, 247, 248, 230} & set(conns))
# registry: 36 ECUs, KAFAS 0x5D, twin DME separate
addrs = [e.address for e in registry.ECUS]
assert len(addrs) == 36 and len(set(addrs)) == 36
assert 0x5D in addrs and 0x50 not in addrs and 0x12 in addrs and 0x13 in addrs
# action blocks disjoint 260-274; key row inside x316..1124
blocks = [set(inp.action_block(c)) for c in range(260, 275)]
assert all(not (a & b) for i, a in enumerate(blocks) for b in blocks[i+1:])
assert (inp.KEY_ROW_X0, inp.KEY_ROW_X1) == (316, 1124)
# key-row height decision (cycle 3): 36px upstream-proven, not >=76px mock
assert (inp.KEY_ROW_Y0, inp.KEY_ROW_Y1, inp.KEY_ROW_H) == (494, 530, 36)
# stdlib-only imports in mdeck/ (Team 1 f90logic.py included if present)
stdlib = sys.stdlib_module_names
for f in sorted(pathlib.Path("mdeck").glob("*.py")):
    for node in ast.walk(ast.parse(f.read_text())):
        if isinstance(node, ast.Import):
            mods = [a.name.split(".")[0] for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            mods = [node.module.split(".")[0]]
        else:
            continue
        bad = [m for m in mods if m not in stdlib and m != "mdeck"]
        assert not bad, f"{f}: non-stdlib import {bad}"
# no car-connection defaults: --apply refused, HSFZ host explicit
from mdeck import cli
assert cli.main(["plan", "--inventory", "fixtures/clean-car.json",
                 "--apply"]) == 2
assert cli.main(["demo", "--workdir", "/tmp/mdeck-ci-demo",
                 "--apply"]) == 2
# payload policy (phase 4): 260-273 complete, AirPlay notice-only,
# NBT-AAD excluded, no GPL/PolyForm payload kind is stageable
from mdeck import payload
policy = payload.payload_policy()
staged = [e for e in policy if e["staged"]]
assert [e["connector"] for e in staged] == list(range(260, 274))
assert {e["kind"] for e in staged} == {"placeholder-mit", "notice-only-gpl"}
assert [e["name"] for e in staged if e["kind"] == "notice-only-gpl"] == \
    ["MDeckAirplay"]
assert any(e["name"] == "NBT-AAD" and not e["staged"] for e in policy)
# Phase 9: write-capable payload staged, tiers honest, bundle bumped
from mdeck import writeops
assert writeops.simulate_all()["ok"]
assert all(f["car_proven"] is False for f in writeops.FEATURES)
assert {f["connector"] for f in writeops.FEATURES} == \
    set(range(260, 271)) | {272, 273, 274}
assert len(writeops.FEATURES) == 17
assert all("mock-tested" in f["tier"] for f in writeops.FEATURES
           if f["connector"] not in (273, 274))
assert all("placeholder plan only" in f["tier"]
           for f in writeops.FEATURES
           if f["connector"] in (263, 266, 270))
assert [f["tier"] for f in writeops.FEATURES
        if f["connector"] == 273][0].startswith("ABSENT")
assert len(writeops.simulate_all()["checks"]) == 48
import sys as _s; _s.path.insert(0, "release")
from release_core import bundle as _b
assert _b.RC_VERSION == "13.0.0-rc1", _b.RC_VERSION
assert _b.STAGING_CLASS[273] == "E" and _b.STAGING_CLASS[274] == "E"
print("invariants OK: allocation/registry/action-blocks/stdlib/apply-refused/payload-policy/writeops-13.0.0-rc1-273-absent-48-checks")
PY
echo "== native workers (phase 9) =="
make -C native test
make -C native test-asan
echo "== tests =="
python3 -m unittest discover -s tests
echo "CI OK"
