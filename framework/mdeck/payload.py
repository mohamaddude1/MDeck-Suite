"""Payload staging policy (phase 4): what may be staged per connector.

Licence boundary, stated once and enforced in code + verify:
- Connectors 260-270, 272, 273: placeholder payload files DERIVED from
  the MIT allocation data in installer.APPS (name/connector/weight/
  supersedes). No upstream binary, no iDriveDeck packages/*.zip, no
  copied upstream code or assets is staged -- the real QNX plugin/worker
  is a remainder item (QNX-PORT.md). Each app folder gets payload.txt
  (descriptor naming the intended lib<App>.so + worker) and NOTICE.txt
  (MIT attribution for the three MIT cores the design derives from).
- Connector 271 MDeckAirplay: NOTICE-ONLY. The AirPlay receiver is a
  separate GPL-3 program (CalgonDD third-party/AirPlay-receiver-source.zip,
  native/build.sh:119); no GPL payload is staged here. The staged folder
  carries only our generated manifest/DescFile (connector reservation)
  plus NOTICE-GPL.txt saying the receiver is excluded and must ship
  separately with source, or be dropped. It gets NO payload.txt.
- NBT-AAD via NBTApps (PolyForm Noncommercial): foreign,
  detection-only; never an MDeck app, never installed/updated/
  removed/renumbered or touched by MDeck, no second Android Auto
  path, no HUD/cluster sender; listed in EXCLUDED so the policy is
  auditable end to end.
- 272 MDeckTune: placeholder staged in the host rehearsal bundle;
  the tune slot sequence (identify one vendor -> confirm -> send
  once -> read-back -> restore previous) is built+mock-tested in
  mdeck/writeops.py; vendor wire bytes are profile data at
  identification, never invented or trial-sent.
- 273 MDeckUpdates: ABSENT from the canonical installable bundles
  (reserved, bundles unsigned, anti-downgrade unwired; design only
  in docs/signed-updates.md).  The host rehearsal bundle carries a
  synthetic placeholder folder for allocation/rollback rehearsal
  only -- that is not a shipped Updates app and no unsigned update
  path exists.
"""
from . import installer
from .installer import BY_NAME, Refusal

MIT_NOTICE = (
    "MDeck Suite placeholder payload. Design derived from MIT-licensed\n"
    "upstream cores: CalgonDD Custom-ID6-Apps (MIT, Copyright (c) 2026\n"
    "CalgonDD), iDriveDeck (MIT, Copyright (c) 2026 ID6 Apps\n"
    "contributors), OwlDrive dds-owldrive-mg1 (MIT, Copyright (c) 2026\n"
    "DDS Performance). No upstream binary, package archive, code or\n"
    "asset is included in this staged folder; payload.txt is a\n"
    "descriptor for the QNX build that does not exist yet.\n")

GPL_NOTICE = (
    "MDeckAirplay (connector 271): NOTICE ONLY -- NO PAYLOAD STAGED.\n"
    "The AirPlay receiver is a separate GPL-3.0 program (UxPlay-derived;\n"
    "CalgonDD third-party/AirPlay-receiver-source.zip). It is excluded\n"
    "from MDeck staging. If it ever ships, it ships as a separate\n"
    "program with its corresponding source, never linked into or\n"
    "bundled as an MDeck payload. This folder only reserves connector\n"
    "271 (manifest + DescFile) so the allocation stays collision-free.\n")

# kind: placeholder-mit | notice-only-gpl | excluded-polyform
EXCLUDED = (
    {"name": "NBT-AAD", "connector": None, "kind": "excluded-polyform",
     "licence": "PolyForm-Noncommercial-1.0.0",
     "staged": False,
     "note": "foreign via NBTApps, detection-only; never installed/updated/removed/renumbered/touched; HSFZ-only diagnostics, no second Android Auto path, no HUD/cluster sender"},
)

def policy_for(app):
    """Policy entry for one allocation app (installer.MergedApp).
    QA phase 4: a foreign app-shaped object previously got a
    placeholder-mit policy at any connector; only allocation apps
    have a policy."""
    real = BY_NAME.get(getattr(app, "name", None)) \
        if isinstance(getattr(app, "name", None), str) else None
    if real is None or app.connector != real.connector \
            or app.weight != real.weight:
        raise Refusal(f"no payload policy for {app!r}: not in the "
                      "260-273 allocation")
    if app.name == "MDeckAirplay":
        kind, licence = "notice-only-gpl", "GPL-3.0 (receiver, excluded)"
    elif app.name == "MDeckTune":
        kind, licence = "placeholder-mit", "MIT (vendor profile at identification)"
    elif app.name == "MDeckUpdates":
        kind, licence = "placeholder-mit", "MIT (ABSENT in canonical bundles; rehearsal placeholder only)"
    else:
        kind, licence = "placeholder-mit", "MIT"
    return {"name": app.name, "connector": app.connector,
            "weight": app.weight, "kind": kind, "licence": licence,
            "staged": True,
            "supersedes": list(app.supersedes)}

def payload_policy():
    """Full auditable policy: connectors 260-273 + excluded entries."""
    return [policy_for(a) for a in installer.APPS] + [dict(e) for e in EXCLUDED]

def _descriptor(app):
    worker = app.name.lower() + "-qnx"
    lines = [
        f"SYNTHETIC placeholder payload for {app.name} "
        f"(connector {app.connector}, weight {app.weight}).",
        f"Intended QNX artifacts (NOT built, NOT staged): "
        f"lib{app.name}.so plugin + {worker} worker.",
        "Derived from MIT allocation data only; no upstream binary, "
        "packages/*.zip, code or asset included.",
        f"Supersedes (retired to backup): {', '.join(app.supersedes)}.",
    ]
    # Phase 9 (the maintainer: build, don't go read-only): write sequences are
    # built+mock-tested in mdeck/writeops.py and staged with the
    # bundle (writeops-manifest.txt).  Tier is never car-proven here.
    _WRITE = {
        "MDeckLaunch": "Write: launch arm/disarm, parked confirm, "
                       "no arm while moving, disarm hand-back.",
        "MDeckCodes": "36-ECU scan (KAFAS 0x5D, HSFZ only) + write: "
                      "per-ECU fault clear (snapshot+confirm+"
                      "re-read, clear-all refused) and twin-DME "
                      "exhaust flap with auto hand-back.",
        "MDeckStrobe": "Write: MStrobe park+speed0 per step, STOP "
                       "per-output hand-back always.",
        "MDeckTools": "Write: sole accent owner, factory backup + "
                      "probation + auto-revert, parked iDrive restart.",
        "MDeckService": "Write: CBS service reset one item at a "
                        "time to BMW default, confirm + reset-took "
                        "re-read.",
        "MDeckSport": "Write: xDrive AWD/RWD switch, capability "
                      "read + confirm + park, read-back, AWD "
                      "restore hand-back.",
        "MDeckTune": "Write: tune slot, exactly one vendor profile "
                     "identified first, confirm -> send once -> "
                     "read-back, restore previous slot.",
        "MDeckUpdates": "ABSENT: 273 not in canonical bundles, "
                        "bundles unsigned, anti-downgrade unwired "
                        "(docs/signed-updates.md design only); "
                        "this folder is a rehearsal placeholder.",
    }
    if app.name in _WRITE:
        tier = (" Tier: ABSENT, not car-proven."
                if app.name == "MDeckUpdates" else
                " Tier: built+mock-tested, not car-proven.")
        lines.append(_WRITE[app.name] + tier)
    return ("\n".join(lines) + "\n").encode()

def payload_files(app):
    """{relpath: bytes} staged for one app, per policy. AirPlay gets
    the GPL notice and deliberately no payload.txt."""
    policy_for(app)  # Phase 6: foreign app-shaped objects got a
    # placeholder descriptor naming lib<Evil>.so; only allocation
    # apps have payload files (same rule policy_for already had).
    if app.name == "MDeckAirplay":
        return {"NOTICE-GPL.txt": GPL_NOTICE.encode()}
    return {"payload.txt": _descriptor(app),
            "NOTICE.txt": MIT_NOTICE.encode()}

def stage_payloads(plan):
    """(payloads, payload_meta) for installer.build_staging_tree:
    payloads = {app: {relpath: bytes}}, meta = policy entries for the
    staged apps only (embedded in staging-manifest.json and verified)."""
    payloads, meta = {}, []
    add = getattr(plan, "add", None)
    if not isinstance(add, (list, tuple)) or any(
            not isinstance(e, (tuple, list)) or len(e) != 2
            for e in add):
        raise Refusal("plan.add must be [(name, connector), ...]; "
                      "refusing payload staging")
    if len({n for n, _ in add}) != len(add):
        raise Refusal("plan adds an app twice; refusing payload staging")
    for name, connector in add:
        app = BY_NAME.get(name) if isinstance(name, str) else None
        if app is None or app.connector != connector:
            raise Refusal(f"plan app {name!r}/{connector} not in "
                          "allocation; refusing to stage payload")
        payloads[name] = payload_files(app)
        meta.append(policy_for(app))
    return payloads, meta

def validate_payload_meta(meta, staged_apps):
    """Problems list for embedded payload policy vs staged apps.
    Catches policy tampering in staging-manifest.json (the manifest is
    not self-hashed): flipping AirPlay to a staged GPL payload, adding
    a PolyForm/NBT-AAD entry, connector drift, unknown kinds."""
    problems = []
    if not isinstance(meta, list):
        return ["payload policy malformed: expected list"]
    if not isinstance(staged_apps, (list, tuple)):
        return ["payload policy malformed: staged apps not a list"]
    # Phase 6: unhashable staged name (list) crashed the set build.
    staged = {a.get("name") for a in staged_apps
              if isinstance(a, dict) and isinstance(a.get("name"), str)}
    seen = set()
    for e in meta:
        if not isinstance(e, dict) or not isinstance(e.get("name"), str):
            problems.append(f"payload policy entry {e!r} malformed")
            continue
        name = e["name"]
        if name in seen:
            problems.append(f"payload policy duplicate {name}")
        seen.add(name)
        app = BY_NAME.get(name)
        if app is None:
            problems.append(f"payload policy for unknown/excluded app "
                            f"{name!r} (NBT-AAD/foreign never staged)")
            continue
        want = policy_for(app)
        if set(e) != set(want):
            problems.append(f"{name}: payload policy keys "
                            f"{sorted(e)} != {sorted(want)} (tamper?)")
        for key in ("connector", "weight", "kind", "licence", "staged",
                    "supersedes"):
            if e.get(key) != want[key]:
                problems.append(
                    f"{name}: payload policy {key} {e.get(key)!r} != "
                    f"policy {want[key]!r} (tamper?)")
        if e.get("kind") not in ("placeholder-mit", "notice-only-gpl"):
            problems.append(f"{name}: payload kind {e.get('kind')!r} "
                            "not stageable (GPL/PolyForm payloads are "
                            "never staged)")
    for name in sorted(staged - seen):
        problems.append(f"{name}: staged without payload policy entry")
    for name in sorted(seen - staged):
        problems.append(f"{name}: payload policy but not staged")
    return problems
