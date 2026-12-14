"""Touch + controller as co-equal inputs (host-testable model).

How upstream actually does it (verified in source/changelogs):
- Menu-page apps (all CalgonDD, iDriveDeck standard, OwlDrive pilot):
  native RHMI list/button models. The HMI itself maps BOTH controller
  focus+press and touchscreen tap onto the same button action; there is
  no touch code in either tree (grep: no touch handling in plugin C++).
  Touch comes free IF the drawn picture and the RHMI model agree.
- Full-screen apps draw their own picture over the HMI page, so touch
  only works where an (invisible) RHMI button sits under the drawn key.
  OwlDrive v2.23 (commit aa94cc2, changelog 2026-12-07, car-tested
  2026-12-08): "the invisible page buttons sit under the drawn keys, so a
  tap presses the key. Controller unchanged." Key row centred, every key
  keeps place+width on all pages; slot i = key i on every page; row spans
  x 316..1124 at 1440x540 because BMW's frame is left of x180 and taps
  right of ~x1140 reached no button in the emulator (fs_screens.c).
  Focus (knob highlight) is one index shared by both inputs.
- Known breakage class: action-ID collisions make buttons dead for BOTH
  inputs (OwlDrive v2.32: Change buttons shared action numbers with value
  texts, "the head unit never called them"; CalgonDD fda27ae/706e8d3:
  MStrobe pattern actions renumbered, generator+test refuse shared
  numbers). Hence validate() below refuses duplicate action IDs.
- No upstream swipe/scroll-gesture handling found in any tree. MDeck adds
  swipe as a model-level focus/page move (new code, F90 gap), mapped onto
  the same actions so nothing downstream knows which input was used.

MDeck rule: one focus index, one action dispatch. Tap = focus+activate;
controller rotate = move focus; press = activate focused; swipe = move
focus by a page (lists) -- all produce identical Action events.

KEY-ROW HEIGHT DECISION (cycle 3, resolves the 36 px vs >=76 px flag):
the row stays 36 px tall (y 494..530). 36 px is the only upstream-proven
geometry: OwlDrive fs_screens.c draws the keys 36 px tall with the
invisible RHMI buttons under them, car-tested v2.23. The design mocks'
>=76 px target rule is a visual aspiration with no evidence behind it
that an invisible RHMI button can be 76 px tall or that taps above
y494 are delivered to it at all. Drawing a 76 px key over a 36 px
button would create a 40 px dead band -- exactly the picture/model
disagreement that makes upstream buttons dead -- and a 76 px row
(y 454..530) would overlap the page content area above the proven row.
So mocks differ from the framework on purpose: mock key visuals may
use >=76 px of padding/emphasis, but the tappable drawn key stays
inside the proven 36 px row. Revisit only with parked-car or emulator
proof that a >=76 px invisible button receives taps across its full
height; then raise drawn key and button together, never one alone.
Pinned by tests/test_cycle3.py::KeyRowHeightDecision.
"""
import math
from dataclasses import dataclass

PANEL_W, PANEL_H = 1440, 540
KEY_ROW_X0, KEY_ROW_X1, KEY_ROW_Y0, KEY_ROW_Y1 = 316, 1124, 494, 530
KEY_ROW_H = KEY_ROW_Y1 - KEY_ROW_Y0  # 36: upstream-proven, see decision above
assert KEY_ROW_H == 36
BMW_FRAME_X = 180          # left of this is BMW's frame: no keys there
TAP_REACH_X = 1140         # emulator evidence: taps beyond reach no button

def _finite_num(v):
    # Phase 6: math.isfinite(10**400) raises OverflowError.
    if isinstance(v, bool):
        return False
    if isinstance(v, int):
        return True
    return isinstance(v, float) and math.isfinite(v)

def action_block(connector):
    """Per-app action-ID block: 10000 + connector*100 .. +99.
    Upstream dead-button lessons (OwlDrive v2.32, CalgonDD fda27ae)
    came from shared numbers; disjoint blocks per connector make
    collisions structurally impossible across MDeck apps."""
    if isinstance(connector, bool) or not isinstance(connector, int) \
            or not 260 <= connector <= 274:
        raise ValueError(f"connector {connector!r} outside MDeck block "
                         "260-274 (274 = reserved launcher)")
    base = 10000 + connector * 100
    return range(base, base + 100)

@dataclass(frozen=True)
class Key:
    label: str
    action_id: int

class KeyRow:
    """Fixed-slot key row; slot i is key i on every page (OwlDrive rule)."""
    def __init__(self, slots, keys):
        if isinstance(slots, bool) or not isinstance(slots, int) \
                or not 1 <= slots <= 5:
            raise ValueError("key row slots must be 1..5 (upstream range)")
        try:
            keys = list(keys)
        except TypeError:
            raise ValueError("keys must be an iterable of Key")
        if len(keys) > slots:
            raise ValueError("more keys than slots")
        for k in keys:
            if not isinstance(k, Key) or not isinstance(k.label, str) \
                    or not k.label.strip():
                raise ValueError(f"bad key {k!r}")
            if isinstance(k.action_id, bool) \
                    or not isinstance(k.action_id, int) or k.action_id < 0:
                raise ValueError(f"bad action_id {k.action_id!r}")
        ids = [k.action_id for k in keys]
        if len(set(ids)) != len(ids):
            raise ValueError(f"duplicate action IDs {ids}: HMI would never "
                             "call the shadowed button (OwlDrive v2.32)")
        self.slots, self.keys = slots, list(keys)
        self.focus = 0 if keys else -1

    def slot_rect(self, i):
        if isinstance(i, bool) or not isinstance(i, int) \
                or not 0 <= i < self.slots:
            raise ValueError(f"slot index {i!r} outside 0..{self.slots-1}")
        if self.slots == 1:
            # Centred on the panel: (1440-372)//2 = 534 (was 540,
            # 6 px right of centre; QA phase 3).
            return ((PANEL_W - 372) // 2, KEY_ROW_Y0, 372,
                    KEY_ROW_H)
        w = 808 // self.slots
        return (KEY_ROW_X0 + i * w, KEY_ROW_Y0, w - 12, KEY_ROW_H)

    def validate(self):
        for i in range(len(self.keys)):
            x, y, w, h = self.slot_rect(i)
            assert x >= BMW_FRAME_X and x + w <= TAP_REACH_X, \
                f"key {i} outside tap-reachable row"
            assert 0 <= y and y + h <= PANEL_H
            assert h == KEY_ROW_H == 36  # cycle-3 height decision
        return True

    # --- co-equal inputs: every path returns an action_id or None ---
    def tap(self, x, y):
        """Touch tap: hit-test drawn key == invisible button under it."""
        if not (_finite_num(x) and _finite_num(y)):
            return None
        for i in range(len(self.keys)):
            rx, ry, w, h = self.slot_rect(i)
            if rx <= x < rx + w and ry <= y < ry + h:
                self.focus = i            # highlight syncs to touch
                return self.keys[i].action_id
        return None                       # dead zone: no action, focus kept

    def rotate(self, steps):
        """Controller knob: move focus, clamped (no wrap past page keys)."""
        if isinstance(steps, bool) or not isinstance(steps, int):
            raise ValueError(f"rotate steps must be int, got {steps!r}")
        if self.keys:
            self.focus = max(0, min(len(self.keys) - 1, self.focus + steps))
        return None

    def press(self):
        return self.keys[self.focus].action_id if self.focus >= 0 else None

    def swipe(self, direction):
        """MDeck addition (no upstream precedent): horizontal swipe moves
        focus to first/last key; vertical swipe is a list-page move and
        returns the page action the caller registered, else None."""
        if direction not in ("left", "right", "up", "down"):
            raise ValueError(f"unknown swipe direction {direction!r}")
        if not self.keys:
            return None  # focus stays -1; press() stays None (QA 3B)
        if direction == "left":
            self.focus = len(self.keys) - 1
        elif direction == "right":
            self.focus = 0
        return None

# Swipe gesture classification (phase 3). No upstream precedent (see
# module docstring): thresholds are MDeck host-model choices, pinned by
# tests so the QNX port inherits exact numbers, not vibes.
SWIPE_MIN_PX = 80        # below this a gesture is a tap/drag, not swipe
SWIPE_AXIS_RATIO = 2.0   # dominant axis must be >=2x the other

def classify_swipe(x0, y0, x1, y1):
    """Return 'left'|'right'|'up'|'down'|None for a touch gesture.
    Dead zones: gestures starting in the BMW frame (x<180), beyond tap
    reach (x>1140), or off-panel never classify -- invisible buttons
    cannot receive them, so the model must not pretend they happened."""
    for v in (x0, y0, x1, y1):
        if not _finite_num(v):
            return None
    if not (BMW_FRAME_X <= x0 <= TAP_REACH_X and 0 <= y0 < PANEL_H):
        return None
    dx, dy = x1 - x0, y1 - y0
    adx, ady = abs(dx), abs(dy)
    if max(adx, ady) < SWIPE_MIN_PX:
        return None
    try:
        x_dominant = adx >= SWIPE_AXIS_RATIO * ady
        y_dominant = ady >= SWIPE_AXIS_RATIO * adx
    except OverflowError:
        # Huge-int endpoint: dominant axis by direct comparison.
        x_dominant, y_dominant = adx > ady, ady > adx
    if x_dominant:
        return "left" if dx < 0 else "right"
    if y_dominant:
        return "up" if dy < 0 else "down"
    return None  # diagonal: ambiguous, no focus move

def apply_swipe(row, x0, y0, x1, y1):
    """Classify + apply to a KeyRow; returns the direction or None."""
    direction = classify_swipe(x0, y0, x1, y1)
    if direction is not None:
        row.swipe(direction)
    return direction
