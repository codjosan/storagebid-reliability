"""Finite synthetic power auction. All cash amounts are integer credit units."""
from dataclasses import dataclass, replace
from fractions import Fraction
from math import gcd
from random import Random


@dataclass(frozen=True)
class Plant:
    capacity: int
    rate: int
    wear: int
    charge_ticks: int
    discharge_ticks: int
    final_target: int
    shortfall: int
    salvage: int


@dataclass(frozen=True)
class Window:
    prices: tuple
    fee: int
    reserve_price: int
    max_levels: int
    # Index 2*k+a means price bucket k and reserve call a.
    normal: tuple
    tight: tuple
    transition: tuple


@dataclass(frozen=True)
class Case:
    plant: Plant
    windows: tuple
    initial_soc: int
    budget: int
    prior: tuple


@dataclass(frozen=True)
class State:
    time: int
    soc: int
    budget: int
    belief: tuple


@dataclass(frozen=True, order=True)
class Bid:
    reserve: int
    curve: tuple


@dataclass(frozen=True)
class Decision:
    value: Fraction
    bid: Bid | None


def reduced(a, b):
    common = gcd(a, b)
    if common == 0 or min(a, b) < 0:
        raise ValueError("Belief needs nonnegative mass with positive sum")
    return a // common, b // common


def start(case):
    return State(0, case.initial_soc, case.budget, reduced(*case.prior))


def validate(case):
    p = case.plant
    if not 0 <= case.initial_soc <= p.capacity or case.budget < 0:
        raise ValueError("Invalid starting inventory or throughput budget")
    if min(p.charge_ticks, p.discharge_ticks, p.rate) < 1:
        raise ValueError("Invalid battery conversion or rate")
    if p.charge_ticks < p.discharge_ticks:
        raise ValueError("Charging cannot consume fewer grid ticks than discharge delivers")
    if not 0 <= p.final_target <= p.capacity or min(p.wear, p.shortfall) < 0:
        raise ValueError("Invalid terminal or wear parameters")
    reduced(*case.prior)
    for w in case.windows:
        if not w.prices or tuple(sorted(set(w.prices))) != w.prices:
            raise ValueError("Price grid must be strictly increasing")
        if not 1 <= w.max_levels <= len(w.prices):
            raise ValueError("Invalid bid level cap")
        if len(w.normal) != len(w.prices)*2 or len(w.tight) != len(w.normal):
            raise ValueError("Inconsistent signal alphabet")
        if min(w.normal + w.tight) < 0 or sum(w.normal) != sum(w.tight) or not sum(w.tight):
            raise ValueError("Emission rows require a common positive total")
        if len(w.transition) != 2 or any(not 0 <= x <= 100 for x in w.transition):
            raise ValueError("Invalid transition probabilities")
    return case


def signals(window, belief):
    """Public probabilities and next-period priors after seeing BOTH signals."""
    normal, tight = belief
    denominator = (normal + tight) * sum(window.normal)
    for symbol, (left, right) in enumerate(zip(window.normal, window.tight)):
        left *= normal
        right *= tight
        total = left + right
        if total:
            lo, hi = window.transition
            next_tight = left * lo + right * hi
            yield (symbol // 2, symbol % 2, Fraction(total, denominator),
                   reduced(100*total-next_tight, next_tight))


def settle(case, state, bid, k, call):
    w = case.windows[state.time]
    p = case.plant
    base = bid.curve[k]
    activated = bid.reserve * call
    total = base + activated
    # Separate metered schedules. A reserve sale never nets out charging wear.
    throughput = abs(base) + activated
    soc = state.soc - total
    if not 0 <= soc <= p.capacity or throughput > min(p.rate, state.budget):
        raise ValueError("Infeasible branch")
    ticks = base * (p.discharge_ticks if base >= 0 else p.charge_ticks)
    ticks += activated * p.discharge_ticks
    cash = ticks*w.prices[k] + bid.reserve*w.reserve_price
    cash -= throughput * (w.fee + p.wear)
    return soc, state.budget - throughput, cash


def terminal(case, state):
    p = case.plant
    return state.soc*p.salvage - p.shortfall*max(0, p.final_target-state.soc)


def draw_case(seed, periods=3, buckets=3, rate=2):
    rng = Random(seed)
    if periods < 0 or buckets < 1 or rate < 1:
        raise ValueError("Invalid experiment dimensions")
    p = Plant(rate*2+1, rate, rng.randrange(4), 3, 2, rate, 60, 9)
    windows = []
    for hour in range(periods):
        prices = tuple(sorted(rng.sample(range(-16, 30), buckets)))
        # Paired rows have equal sum; high prices and reserve calls reveal scarcity.
        low = [rng.randint(1, 6) for _ in range(2*buckets)]
        low.sort(reverse=True)
        high = list(reversed(low))
        windows.append(Window(prices, rng.randrange(3), rng.randrange(-2, 15),
                              min(buckets, 1+hour%2), tuple(low), tuple(high),
                              (rng.randrange(8, 28), rng.randrange(65, 92))))
    return validate(Case(p, tuple(windows), rate, periods+rate, (3, 2)))


def shifted(case, hour, amount):
    window = case.windows[hour]
    bumped = replace(window, prices=tuple(x+amount for x in window.prices))
    windows = list(case.windows)
    windows[hour] = bumped
    return replace(case, windows=tuple(windows))
