"""Public certificate types and exact forward audit for the reliability contract."""
from dataclasses import dataclass
from fractions import Fraction
from collections import defaultdict

from audit import inspect_bid
from market_model import State, start, terminal, signals, settle


@dataclass(frozen=True)
class Contract:
    floor: int
    target: int
    cap: Fraction


@dataclass(frozen=True)
class Node:
    market: State
    streak: int   # 0, 1, or absorbing 2


@dataclass
class Component:
    weight: Fraction
    policy: dict  # Node -> Bid for every reachable nonterminal node


@dataclass
class Certificate:
    feasible: bool
    cash: Fraction
    failure: Fraction
    price: Fraction | None
    components: tuple


def advance(streak, soc, floor):
    if streak == 2:
        return 2
    return streak+1 if soc < floor else 0


def exact(x):
    return type(x) in (int,Fraction)


def forward(case, contract, policy):
    layer = {Node(start(case),0): Fraction(1)}
    cash = Fraction(0)
    seen = set()
    for w in case.windows:
        nxt = defaultdict(Fraction)
        for node, prob in layer.items():
            s = node.market
            seen.add(node)
            bid = policy[node]
            inspect_bid(case,s,bid)
            for k, call, weight, belief in signals(w,s.belief):
                soc, budget, amount = settle(case,s,bid,k,call)
                state = State(s.time+1,soc,budget,belief)
                key = Node(state,advance(node.streak,soc,contract.floor))
                nxt[key] += prob*weight
                cash += prob*weight*amount
        layer = nxt
    if seen != set(policy):
        raise ValueError("Certificate contains unreachable policy nodes")
    fail = Fraction(0)
    for node,p in layer.items():
        cash += p*terminal(case,node.market)
        if node.streak == 2 or node.market.soc < contract.target:
            fail += p
    return cash,fail


def audit(case, contract, cert):
    if not isinstance(cert,Certificate) or type(cert.feasible) is not bool:
        raise ValueError("Invalid certificate type")
    if not exact(cert.cash) or not exact(cert.failure):
        raise ValueError("Exact results required")
    if cert.feasible:
        if not exact(cert.price) or cert.price < 0:
            raise ValueError("Missing nonnegative shadow price")
    elif cert.price is not None or len(cert.components) != 1:
        raise ValueError("Infeasible case requires one minimum-risk witness")
    if not 1 <= len(cert.components) <= 2:
        raise ValueError("Invalid support size")
    if any(not exact(c.weight) or c.weight <= 0 for c in cert.components):
        raise ValueError("Invalid root mixture weights")
    if sum(c.weight for c in cert.components) != 1:
        raise ValueError("Root weights must add to one")
    cash = failure = Fraction(0)
    for c in cert.components:
        v,p = forward(case,contract,c.policy)
        cash += c.weight*v
        failure += c.weight*p
    if (cash,failure) != (cert.cash,cert.failure):
        raise ValueError("Witness disagrees with reported cash or breach probability")
    if cert.feasible != (failure <= contract.cap):
        raise ValueError("Feasibility claim disagrees with witness")
    if cert.feasible and cert.price*(contract.cap-failure) != 0:
        raise ValueError("Complementary slackness failed")
    return cash,failure
