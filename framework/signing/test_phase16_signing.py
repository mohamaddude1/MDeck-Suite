"""Phase 16 Team 1 signing regressions: RA15A-02 / R-L2
pin-slot parser rebind forms (walrus, exec/eval/globals,
import bindings, class-body global, for/with/except/match
targets, attribute/subscript/setattr stores).  Source is
parsed, never executed; no real key, bundles untouched."""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mdeck_sign as sign  # noqa: E402

BASE = ("PINNED_PUBKEYS_HEX = ()\n"
        "REVOKED_KEY_IDS = frozenset()\n")


class TestPinParserRebindForms(unittest.TestCase):
    def slots(self, extra):
        with tempfile.TemporaryDirectory() as td:
            fake = Path(td) / "installer.py"
            fake.write_text(BASE + extra)
            return sign._installer_pin_slots(fake)

    def test_rebind_forms_refuse(self):
        for extra in (
                # RA15A-02 audited forms.
                "_x = (PINNED_PUBKEYS_HEX := ('aa',))\n",
                "exec(\"PINNED_PUBKEYS_HEX=('aa',)\")\n",
                "globals()['PINNED_PUBKEYS_HEX'] = ('aa',)\n",
                # exec-family equivalents in executed scope.
                "eval('1')\n",
                "_d = locals()\n",
                "_d = vars()\n",
                "_b = __builtins__\n",
                "import builtins\nbuiltins.exec('x=1')\n",
                "class C:\n    exec('x=1')\n",
                # R-L2 audited forms.
                "from x import y as PINNED_PUBKEYS_HEX\n",
                "from x import PINNED_PUBKEYS_HEX\n",
                "import x as REVOKED_KEY_IDS\n",
                "import PINNED_PUBKEYS_HEX\n",
                "from x import *\n",
                "class C:\n"
                "    global PINNED_PUBKEYS_HEX\n"
                "    PINNED_PUBKEYS_HEX = ('aa',)\n",
                "def f():\n"
                "    global PINNED_PUBKEYS_HEX\n"
                "    PINNED_PUBKEYS_HEX = ()\n",
                "for PINNED_PUBKEYS_HEX in [()]:\n"
                "    pass\n",
                "for (PINNED_PUBKEYS_HEX,) in [((),)]:\n"
                "    pass\n",
                # Other module-level binding forms.
                "with open('x') as PINNED_PUBKEYS_HEX:\n"
                "    pass\n",
                "try:\n    pass\n"
                "except Exception as PINNED_PUBKEYS_HEX:\n"
                "    pass\n",
                "def PINNED_PUBKEYS_HEX():\n    pass\n",
                "class REVOKED_KEY_IDS:\n    pass\n",
                "match 1:\n"
                "    case PINNED_PUBKEYS_HEX:\n"
                "        pass\n",
                "_m.PINNED_PUBKEYS_HEX = ()\n",
                "_d['REVOKED_KEY_IDS'] = frozenset()\n",
                "setattr(_m, 'PINNED_PUBKEYS_HEX', ())\n",
                "delattr(_m, 'REVOKED_KEY_IDS')\n",
                # Walrus in executed sub-scopes.
                "if (PINNED_PUBKEYS_HEX := ()):\n"
                "    pass\n",
                "_y = [(PINNED_PUBKEYS_HEX := ())"
                " for _ in (1,)]\n",
                "def f(x=(PINNED_PUBKEYS_HEX := ())):\n"
                "    pass\n",
                "_f = lambda x=(REVOKED_KEY_IDS :="
                " frozenset()): x\n",
                ):
            with self.subTest(extra=extra):
                with self.assertRaises(ValueError):
                    self.slots(extra)

    def test_non_rebinding_forms_allow(self):
        # Class/comprehension/function locals named like a
        # slot do not rebind the module slot.  (Phase 17
        # RA16A-01: exec inside a body no longer allows --
        # a called body executes at import; see
        # test_phase17_signing.py.)
        for extra in (
                "",
                "class C:\n"
                "    PINNED_PUBKEYS_HEX = (1,)\n",
                "[0 for PINNED_PUBKEYS_HEX in (1,)]\n",
                "def f():\n"
                "    PINNED_PUBKEYS_HEX = (1,)\n"
                "    return PINNED_PUBKEYS_HEX\n",
                "_f = lambda PINNED_PUBKEYS_HEX=():"
                " PINNED_PUBKEYS_HEX\n",
                "import re\n_R = re.compile('x')\n",
                "_x = PINNED_PUBKEYS_HEX\n",
                "_d = {'PINNED_PUBKEYS_HEX': ()}\n",
                ):
            with self.subTest(extra=extra):
                self.assertEqual(self.slots(extra),
                                 ((), frozenset()))

    def test_real_installer_slots_still_parse(self):
        self.assertEqual(sign._installer_pin_slots(),
                         ((), frozenset()))


if __name__ == "__main__":
    unittest.main()
