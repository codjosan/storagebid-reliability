"""Small public acceptance checks. Intentionally fail until the three APIs are implemented."""
from fractions import Fraction as F
import unittest
from cases import flat_kink, negative, uncalled
from market_model import Bid, Decision, start
import submission


class PublicAcceptance(unittest.TestCase):
    def test_paid_to_charge(self):
        c = negative()
        self.assertEqual(submission.decide(c,start(c)),Decision(F(5),Bid(0,(-1,))))

    def test_capacity_only_revenue(self):
        c = uncalled()
        self.assertEqual(submission.decide(c,start(c)),Decision(F(10),Bid(1,(0,))))

    def test_multiple_optimal_dispatches(self):
        self.assertEqual(submission.exposures(flat_kink()),((F(-1),F(1)),))

    def test_fractional_tail_atom(self):
        result = submission.hedge((F(1),),((-4,),(-2,),(9,)),(0,),0,F(1,2))
        self.assertEqual(result,((0,),F(10,3),F(-1)))

    def test_gross_budget_tie(self):
        result = submission.hedge((F(1),F(1)),((-1,-1),(1,1)),(1,1),1,F(1,2))
        self.assertEqual(result,((-1,0),F(1),F(0)))


if __name__ == "__main__":
    unittest.main()
