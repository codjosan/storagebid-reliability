"""Public independent policy replay and interval risk checks."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction

from market_model import Bid, State, settle, signals, start, terminal


@dataclass(frozen=True)
class Receipt:
    value: Fraction
    expected_cash: tuple
    expected_inventory: tuple
    expected_grid: tuple
    leaves: tuple
    states: int


def inspect_bid(case, state, bid):
    w = case.windows[state.time]
    if not isinstance(bid, Bid) or type(bid.reserve) is not int or bid.reserve not in (0, 1):
        raise ValueError("Reserve must be an integer binary offer")
    if type(bid.curve) is not tuple or len(bid.curve) != len(w.prices):
        raise ValueError("A quantity is required for every price bucket")
    if any(type(x) is not int or abs(x)>case.plant.rate for x in bid.curve):
        raise ValueError("Bid lies outside the quantity grid")
    if tuple(sorted(bid.curve)) != bid.curve or len(set(bid.curve)) > w.max_levels:
        raise ValueError("Supply curve violates monotonicity or level count")


def replay(case, policy):
    """Forward pass over public histories. No latent regime is supplied to the bidder."""
    layer = {(start(case), 0): Fraction(1)}
    cashflows = []
    grid_flows = []
    inventories = [Fraction(case.initial_soc)]
    visited = 0
    cache = {}
    for hour, w in enumerate(case.windows):
        next_layer = defaultdict(Fraction)
        period_cash = energy = inventory = Fraction(0)
        for (state, wallet), prob in layer.items():
            if state not in cache:
                cache[state] = policy(case, state)
                inspect_bid(case, state, cache[state])
                visited += 1
            bid = cache[state]
            for k, call, weight, belief in signals(w, state.belief):
                soc, budget, amount = settle(case, state, bid, k, call)
                child = State(hour+1, soc, budget, belief)
                mass = prob*weight
                next_layer[child, wallet+amount] += mass
                period_cash += mass*amount
                inventory += mass*soc
                q = bid.curve[k]
                scale = case.plant.charge_ticks if q < 0 else case.plant.discharge_ticks
                energy += mass*(q*scale + call*bid.reserve*case.plant.discharge_ticks)
        if sum(next_layer.values()) != 1:
            raise ArithmeticError("Lost forward probability mass")
        layer = next_layer
        cashflows.append(period_cash)
        grid_flows.append(energy)
        inventories.append(inventory)
    law = defaultdict(Fraction)
    for (state, wallet), prob in layer.items():
        law[wallet+terminal(case,state)] += prob
    value = sum(x*p for x,p in law.items())
    return Receipt(value, tuple(cashflows), tuple(inventories), tuple(grid_flows),
                   tuple(sorted(law.items())), visited)


def distribution_es(law, confidence):
    remaining = 1-confidence
    if not 0 < remaining <= 1:
        raise ValueError("Use a confidence in [0,1)")
    acc = Fraction(0)
    for cash, prob in sorted(law):
        take = min(remaining, prob)
        acc -= cash*take
        remaining -= take
        if remaining == 0:
            return acc/(1-confidence)
    raise ValueError("Insufficient mass")


def interval_check(receipt, slopes):
    if len(receipt.expected_grid) != len(slopes):
        raise ValueError("Missing a price sensitivity")
    return all(lo <= flow <= hi for flow, (lo,hi) in zip(receipt.expected_grid, slopes))
