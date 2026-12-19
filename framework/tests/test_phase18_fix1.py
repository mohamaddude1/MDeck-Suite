"""Phase 18 FIX1: D18-04 CMake nm refuse parity + D18-05
needle-header provenance verification (already corrected
by Team 3, pinned here).  PC only."""
import pathlib
import unittest

from mdeck import native_readiness as nr

ROOT = pathlib.Path(__file__).resolve().parents[2]
CMAKE = ROOT / "framework" / "native" / "CMakeLists.txt"
READINESS = ROOT / "framework" / "mdeck" / "native_readiness.py"


class Phase18Fix1Native(unittest.TestCase):
    def test_d18_04_cmake_nm_missing_refuses(self):
        text = CMAKE.read_text()
        # Refusal, not the old WARNING/skip success path.
        self.assertIn("REFUSED: nm not found", text)
        self.assertIn("message(FATAL_ERROR", text)
        self.assertNotIn("nm gate SKIPPED", text)
        # Both modes named: host nm + QNX arm nm (stub).
        self.assertIn("arm-unknown-nto-qnx6.5.0eabi-nm", text)
        self.assertIn("Makefile nm-gate parity", text)
        # Readiness needle pins the refusal (23 CMake gates,
        # all present) so the audit catches a regression to
        # the skip, as the Makefile nm-absent needle does.
        self.assertEqual(len(nr.CMAKE_GATES), 23)  # +5 Phase 19
        self.assertEqual(len(nr.MAKEFILE_GATES), 28)  # +4 Phase 19
        audit = nr.audit_native()
        gates = audit["makefile_gates"] + audit["cmake_gates"]
        self.assertTrue(all(g["present"] for g in gates),
                        [g for g in gates if not g["present"]])
        self.assertIn(
            "nm-absent refusal, not silent (Phase 18 D18-04)",
            [g["gate"] for g in audit["cmake_gates"]])

    def test_d18_05_needle_header_provenance_honest(self):
        text = READINESS.read_text()
        # Team 3 already corrected the header; pin it so the
        # false "each was cited from upstream" claim cannot
        # return.  MDeck-added gates stay labelled ours.
        self.assertNotIn(
            "Each was cited from an upstream build script",
            text)
        self.assertIn("Provenance is", text)
        self.assertIn("mixed and labelled per gate", text)
        self.assertIn("MDeck-added safety", text)
        self.assertIn("never", text)


if __name__ == "__main__":
    unittest.main()
