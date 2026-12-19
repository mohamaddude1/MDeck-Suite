"""Phase 6 native: C edge cases under ASan+UBSan (NULL guards,
INT_MIN serialize, INT_MAX healthy saturate, LLONG savediag,
buffer caps) + parity vector count. Host compiler only; QNX
compilation remains impossible here and is never claimed."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parents[1]
NATIVE = FW / "native"

EDGE_C = r"""
#include <stdio.h>
#include <string.h>
#include <limits.h>
#include "mdeck_logic.h"
int main(void) {
    mdeck_accent_guard g;
    char out[64];
    /* NULL guards: refuse, never crash */
    mdeck_balance_config_default(NULL);
    mdeck_balance_monitor_init(NULL, NULL);
    mdeck_balance_evaluate(NULL, NULL, NULL, 0, NULL);
    mdeck_voltage_config_default(NULL);
    mdeck_voltage_guard_init(NULL, NULL);
    if (mdeck_accent_guard_init(NULL, 0, 0, 1) != 0) return 1;
    if (mdeck_accent_apply(NULL, 1) != 0) return 2;
    if (mdeck_accent_on_start(NULL) != 0) return 3;
    if (mdeck_accent_on_healthy(NULL, 60000) != 0) return 4;
    mdeck_accent_restore(NULL);
    if (mdeck_accent_serialize(NULL, out, sizeof(out)) != -1) return 5;
    mdeck_accent_parse("pending=3 healthy=0", NULL);
    if (mdeck_plan_savediag(1e9, 0, NULL, 0, NULL) != -1) return 6;
    /* INT_MIN serialize: -INT_MIN was signed-overflow UB */
    g.pending = INT_MIN; g.healthy = INT_MIN; g.armed = 1;
    if (mdeck_accent_serialize(&g, out, sizeof(out)) < 0) return 7;
    if (strstr(out, "-2147483648") == NULL) return 8;
    /* INT_MAX healthy: += 1 was signed-overflow UB */
    g.pending = 0; g.healthy = INT_MAX; g.armed = 1;
    if (mdeck_accent_on_healthy(&g, 60000) != 1) return 9;
    /* LLONG savediag: Phase 12 sanity bound existing > 64
       refuses (-1) instead of planning mass deletion; huge
       section sizes still stop-full with no overflow. */
    {
        mdeck_savediag_plan plan;
        long long sizes[2] = {LLONG_MAX, LLONG_MAX};
        int rc = mdeck_plan_savediag(104857600.0, LLONG_MAX,
                                     sizes, 2, &plan);
        if (rc != -1) return 10;
        rc = mdeck_plan_savediag(104857600.0, 10, sizes, 2, &plan);
        if (rc != 1 || !plan.stopped_full
                || plan.sections_used_bytes != 0) return 11;
        if (plan.delete_oldest != 6) return 16;
    }
    /* Buffer caps */
    {
        char small[4];
        if (mdeck_mask_vin("WBS00000000000000", small,
                           sizeof(small)) != -1) return 12;
        if (mdeck_scrub_vins("WBS00000000000000", small,
                             sizeof(small)) != -1) return 13;
        if (mdeck_scrub_vins(NULL, out, sizeof(out)) != -1) return 14;
    }
    /* Out-of-byte classify never accepts */
    if (mdeck_classify_reply(0x112, 0x19,
            (const unsigned char *)"\x12\xf4\x59\x02\x0c", 5)
            == MDECK_REPLY_ACCEPT) return 15;
    printf("edge-ok\n");
    return 0;
}
"""


class NativePhase6(unittest.TestCase):
    def test_c_edge_cases_sanitizers(self):
        cc = shutil.which("gcc") or shutil.which("clang") \
            or shutil.which("cc")
        if not cc:
            self.skipTest("no C compiler on this box")
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "edge.c"
            src.write_text(EDGE_C)
            exe = Path(td) / "edge"
            base = [cc, "-std=c99", "-Wall", "-Wextra", "-Werror",
                    "-O1", "-g", f"-I{NATIVE / 'include'}", str(src),
                    str(NATIVE / "src" / "mdeck_logic.c"),
                    "-o", str(exe), "-lm"]
            r = subprocess.run(
                base[:1] + ["-fsanitize=address,undefined",
                            "-fno-sanitize-recover=all"] + base[1:],
                capture_output=True, text=True)
            if r.returncode != 0:
                # Sanitizers unavailable: plain build still runs the
                # edge cases (UB would be silent, stated in QA doc).
                r = subprocess.run(base, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                print("NOTE: sanitizers unavailable, plain C edge run")
            out = subprocess.run([str(exe)], capture_output=True,
                                 text=True)
            self.assertEqual(out.returncode, 0,
                             out.stdout + out.stderr)
            self.assertIn("edge-ok", out.stdout)

    def test_vector_count_phase6(self):
        lines = [l for l in (NATIVE / "tests" / "vectors.txt")
                 .read_text().splitlines()
                 if l and not l.startswith("#")]
        self.assertEqual(len(lines), 2784 + 59)  # +4 Phase 17 Fix3


if __name__ == "__main__":
    unittest.main()
