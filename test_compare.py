import unittest
from compare import compare
from test_budget import known

offer = dict(known, name="test", thickness=5, mah=120, yuan=5)


class Offers(unittest.TestCase):
    def test_rank(self):
        rows = compare(known, [offer, dict(offer, yuan=1, protected=False),
                               dict(offer, yuan=4), dict(offer, yuan=None)])
        self.assertEqual([r["yuan"] for r in rows], [4,5,None,1])
        self.assertEqual(rows[-1]["status"], "exclude")

    def test_no_inherited_ratings(self):
        pack = dict(offer)
        del pack["continuous_ma"]
        self.assertEqual(compare(known, [pack])[0]["status"], "review")

    def test_rotate(self):
        row = compare(known, [dict(offer, pack_w=15, pack_h=20, continuous_ma=300)])[0]
        self.assertEqual(row["overflow_mm"], [0,0])
        self.assertEqual(row["shortfall_ma"], 701)
