"""Phase 14 counter-plan validator tests. No key, no signing."""
import copy
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import counter_plan as cp  # noqa: E402


def good_plan(**over):
    plan = {k: copy.deepcopy(v)
            for k, v in cp.TEMPLATE.items()
            if not k.startswith("_")}
    plan["date"] = "2026-12-14"
    plan.update(over)
    return plan


class TestCounterPlan(unittest.TestCase):
    def test_distinct_counters_floor_ok(self):
        ok, problems, alloc = cp.validate_plan(good_plan())
        self.assertTrue(ok, problems)
        self.assertEqual(alloc, {"slim": 1, "full": 2})

    def test_reverse_order_allocation(self):
        ok, problems, alloc = cp.validate_plan(good_plan(
            order=["full", "slim"], start_counter=7,
            floor_counter=7))
        self.assertTrue(ok, problems)
        self.assertEqual(alloc, {"full": 7, "slim": 8})

    def test_shared_or_missing_sibling_rule_refuses(self):
        for rule in ("not-applicable", None, "whatever"):
            ok, problems, _ = cp.validate_plan(
                good_plan(sibling_rule=rule))
            self.assertFalse(ok, rule)
            self.assertTrue(any("sibling" in p
                                for p in problems))

    def test_floor_above_lower_counter_refuses(self):
        ok, problems, _ = cp.validate_plan(
            good_plan(floor_counter=2))
        self.assertFalse(ok)
        self.assertTrue(any("downgrade" in p
                            for p in problems))

    def test_allow_downgrade_explicit_ok(self):
        plan = good_plan(sibling_rule="allow-downgrade")
        del plan["floor_counter"]
        ok, problems, alloc = cp.validate_plan(plan)
        self.assertTrue(ok, problems)
        self.assertEqual(alloc, {"slim": 1, "full": 2})

    def test_sign_one_form_ok_and_pair_refuses(self):
        plan = good_plan(option="sign-one-form",
                         order=["slim"],
                         sibling_rule="not-applicable")
        del plan["floor_counter"]
        ok, problems, alloc = cp.validate_plan(plan)
        self.assertTrue(ok, problems)
        self.assertEqual(alloc, {"slim": 1})
        plan["order"] = ["slim", "full"]
        self.assertFalse(cp.validate_plan(plan)[0])

    def test_format_change_not_implemented_refuses(self):
        ok, problems, _ = cp.validate_plan(
            good_plan(option="format-change"))
        self.assertFalse(ok)
        self.assertTrue(any("integration" in p
                            for p in problems))

    def test_undecided_or_placeholder_refuses(self):
        self.assertFalse(cp.validate_plan(
            good_plan(decided_by="coordinator"))[0])
        self.assertFalse(cp.validate_plan(
            good_plan(date="YYYY-MM-DD"))[0])
        plan = good_plan()
        plan["extra"] = 1
        self.assertFalse(cp.validate_plan(plan)[0])

    def test_counter_bounds(self):
        self.assertFalse(cp.validate_plan(
            good_plan(start_counter=0))[0])
        self.assertFalse(cp.validate_plan(
            good_plan(start_counter=cp.MAX_COUNTER))[0])
        self.assertFalse(cp.validate_plan(
            good_plan(start_counter=True))[0])

    def test_template_cli_creates_nothing(self):
        before = sorted(p.name for p in HERE.iterdir())
        self.assertEqual(cp.main(["--template"]), 0)
        self.assertEqual(sorted(p.name for p in HERE.iterdir()),
                         before)


if __name__ == "__main__":
    unittest.main()
