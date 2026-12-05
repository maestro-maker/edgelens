"""Offline tests: python3 -m unittest discover -s tests"""
import os, re, unittest, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys; sys.path.insert(0, ROOT)
from edgelens.model import prob_up
from edgelens.fees import kalshi_fee_pc, pm_fee_pc, PM_RATE_CHANGE_TS
from edgelens.backtest import scores
class T(unittest.TestCase):
    def test_model_symmetry(self):
        self.assertAlmostEqual(prob_up(100.0, 100.0, 600, 1e-4), 0.5, places=2)
        self.assertGreater(prob_up(101.0, 100.0, 600, 1e-4), 0.5)
        self.assertLess(prob_up(99.0, 100.0, 600, 1e-4), 0.5)
    def test_model_late_window_uses_printed_average(self):
        # 50s of the 60s window already printed well above strike -> near-certain UP even if spot dips
        self.assertGreater(prob_up(99.9, 100.0, 10, 1e-4, known_avg=101.0, n_known=50), 0.99)
    def test_fees(self):
        self.assertAlmostEqual(kalshi_fee_pc(0.5), 0.0175, places=4)
        self.assertAlmostEqual(pm_fee_pc(0.5, "BTC", PM_RATE_CHANGE_TS + 10), 0.0125, places=6)
        self.assertAlmostEqual(pm_fee_pc(0.5, "ETH", PM_RATE_CHANGE_TS + 10), 0.0025, places=6)
    def test_scores_perfect(self):
        s = scores([(1.0, 1), (0.0, 0)]); self.assertEqual(s["brier"], 0.0)
    def test_read_only(self):
        """No signing, key handling, wallets or order placement anywhere in the code."""
        bad = re.compile(r"(private[_ ]?key|secret[_ ]?key|keypair|signTransaction|sign_transaction|/orders|/execute|POST|requests\.post|method=.POST|mnemonic|seed phrase)", re.I)
        for d, _, fs in os.walk(os.path.join(ROOT, "edgelens")):
            for f in fs:
                if f.endswith(".py"):
                    src = open(os.path.join(d, f)).read()
                    hits = [m.group(0) for m in bad.finditer(src)]
                    self.assertFalse(hits, f"{f}: {hits}")
    def test_backtest_output_shape(self):
        p = os.path.join(ROOT, "data", "backtest.json")
        if not os.path.exists(p): self.skipTest("run backtest first")
        o = json.load(open(p))
        for k in ("calibration", "head_to_head", "resolution_basis", "cross_venue_arb", "strategies"): self.assertIn(k, o)
if __name__ == "__main__": unittest.main()
