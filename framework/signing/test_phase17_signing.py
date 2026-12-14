"""Phase 17 Team 1 signing regressions: RA16A-01 pin-slot
parser residual forms (called-function/decorator/descriptor/
metaclass/IIFE bodies, dynamic import spellings, mutable
slot literals).  Source is parsed, never executed; no real
key, bundles untouched."""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mdeck_sign as sign  # noqa: E402

BASE = ("PINNED_PUBKEYS_HEX = ()\n"
        "REVOKED_KEY_IDS = frozenset()\n")
HEX = "a" * 64


class TestRa16a01PinParser(unittest.TestCase):
    def slots(self, text):
        with tempfile.TemporaryDirectory() as td:
            fake = Path(td) / "installer.py"
            fake.write_text(text)
            return sign._installer_pin_slots(fake)

    def test_called_body_forms_refuse(self):
        # Every RA16A-01 audited shape: the body executes at
        # import, so the primitive inside it must refuse.
        for extra in (
                "import sys\n"
                "def f():\n"
                "    setattr(sys.modules[__name__],\n"
                "            'PINNED_PUBKEYS_HEX', ('aa',))\n"
                "f()\n",
                "def deco(fn):\n"
                "    setattr(fn, 'PINNED_PUBKEYS_HEX', ())\n"
                "    return fn\n"
                "@deco\n"
                "def g():\n    pass\n",
                "class D:\n"
                "    def __set_name__(self, owner, name):\n"
                "        setattr(owner, 'REVOKED_KEY_IDS',\n"
                "                frozenset())\n"
                "class C:\n"
                "    d = D()\n",
                "class M(type):\n"
                "    def __init__(cls, *a):\n"
                "        setattr(cls, 'PINNED_PUBKEYS_HEX',\n"
                "                ())\n"
                "class C(metaclass=M):\n    pass\n",
                "def f():\n"
                "    exec('PINNED_PUBKEYS_HEX=()', globals())\n"
                "f()\n",
                "(lambda: exec(\n"
                "    'global PINNED_PUBKEYS_HEX; '\n"
                "    'PINNED_PUBKEYS_HEX=()'))()\n",
                # Primitives in a never-called body also
                # refuse: a static parser cannot prove a body
                # is unreachable at import.
                "def f():\n    exec('x=1')\n",
                "def f():\n    return eval('1')\n",
                "def f():\n    return globals()\n",
                "_f = lambda: __import__('os')\n",
                "class C:\n"
                "    def m(self):\n"
                "        self.__dict__['x'] = 1\n",
                "def f(m):\n"
                "    m.PINNED_PUBKEYS_HEX = ()\n",
                "def f(d):\n"
                "    d['REVOKED_KEY_IDS'] = frozenset()\n",
                "def f():\n"
                "    import importlib\n"
                "    return importlib\n",
                "def f():\n"
                "    from builtins import exec\n"
                "    return exec\n",
                "_x = getattr(_m, 'exec')\n",
                "def f():\n"
                "    return getattr(_m, 'setattr')\n",
                ):
            with self.subTest(extra=extra):
                with self.assertRaises(ValueError):
                    self.slots(BASE + extra)

    def test_dynamic_import_spellings_refuse(self):
        for extra in (
                "__import__('builtins').exec('x=1')\n",
                "getattr(__import__('builtins'), 'exec')\n"
                "    ('x=1')\n",
                "import importlib\n"
                "importlib.import_module('builtins')\n"
                "    .exec('x=1')\n",
                "import builtins\n_x = builtins\n",
                "_x = getattr(_m, 'PINNED_PUBKEYS_HEX')\n",
                "_x = importlib\n",
                "import ctypes\n",
                "def f():\n    import gc\n    return gc\n",
                "_x = _frame.f_globals\n",
                "_x = object.__setattr__\n",
                ):
            with self.subTest(extra=extra):
                with self.assertRaises(ValueError):
                    self.slots(BASE + extra)

    def test_mutable_slot_literals_refuse(self):
        for text in (
                "PINNED_PUBKEYS_HEX = []\n"
                "REVOKED_KEY_IDS = frozenset()\n"
                "PINNED_PUBKEYS_HEX.append('%s')\n" % HEX,
                "PINNED_PUBKEYS_HEX = []\n"
                "REVOKED_KEY_IDS = frozenset()\n"
                "_alias = PINNED_PUBKEYS_HEX\n"
                "_alias.append('%s')\n" % HEX,
                "PINNED_PUBKEYS_HEX = ['%s']\n"
                "REVOKED_KEY_IDS = frozenset()\n" % HEX,
                "PINNED_PUBKEYS_HEX = {'%s'}\n"
                "REVOKED_KEY_IDS = frozenset()\n" % HEX,
                "PINNED_PUBKEYS_HEX = frozenset()\n"
                "REVOKED_KEY_IDS = frozenset()\n",
                "PINNED_PUBKEYS_HEX = ()\n"
                "REVOKED_KEY_IDS = set()\n"
                "REVOKED_KEY_IDS.add('a' * 16)\n",
                "PINNED_PUBKEYS_HEX = ()\n"
                "REVOKED_KEY_IDS = set()\n",
                "PINNED_PUBKEYS_HEX = ()\n"
                "REVOKED_KEY_IDS = []\n",
                "PINNED_PUBKEYS_HEX = ()\n"
                "REVOKED_KEY_IDS = ()\n",
                "PINNED_PUBKEYS_HEX = ()\n"
                "REVOKED_KEY_IDS = frozenset([])\n",
                # Slot mutation access in executed scope,
                # even on the immutable literals.
                BASE + "PINNED_PUBKEYS_HEX.append('x')\n",
                BASE + "REVOKED_KEY_IDS.add('x')\n",
                BASE + "PINNED_PUBKEYS_HEX[0] = 'x'\n",
                BASE + "del REVOKED_KEY_IDS[0]\n",
                ):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    self.slots(text)

    def test_exact_literals_and_real_installer_allow(self):
        self.assertEqual(
            self.slots(
                "PINNED_PUBKEYS_HEX = ('%s',)\n"
                "REVOKED_KEY_IDS = frozenset({'%s'})\n"
                % (HEX, "b" * 16)),
            ((HEX,), frozenset({"b" * 16})))
        self.assertEqual(
            self.slots(
                "PINNED_PUBKEYS_HEX = ()\n"
                "REVOKED_KEY_IDS = frozenset(('%s',))\n"
                % ("b" * 16)),
            ((), frozenset({"b" * 16})))
        # Phase 17 FIX1 RA16A-01 residual: getattr now
        # refuses in EVERY scope (the real installer uses
        # explicit os.O_NONBLOCK/O_NOFOLLOW access and
        # contains no getattr), so even the old os-flag
        # lookup shape refuses beside the sign tool.
        with self.assertRaises(ValueError):
            self.slots(
                BASE
                + "import os\n"
                "def f(flag):\n"
                "    return getattr(os, flag, 0)\n")
        self.assertEqual(sign._installer_pin_slots(),
                         ((), frozenset()))

    def test_computed_getattr_aliasing_refuses(self):
        # The Team 1 disclosed residual, now closed:
        # computed-name getattr aliasing in a called body,
        # plus attrgetter/__getattribute__ spellings.
        for extra in (
                "import sys\n"
                "def f():\n"
                "    m = sys.modules[__name__]\n"
                "    getattr(m, 'set' + 'attr')(\n"
                "        m, 'PINNED_PUBKEYS_HEX', ('aa',))\n"
                "f()\n",
                "def f(m, name):\n"
                "    return getattr(m, name)\n",
                "from operator import attrgetter\n"
                "def f(m):\n"
                "    return attrgetter('set' + 'attr')(m)\n",
                "import operator\n"
                "def f(m):\n"
                "    return operator.attrgetter('x')(m)\n",
                "def f(m):\n"
                "    return m.__getattribute__('x')\n",
                ):
            with self.subTest(text=extra):
                with self.assertRaises(ValueError):
                    self.slots(BASE + extra)


if __name__ == "__main__":
    unittest.main()
