import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from mdeck import input as inp
from mdeck.input import Key, KeyRow

def row(n=5, slots=5):
    base = list(inp.action_block(264))
    return KeyRow(slots, [Key(f"K{i}", base[i]) for i in range(n)])

class Geometry(unittest.TestCase):
    def test_all_slot_counts_inside_tap_row_no_overlap(self):
        for slots in range(1, 6):
            r = row(slots, slots)
            self.assertTrue(r.validate())
            rects = [r.slot_rect(i) for i in range(slots)]
            for x, y, w, h in rects:
                self.assertGreaterEqual(x, 316 if slots > 1 else inp.BMW_FRAME_X)
                self.assertLessEqual(x + w, 1124 if slots > 1 else inp.TAP_REACH_X)
                self.assertEqual((y, y + h), (494, 530))
                self.assertGreater(w, 0)
            for a, b in zip(rects, rects[1:]):
                self.assertLess(a[0] + a[2], b[0])   # gap = dead zone
    def test_slot_rect_guard(self):
        r = row()
        for bad in (-1, 5, 1.5, "0", True, None):
            with self.assertRaises(ValueError):
                r.slot_rect(bad)
    def test_tap_boundaries_and_gaps(self):
        r = row()
        x, y, w, h = r.slot_rect(0)
        self.assertEqual(r.tap(x, y), r.keys[0].action_id)       # top-left in
        self.assertEqual(r.tap(x + w - 1, y + h - 1), r.keys[0].action_id)
        self.assertIsNone(r.tap(x + w, y + 5))                   # gap dead
        self.assertIsNone(r.tap(315, 500))                       # left of row
        self.assertIsNone(r.tap(1124, 500))                      # row end/gap
        self.assertIsNone(r.tap(700, 493)); self.assertIsNone(r.tap(700, 530))
        self.assertIsNone(r.tap(100, 500))                       # BMW frame
        self.assertIsNone(r.tap(1200, 500))                      # beyond reach
        self.assertIsNone(r.tap(float("nan"), 500))
        self.assertIsNone(r.tap("700", 500))

class FocusSync(unittest.TestCase):
    def test_tap_syncs_focus_then_controller_continues(self):
        r = row()
        x, y, w, h = r.slot_rect(3)
        self.assertEqual(r.tap(x + 5, y + 5), r.keys[3].action_id)
        self.assertEqual(r.focus, 3)                 # highlight synced
        r.rotate(-1); self.assertEqual(r.press(), r.keys[2].action_id)
        r.rotate(99); self.assertEqual(r.focus, 4)   # clamped
        self.assertIsNone(r.tap(10, 10))             # dead tap keeps focus
        self.assertEqual(r.focus, 4)
    def test_swipe_then_tap_then_press_consistent(self):
        r = row()
        self.assertEqual(inp.apply_swipe(r, 900, 300, 700, 310), "left")
        self.assertEqual(r.focus, 4)
        x, y, w, h = r.slot_rect(1)
        r.tap(x + 2, y + 2); self.assertEqual(r.focus, 1)
        self.assertEqual(inp.apply_swipe(r, 400, 300, 650, 300), "right")
        self.assertEqual((r.focus, r.press()), (0, r.keys[0].action_id))

class SwipeThresholds(unittest.TestCase):
    def test_threshold_and_axis_ratio(self):
        c = inp.classify_swipe
        self.assertIsNone(c(700, 300, 700 - 79, 300))     # below 80 px
        self.assertEqual(c(700, 300, 700 - 80, 300), "left")
        self.assertEqual(c(700, 300, 780, 300), "right")
        self.assertEqual(c(700, 400, 700, 300), "up")
        self.assertEqual(c(700, 200, 700, 300), "down")
        self.assertIsNone(c(700, 300, 600, 380))          # diagonal
        self.assertEqual(c(700, 300, 540, 380), "left")   # exactly 2:1
        self.assertIsNone(c(700, 300, 700, 300))          # tap, not swipe
    def test_dead_zone_starts_never_classify(self):
        c = inp.classify_swipe
        self.assertIsNone(c(100, 300, 400, 300))    # BMW frame start
        self.assertIsNone(c(1200, 300, 900, 300))   # beyond tap reach
        self.assertIsNone(c(700, -5, 900, -5))      # off panel
        self.assertIsNone(c(700, 540, 900, 540))
        self.assertIsNone(c(float("inf"), 300, 900, 300))
        self.assertIsNone(c(700, 300, None, 300))
    def test_vertical_swipe_no_focus_change(self):
        r = row(); r.focus = 2
        self.assertEqual(inp.apply_swipe(r, 700, 400, 700, 250), "up")
        self.assertEqual(r.focus, 2)   # list-page move is caller's action

class ActionIds(unittest.TestCase):
    def test_duplicate_ids_refused_everywhere(self):
        with self.assertRaises(ValueError):
            KeyRow(3, [Key("A", 100), Key("B", 100)])
        # same label, different ids is fine; duplicate across apps impossible
        blocks = [set(inp.action_block(c)) for c in range(260, 275)]
        for i, a in enumerate(blocks):
            for b in blocks[i + 1:]:
                self.assertFalse(a & b)
        r = KeyRow(2, [Key("Same", 1), Key("Same", 2)])
        self.assertEqual(r.press(), 1)
    def test_bad_keys_refused(self):
        for keys in ([Key("", 1)], [Key("A", -1)], [Key("A", True)],
                     [Key("A", 1.5)], [("A", 1)], [Key(None, 1)]):
            with self.assertRaises(ValueError):
                KeyRow(2, keys)

if __name__ == "__main__":
    unittest.main()
