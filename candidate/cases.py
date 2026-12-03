"""Public micro-markets with deliberately different sources of complexity."""
from dataclasses import replace
from market_model import Case, Plant, Window, draw_case, validate


def auction(prices, low, high=None, reserve=0, levels=None, transition=(0,100), fee=0):
    return Window(tuple(prices), fee, reserve, levels or len(prices),
                  tuple(low), tuple(low if high is None else high), transition)


def plant(capacity=2, rate=1, target=0, penalty=0, salvage=0):
    return Plant(capacity, rate, 0, 1, 1, target, penalty, salvage)


def make(p, windows, soc=1, budget=2, belief=(1,1)):
    return validate(Case(p, tuple(windows), soc, budget, belief))


def flat_kink():
    return make(plant(), [auction([0],[1,0])])


def negative():
    return make(plant(), [auction([-5],[1,0])], soc=0)


def reserve_only():
    return make(plant(), [auction([0],[0,1],reserve=10)])


def uncalled():
    return make(plant(), [auction([0],[1,0],reserve=10)], soc=0, budget=0)


def sparse():
    w = auction([-9,0,40], [2,0,0,0,0,2], [0,2,0,0,2,0],
                reserve=4, levels=2)
    return make(plant(capacity=3,rate=2), [w,w], budget=3)


def signal_market():
    signal = auction([0],[3,1],[1,3],reserve=-100)
    informative = auction([-7,18],[4,0,0,0],[0,0,4,0],levels=1)
    return make(plant(), [signal, informative], budget=1)


def scarcity():
    w = auction([-8,12,50], [6,1,2,1,0,0], [0,0,1,2,1,6],
                reserve=8, transition=(15,75), levels=2)
    return make(plant(4,2,2,11,3), [w,w,w], soc=2, budget=3)


def fixed_level():
    return make(plant(), [auction([-8,20],[1,0,1,0],levels=1)])


def empty():
    return make(plant(target=2,penalty=10), [])


def wide(seed=772):
    return draw_case(seed, periods=2, buckets=9, rate=4)


def named():
    return {f.__name__: f() for f in (flat_kink,negative,reserve_only,uncalled,
            sparse,signal_market,scarcity,fixed_level,empty)}
