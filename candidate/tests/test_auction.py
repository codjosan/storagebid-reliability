import unittest
from dataclasses import replace
from fractions import Fraction as F

from audit import distribution_es, inspect_bid, interval_check, replay
from cases import auction, empty, flat_kink, make, negative, plant, signal_market, sparse, uncalled
from market_model import Bid, State, draw_case, reduced, settle, shifted, signals, start, terminal, validate
from risk_bridge import comparison, desk_report, midpoint, scenarios, trades


def idle(case,state):
    return Bid(0,(0,)*len(case.windows[state.time].prices))


class AuctionTests(unittest.TestCase):
    def test_hidden_posterior_after_call_even_if_unoffered(self):
        first = signal_market().windows[0]
        self.assertEqual(list(signals(first,(1,1))), [
            (0,0,F(1,2),(3,1)), (0,1,F(1,2),(1,3))])

    def test_transition_after_emission(self):
        w = auction([1],[2,0],[0,2],transition=(25,80))
        self.assertEqual(list(signals(w,(3,1))), [
            (0,0,F(3,4),(3,1)),(0,1,F(1,4),(1,4))])

    def test_zero_probability_symbols_omitted(self):
        w = sparse().windows[0]
        possible = {(k,a) for k,a,_,_ in signals(w,(1,0))}
        self.assertEqual(possible,{(0,0),(2,1)})

    def test_zero_mass_prior(self):
        with self.assertRaises(ValueError):
            reduced(0,0)

    def test_unequal_emission_totals(self):
        w = auction([0],[1,1],[1,0])
        with self.assertRaises(ValueError):
            make(plant(),[w])

    def test_bid_level_includes_unreachable_buckets(self):
        c = sparse()
        with self.assertRaises(ValueError):
            inspect_bid(c,start(c),Bid(0,(-1,0,1)))

    def test_monotonicity(self):
        c = sparse()
        with self.assertRaises(ValueError):
            inspect_bid(c,start(c),Bid(0,(1,0,0)))

    def test_integer_quantities(self):
        c = flat_kink()
        with self.assertRaises(ValueError):
            inspect_bid(c,start(c),Bid(1,(True,)))

    def test_terminal_shortfall(self):
        c = empty()
        self.assertEqual(terminal(c,start(c)),-10)
        self.assertEqual(replay(c,idle).value,-10)

    def test_negative_price_charging(self):
        c = negative()
        self.assertEqual(settle(c,start(c),Bid(0,(-1,)),0,0),(1,1,5))

    def test_uncalled_reserve_premium(self):
        c = uncalled()
        self.assertEqual(settle(c,start(c),Bid(1,(0,)),0,0),(0,0,10))

    def test_simultaneous_schedules_consume_two_cycles(self):
        c = make(replace(plant(3,2),charge_ticks=3,discharge_ticks=2,wear=1),
                 [auction([7],[0,1],reserve=3)],budget=2)
        self.assertEqual(settle(c,start(c),Bid(1,(-1,)),0,1),(1,0,-6))
        with self.assertRaises(ValueError):
            settle(c,replace(start(c),budget=1),Bid(1,(-1,)),0,1)

    def test_idle_cash_account(self):
        c = draw_case(52)
        receipt = replay(c,idle)
        self.assertEqual(receipt.expected_grid,(0,0,0))
        self.assertEqual(receipt.expected_cash,(0,0,0))
        self.assertEqual(receipt.expected_inventory,(2,2,2,2))
        self.assertEqual(receipt.leaves,((18,F(1)),))

    def test_flat_market_kink_contains_idle_flow(self):
        receipt = replay(flat_kink(),idle)
        self.assertTrue(interval_check(receipt,[(-1,1)]))
        self.assertFalse(interval_check(receipt,[(1,1)]))

    def test_rational_bump_preserves_emissions(self):
        c = draw_case(1)
        changed = shifted(c,1,F(1,11))
        self.assertEqual(c.windows[0],changed.windows[0])
        self.assertEqual(c.windows[1].normal,changed.windows[1].normal)
        for a,b in zip(c.windows[1].prices,changed.windows[1].prices):
            self.assertEqual(b-a,F(1,11))

    def test_atomic_tail_mass(self):
        law = [(-10,F(1,8)), (2,F(7,8))]
        self.assertEqual(distribution_es(law,F(3,4)),4)
        self.assertEqual(distribution_es(law,F(7,8)),10)

    def test_scenario_reproducibility(self):
        first = scenarios(3,"student-t",309)
        self.assertEqual(first,scenarios(3,"student-t",309))
        self.assertTrue(all(len(row)==3 for row in first))
        self.assertNotEqual(first,scenarios(3,"student-t",310))

    def test_hedge_cancels_linear_risk(self):
        result = desk_report((2,-1),(-2,1),12)
        self.assertGreater(result["before"]["stressed_metric"],0)
        self.assertEqual(result["after"]["stressed_metric"],0)

    def test_interval_midpoint_is_exact(self):
        self.assertEqual(midpoint([(F(-3,7),F(1,7)),(1,2)]),(F(-1,7),F(3,2)))

    def test_trade_alignment(self):
        with self.assertRaises(ValueError):
            trades((1,2),(1,))

    def test_default_start_is_normalised(self):
        c = replace(flat_kink(),prior=(6,9))
        self.assertEqual(start(c).belief,(2,3))
