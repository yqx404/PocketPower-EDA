"""Optional carrier regressions. The generic budget tests still run without CAD packages."""
import importlib.util
import json
from pathlib import Path
import unittest

from budget import check

CAD = importlib.util.find_spec("shapely") is not None


@unittest.skipUnless(CAD, "Install Shapely 2 for physical tests")
class CarrierTests(unittest.TestCase):
    def setUp(self):
        from c2.design import build
        self.board=build()

    def test_connector_direction_and_pinout(self):
        b=self.board
        view={k:p.net for k,p in b.pins.items() if k.startswith(("J1.","J2.")) and p.net}
        self.assertEqual(view,{"J2.1":"VUSB","J2.2":"GND"})
        self.assertEqual(b.pins["J2.1"].pt,(19.14,2.54))
        self.assertEqual(b.pins["J3.1"].net,"BAT")
        self.assertEqual(b.pins["J3.2"].net,"GND")
        self.assertEqual(b.pins["J4.1"].net,"TS")
        self.assertEqual(b.pins["J4.2"].net,"GND")
        self.assertEqual(len(b.pins),73)

    def test_control_nets(self):
        expected={
            "U1":"VUSB ISET TS GND - - VSET BAT GND","Q1":"RUN GND TS",
            "U2":"FB EN BAT GND SW BST","U3":"GND EN RUN","D2":"VUSB BST",
            "S1":"RUN KEY","R6":"BAT KEY","R7":"EN GND","R3":"RUN GND",
            "R4":"FB BST","R5":"GND FB","L1":"BAT SW"}
        for k,v in expected.items():
            self.assertEqual([p.net or "-" for p in self.board.parts[k].pins],v.split())

    def test_minima_and_bom(self):
        from c2.bom import ROWS
        b=self.board
        self.assertEqual(sorted(r for row in ROWS for r in row[0].split()),sorted(b.parts))
        errors,gaps=b.audit()
        self.assertEqual(errors,[])
        self.assertAlmostEqual(gaps["track"]["mm"],1.06)
        self.assertAlmostEqual(gaps["pth"]["mm"],.56)

    def test_edge_checks_use_copper_side(self):
        b=self.board
        b.line("VUSB",.35,(6,.515),(13,.515))
        errors,gaps=b.audit()
        self.assertAlmostEqual(gaps["track"]["mm"],.34)
        self.assertTrue(any("edge" in e for e in errors))

    def test_antenna_intrusion(self):
        self.board.via("GND",10,22)
        self.assertTrue(any("RF" in e for e in self.board.audit()[0]))

    def test_wrong_net_on_pad(self):
        with self.assertRaises(ValueError):
            self.board.line("VUSB",.3,"J2.3","D2.1")

    def test_c2_budget_stays_unverified(self):
        cfg=json.loads((Path(__file__).parent/"c2/config.json").read_text())
        v=check(cfg)
        self.assertEqual(v["battery_budget_ma"],1211)
        self.assertIn("VERIFY_ISOLATION_VERIFIED",v["issues"])
        self.assertIn("PACK_OVERFLOW",check(dict(cfg,pack_h=20))["issues"])


if __name__=="__main__":
    unittest.main()
