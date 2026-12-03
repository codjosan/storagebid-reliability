"""Cross-check independent algorithms and run the candidate public fixtures on the oracle."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"candidate"))
import check_submission
import oracle
from large import wide_oracle
from market_model import draw_case, start
from strip_benchmark import problem, sparse_oracle


class IndependentChecks(unittest.TestCase):
    def test_ladder_segmentation_matches_curve_enumeration(self):
        for seed in (5,9,19,70):
            case = draw_case(seed,periods=1,buckets=4)
            for cap in (1,2,3,4):
                w = replace(case.windows[0],max_levels=cap)
                trial = replace(case,windows=(w,))
                with self.subTest(seed=seed,levels=cap):
                    self.assertEqual(wide_oracle(trial),oracle.decide(trial,start(trial)))

    def test_resource_program_matches_complete_lot_enumeration(self):
        for seed in (3,5,31,492):
            inputs = problem(seed,width=3)
            with self.subTest(seed=seed):
                self.assertEqual(sparse_oracle(*inputs),oracle.hedge(*inputs))


if __name__ == "__main__":
    check_submission.submission = oracle
    suite = unittest.TestSuite()
    for cls in (IndependentChecks,check_submission.PublicAcceptance):
        suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(cls))
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    raise SystemExit(int(not result.wasSuccessful()))
