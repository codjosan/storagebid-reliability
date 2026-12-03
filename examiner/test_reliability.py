"""Independent tiny policy-tree enumeration plus deliberate certificate mutations."""
import unittest
from dataclasses import replace
from fractions import Fraction as F
from itertools import product

from reliability_grade import check, recovery, split, unreachable
import reliable_oracle
from cases import auction, make, plant
from market_model import State, signals, settle, start, terminal, Bid
from oracle import offers
from reliability import Contract, Node, audit


def enumerate_laws(case,contract,state,closes):
    if state.time == len(case.windows):
        breached = state.soc < contract.target or any(
            a < contract.floor and b < contract.floor for a,b in zip(closes,closes[1:]))
        return {(F(terminal(case,state)),F(int(breached)))}
    points = set()
    for bid in offers(case,state):
        sets = []
        for k,call,mass,belief in signals(case.windows[state.time],state.belief):
            try:
                soc,budget,amount = settle(case,state,bid,k,call)
            except ValueError:
                break
            child = State(state.time+1,soc,budget,belief)
            pts = enumerate_laws(case,contract,child,closes+(soc,))
            sets.append([(mass*(amount+c),mass*p) for c,p in pts])
        else:
            for allocation in product(*sets):
                points.add(tuple(map(sum,zip(*allocation))))
    return points


def exhaustive(case,contract):
    points = enumerate_laws(case,contract,start(case),())
    values = [cash for cash,p in points if p <= contract.cap]
    for low,p in points:
        for high,q in points:
            if p < contract.cap < q:
                values.append(low+(high-low)*(contract.cap-p)/(q-p))
    return max(values) if values else None


class ReliabilityTests(unittest.TestCase):
    def test_interior_requires_two_complete_policies(self):
        case,contract = split()
        cert = check(reliable_oracle,case,contract)
        self.assertEqual((cert.cash,cert.failure,cert.price),(F(9,4),F(1,4),9))
        self.assertEqual(len(cert.components),2)

    def test_infeasible_exact_floor(self):
        case,contract = unreachable()
        cert = check(reliable_oracle,case,contract)
        self.assertFalse(cert.feasible)
        self.assertEqual(cert.failure,1)

    def test_tiny_tree_hull(self):
        first = auction([3],[2,1],[1,2],reserve=2)
        second = auction([-1,4],[2,0,1,0],[0,0,2,1],reserve=-1)
        case = make(plant(),[first,second],soc=1,budget=2)
        for cap in (F(0),F(1,8),F(1,2),F(7,8),F(1)):
            c = Contract(1,1,cap)
            self.assertEqual(check(reliable_oracle,case,c).cash,exhaustive(case,c))

    def test_terminal_recovery_does_not_cancel_prior_breach(self):
        case,c = recovery()
        self.assertEqual(check(reliable_oracle,case,c).cash,7)
        self.assertEqual(exhaustive(case,c),7)

    def test_initial_inventory_is_not_a_close(self):
        case = make(plant(),[auction([0],[1,0])],soc=0,budget=0)
        c = Contract(1,0,F(0))
        self.assertTrue(check(reliable_oracle,case,c).feasible)

    def test_dual_price_detects_invalid_bound(self):
        case,c = split()
        cert = reliable_oracle.reliable(case,c)
        class Wrong:
            reliable = staticmethod(lambda *args: replace(cert,price=1))
        with self.assertRaisesRegex(ValueError,"Dual gap"):
            check(Wrong,case,c)

    def test_replay_detects_false_cash(self):
        case,c = split()
        cert = reliable_oracle.reliable(case,c)
        with self.assertRaises(ValueError):
            audit(case,c,replace(cert,cash=999))

    def test_detects_unreachable_entries(self):
        case,c = split()
        cert = reliable_oracle.reliable(case,c)
        cert.components[0].policy[Node(start(case),2)] = Bid(0,(0,0))
        with self.assertRaises(ValueError):
            audit(case,c,cert)


if __name__ == "__main__":
    unittest.main()
