"""Examiner-only exhaustive dynamic programs for tiny finite auctions."""
from fractions import Fraction
from functools import lru_cache
from itertools import combinations_with_replacement, product

from market_model import Bid, Decision, State, settle, signals, start, terminal


def offers(case, state):
    window = case.windows[state.time]
    quantities = range(-case.plant.rate, case.plant.rate+1)
    for reserve in (0, 1):
        for curve in combinations_with_replacement(quantities, len(window.prices)):
            if len(set(curve)) <= window.max_levels:
                yield Bid(reserve, curve)


def engine(case, bump=None):
    @lru_cache(None)
    def solve(state):
        if state.time == len(case.windows):
            return Decision(Fraction(terminal(case, state)), None), 0, 0
        w = case.windows[state.time]
        law = list(signals(w, state.belief))
        best = None
        for bid in offers(case, state):
            value = left = right = Fraction(0)
            for k, activation, mass, belief in law:
                try:
                    soc, budget, cash = settle(case, state, bid, k, activation)
                except ValueError:
                    break
                dest = State(state.time+1, soc, budget, belief)
                future, lo, hi = solve(dest)
                q = bid.curve[k]
                extra = 0
                if bump == state.time:
                    scale = case.plant.charge_ticks if q < 0 else case.plant.discharge_ticks
                    extra = q*scale + activation*bid.reserve*case.plant.discharge_ticks
                value += mass*(cash+future.value)
                left += mass*(extra+lo)
                right += mass*(extra+hi)
            else:
                if best is None or value > best[0].value:
                    best = Decision(value, bid), left, right
                elif value == best[0].value:
                    decision, lo, hi = best
                    best = decision, min(lo, left), max(hi, right)
        return best
    return solve


def decide(case, state):
    return engine(case)(state)[0]


def exposures(case):
    return tuple(engine(case, hour)(start(case))[1:] for hour in range(len(case.windows)))


def tail_score(losses, confidence):
    ordered = sorted(losses, reverse=True)
    remaining = mass = (1-confidence)*len(ordered)
    result = Fraction(0)
    for loss in ordered:
        used = min(remaining, 1)
        result += used*loss
        remaining -= used
        if remaining == 0:
            break
    return result/mass


def hedge(delta, scenarios, limits, gross, confidence):
    best = None
    for lots in product(*(range(-bound, bound+1) for bound in limits)):
        if sum(map(abs, lots)) > gross:
            continue
        net = tuple(d+h for d, h in zip(delta, lots))
        losses = [-sum(x*y for x,y in zip(net,row)) for row in scenarios]
        es = tail_score(losses, confidence)
        mean = Fraction(sum(losses), len(losses))
        key = es, mean, sum(map(abs, lots)), lots
        if best is None or key < best:
            best = key
    return best[3], best[0], best[1]
