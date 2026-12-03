"""Independent polynomial single-window examiner for wide price ladders."""
from fractions import Fraction
from functools import lru_cache
from market_model import Bid, Decision, State, settle, signals, start, terminal


def wide_oracle(case):
    if len(case.windows) != 1:
        raise ValueError("Single-window certificate only")
    state = start(case)
    window, = case.windows
    buckets = [[] for _ in window.prices]
    for k, call, prob, belief in signals(window, state.belief):
        buckets[k].append((call, prob))
    best = None
    for reserve in (0,1):
        scores = []
        r = case.plant.rate
        for k, outcomes in enumerate(buckets):
            options = {}
            for qty in range(-r,r+1):
                bid = Bid(reserve,(qty,)*len(buckets))
                value = Fraction(0)
                for call, prob in outcomes:
                    try:
                        soc, budget, cash = settle(case,state,bid,k,call)
                    except ValueError:
                        break
                    end = State(1,soc,budget,state.belief)
                    value += prob*(cash+terminal(case,end))
                else:
                    options[qty] = value
            scores.append(options)

        @lru_cache(None)
        def prefix(k,last,levels):
            if k == len(buckets):
                return Fraction(0), ()
            best_suffix = None
            for qty,value in scores[k].items():
                if qty < last:
                    continue
                used = levels + int(qty != last)
                if used > window.max_levels:
                    continue
                child = prefix(k+1,qty,used)
                if child is None:
                    continue
                total = value + child[0]
                if best_suffix is None or total > best_suffix[0]:
                    best_suffix = total, (qty,)+child[1]
            return best_suffix

        root = prefix(0,-r-1,0)
        if root is not None and (best is None or root[0] > best.value):
            best = Decision(root[0],Bid(reserve,root[1]))
    return best
