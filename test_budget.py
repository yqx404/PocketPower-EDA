import json
import unittest
from pathlib import Path
from budget import check

base = json.loads(Path(__file__).with_name("keychain.json").read_text(encoding="utf8"))
known = dict(base, continuous_ma=1100, max_charge_ma=60, protected=True,
             isolation_verified=True, dimensions_verified=True)


class Cases(unittest.TestCase):
    def test_synthetic_fit(self):
        self.assertEqual(check(known), dict(battery_budget_ma=1001, issues=[]))

    def test_weak_even_using_pulse_as_upper_bound(self):
        self.assertIn("LOW_CONTINUOUS_MA", check(dict(known, continuous_ma=450))["issues"])

    def test_antenna_and_cell(self):
        self.assertEqual(check(dict(known, pcb_h=20, pack_w=21))["issues"],
                         ["BOARD_OVERFLOW", "PACK_OVERFLOW"])

    def test_incomplete(self):
        self.assertEqual(len(check(base)["issues"]), 5)

    def test_charge(self):
        self.assertIn("LOW_MAX_CHARGE_MA", check(dict(known, max_charge_ma=50))["issues"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            check(dict(known, efficiency=1.2))

class StackCases(unittest.TestCase):
    def test_middle(self):
        from budget import clearance
        spec=json.loads(Path(__file__).with_name("stack.json").read_text())
        self.assertEqual(clearance(spec),(14,18))
        self.assertNotIn("PACK_OVERFLOW",check(spec)["issues"])
        self.assertIn("PACK_OVERFLOW",check(dict(spec,pack_w=16))["issues"])
        self.assertIn("HEIGHT_OVERFLOW",check(dict(spec,thickness=5.1))["issues"])

    def test_internal_rf_band(self):
        from budget import clearance
        spec=json.loads(Path(__file__).with_name("stack.json").read_text())
        spec["pcb_h"]=spec["length"]
        self.assertIn("BOARD_OVERFLOW",check(spec)["issues"])
        spec["rf_mode"]="internal"
        self.assertNotIn("BOARD_OVERFLOW",check(spec)["issues"])
        self.assertEqual(clearance(spec),(14,18))
        self.assertIn("PACK_OVERFLOW",check(dict(spec,pack_h=19))["issues"])
        self.assertIn("BOARD_OVERFLOW",check(dict(spec,pcb_h=26))["issues"])
        with self.assertRaises(ValueError):
            check(dict(spec,rf_mode="disabled"))
