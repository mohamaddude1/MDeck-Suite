"""F90 pre-LCI 36-ECU registry.

Source: ~/workspace/f90-nbt-ecu-reader/f90_pre_lci_ecus.json (ProTool scan
2026-12-12, all modules responding), with ONE correction applied here:
KAFAS 0x50 -> 0x5D (phase-1 docs/audit + owldrive-addendum; OwlDrive's
candidate list and the car's later 36/36 scan agree on 0x5D).
SGBD names are identifiers from that scan, not bundled BMW data files.
"""
from dataclasses import dataclass


def _short_repr(v):
    """Crash-proof repr for refusal text (Phase 19: formatting
    a huge-int mode/address raised the int-max-str-digits
    ValueError instead of the structured unknown-mode one, and
    a raising __repr__ escaped select())."""
    if isinstance(v, int) and not isinstance(v, bool) \
            and abs(v) >= 10**6:
        return "<huge int>"
    if isinstance(v, (str, bytes, bytearray)) and len(v) > 80:
        v = v[:77]
    try:
        r = repr(v)
    except Exception:
        return f"<{type(v).__name__} repr raised>"
    return r if len(r) <= 80 else r[:77] + "..."

@dataclass(frozen=True)
class Ecu:
    address: int
    name: str
    sgdb: str
    group: str
    primary: bool  # quick-scan member (17)

ECUS = (
    Ecu(0x12, 'Engine DME right', 'DME8FF_R', 'powertrain', True),
    Ecu(0x13, 'Engine DME left', 'DME8FF_L', 'powertrain', True),
    Ecu(0x18, 'Transmission (EGS)', 'GSZFB1', 'powertrain', True),
    Ecu(0x19, 'Transfer case', 'LMV_G11', 'powertrain', True),
    Ecu(0x0F, 'Rear differential', 'GSD_F90', 'powertrain', True),
    Ecu(0x5E, 'Gear selector', 'GWS_G11B', 'powertrain', False),
    Ecu(0x29, 'Stability control (DSC)', 'DSC_G11', 'chassis', True),
    Ecu(0x30, 'Electric steering (EPS)', 'EPS_G11', 'chassis', True),
    Ecu(0x76, 'Virtual dynamics (VDP)', 'VDP_G11', 'chassis', True),
    Ecu(0x10, 'Central gateway (ZGW)', 'ZGW_01', 'body', True),
    Ecu(0x40, 'Body domain controller (BDC)', 'BDC_G11', 'body', True),
    Ecu(0x01, 'Airbag (ACSM)', 'ACSM5', 'body', True),
    Ecu(0x60, 'Instrument cluster (KOMBI)', 'KOMB_G11', 'infotainment', True),
    Ecu(0x63, 'Head unit NBT EVO (HU_NBT2)', 'NBTEVO', 'infotainment', True),
    Ecu(0x61, 'Telematics / emergency caller (ATM)', 'ATM', 'infotainment', True),
    Ecu(0x67, 'iDrive controller', 'ZBE6', 'infotainment', False),
    Ecu(0x37, 'Amplifier', 'AMPTHB10', 'infotainment', False),
    Ecu(0x3F, 'Active Sound Design', 'ASD_10', 'infotainment', False),
    Ecu(0x5D, 'KAFAS camera', 'KAFASG11', 'driver_assist', True),  # CORRECTED 0x50->0x5D (docs/f90-ecu-registry.json corrected_from; upstream reader JSON is the 0x50 source)
    Ecu(0x22, 'Driver assistance (SAS)', 'SAS_G11', 'driver_assist', True),
    Ecu(0x21, 'Active cruise radar (FRR)', 'FRR_G11', 'driver_assist', True),
    Ecu(0x06, 'Surround camera (ICAM)', 'ICAM2', 'driver_assist', False),
    Ecu(0x20, 'Radar front right', 'SRR01_VR', 'driver_assist', False),
    Ecu(0x28, 'Radar front left', 'SRR01_VL', 'driver_assist', False),
    Ecu(0x08, 'Radar rear right', 'SRR01_HR', 'driver_assist', False),
    Ecu(0x2A, 'Radar rear left', 'SRR01_HL', 'driver_assist', False),
    Ecu(0x2C, 'Ultrasonic / PDC (USS)', 'USS_G11', 'driver_assist', False),
    Ecu(0x43, 'Light electronics left', 'FLM01_L', 'body', False),
    Ecu(0x44, 'Light electronics right', 'FLM01_R', 'body', False),
    Ecu(0x78, 'Climate control (IHKA)', 'IHKA_G11', 'comfort', False),
    Ecu(0x6D, 'Seat driver', 'FAS_G11', 'comfort', False),
    Ecu(0x6E, 'Seat passenger', 'BFS_G11', 'comfort', False),
    Ecu(0x53, 'Seat pneumatic front left', 'SPNM_VL', 'comfort', False),
    Ecu(0x59, 'Seat pneumatic front right', 'SPNM_VR', 'comfort', False),
    Ecu(0x56, 'Sunroof (FZD)', 'FZD_G11', 'comfort', False),
    Ecu(0x0D, 'Tailgate / trunk (HKFM)', 'HKFM_G11', 'comfort', False),
)
BY_ADDR = {e.address: e for e in ECUS}
GROUPS = tuple(sorted({e.group for e in ECUS}))
assert len(ECUS) == 36 and len(BY_ADDR) == 36
assert BY_ADDR[0x5D].sgdb == "KAFASG11" and 0x50 not in BY_ADDR
assert BY_ADDR[0x12].sgdb == "DME8FF_R" and BY_ADDR[0x13].sgdb == "DME8FF_L"

def select(mode="full", group=None, address=None, previous=None):
    """Selective scan sets (DreckSoft issue-#34 point, adopted phase 1)."""
    if not isinstance(mode, str):
        raise ValueError(f"unknown scan mode {_short_repr(mode)}")
    if mode == "full":
        return list(ECUS)
    if mode == "quick":
        return [e for e in ECUS if e.primary]
    if mode == "group":
        if not isinstance(group, str) or group not in GROUPS:
            raise ValueError(f"unknown group {_short_repr(group)}; "
                             f"known: {GROUPS}")
        return [e for e in ECUS if e.group == group]
    if mode == "single":
        if isinstance(address, bool) or not isinstance(address, int) \
                or address not in BY_ADDR:
            raise ValueError(
                f"address {_short_repr(address)} not in F90 registry")
        return [BY_ADDR[address]]
    if mode == "faulty":
        if isinstance(previous, (str, bytes, bytearray, dict)) \
                or previous is None:
            raise ValueError("previous results must be EcuResult-like")
        # Phase 19: a non-iterable / raising-generator previous
        # or a result whose status/address property raises
        # escaped as TypeError/RuntimeError; select() validation
        # is structured ValueError before any lease is taken.
        try:
            previous = list(previous)
        except Exception as e:
            raise ValueError(
                "previous results must be EcuResult-like "
                f"(iteration raised {type(e).__name__})") from None
        if not previous:
            raise ValueError("faulty-only re-scan needs previous results")
        out, seen = [], set()
        for r in previous:
            try:
                status = getattr(r, "status", None)
                address = getattr(r, "address", None)
            except Exception:
                raise ValueError(
                    "previous result malformed (status/address "
                    "raised)") from None
            if status is None or address is None:
                raise ValueError(
                    f"previous result {_short_repr(r)} malformed")
            if status in ("faults", "no-answer", "refused"):
                # Phase 6: validate BEFORE the seen-set lookup -- an
                # unhashable address (list) crashed with TypeError.
                if isinstance(address, bool) \
                        or not isinstance(address, int) \
                        or address not in BY_ADDR:
                    raise ValueError(
                        "previous result address "
                        f"{_short_repr(address)} not in F90 registry")
                if address not in seen:
                    seen.add(address)
                    out.append(BY_ADDR[address])
        return out
    raise ValueError(f"unknown scan mode {_short_repr(mode)}")
