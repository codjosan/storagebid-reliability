"""Visible acceptance examples for the two new submission APIs."""
import unittest
from fractions import Fraction as F

from reliability import audit
from reliability_cases import recovery, split, unreachable
import submission


class Acceptance(unittest.TestCase):
    def test_binding_cash(self):
        case,c = split()
        cert = submission.reliable(case,c)
        self.assertEqual(audit(case,c,cert),(F(9,4),F(1,4)))
        self.assertEqual(cert.price,9)

    def test_impossible_delivery(self):
        case,c = unreachable()
        cert = submission.reliable(case,c)
        self.assertFalse(cert.feasible)
        self.assertEqual(audit(case,c,cert),(0,1))

    def test_prior_consecutive_closes(self):
        case,c = recovery()
        cert = submission.reliable(case,c)
        self.assertEqual(audit(case,c,cert),(7,0))

    def test_frontier(self):
        case,c = split()
        points = submission.frontier(case,c)
        self.assertEqual(tuple(row[:2] for row in points),
                         ((0,0),(F(1,2),F(9,2)),(1,6)))


if __name__ == "__main__":
    unittest.main()
