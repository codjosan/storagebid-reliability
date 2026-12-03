import unittest
from fractions import Fraction as F

from frontier_grade import frontier_reference, narrow, verify
from reliability_grade import split


class FrontierChecks(unittest.TestCase):
    def test_narrow_frontier_matches_hand_values(self):
        case,c = narrow()
        rows = frontier_reference(case,c)
        n = 1000003
        self.assertEqual(tuple(x[:2] for x in rows),
                         ((0,0),(F(1,n),F(15,n)),(F(2,n),F(22,n)),(1,F(1000023,n))))
        verify(case,c,rows)

    def test_omitting_profitable_intermediate_policy_fails(self):
        case,c = split()
        rows = frontier_reference(case,c)
        with self.assertRaisesRegex(ValueError,"Missing"):
            verify(case,c,(rows[0],rows[-1]))


if __name__ == "__main__":
    unittest.main()
