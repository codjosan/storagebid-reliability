"""Support-line dynamic programming and an exact two-policy primal witness."""
from fractions import Fraction
from functools import lru_cache

from market_model import State, signals, settle, start, terminal
from oracle import offers
from reliability import Certificate, Component, Node, advance


def support(case, contract, price):
    """None asks for minimum risk, breaking ties by maximized cash."""
    actions = {}
    @lru_cache(None)
    def solve(node):
        state = node.market
        if state.time == len(case.windows):
            breach = node.streak == 2 or state.soc < contract.target
            return Fraction(terminal(case,state)), Fraction(int(breach))
        best = None
        law = list(signals(case.windows[state.time],state.belief))
        for bid in offers(case,state):
            cash = risk = Fraction(0)
            children = []
            for k,call,mass,belief in law:
                try:
                    soc,budget,payment = settle(case,state,bid,k,call)
                except ValueError:
                    break
                child = Node(State(state.time+1,soc,budget,belief),
                             advance(node.streak,soc,contract.floor))
                value,probability = solve(child)
                cash += mass*(payment+value)
                risk += mass*probability
                children.append(child)
            else:
                key = (-risk,cash) if price is None else (cash-price*risk,-risk)
                if best is None or key > best:
                    best = key
                    selected = cash,risk
                    actions[node] = bid,children
        return selected

    root = Node(start(case),0)
    cash,risk = solve(root)
    stack = [root]
    policy = {}
    while stack:
        node = stack.pop()
        if node.market.time == len(case.windows) or node in policy:
            continue
        bid,children = actions[node]
        policy[node] = bid
        stack.extend(children)
    return cash,risk,policy


def reliable(case, contract):
    safe = support(case,contract,None)
    cap = contract.cap
    def single(point, price, feasible=True):
        cash,risk,policy = point
        return Certificate(feasible,cash,risk,price,(Component(Fraction(1),policy),))
    if safe[1] > cap:
        return single(safe,None,False)
    risky = support(case,contract,0)
    if risky[1] <= cap:
        return single(risky,0)
    while True:
        price = (risky[0]-safe[0])/(risky[1]-safe[1])
        probe = support(case,contract,price)
        lift = probe[0]-price*probe[1] - (safe[0]-price*safe[1])
        if lift == 0:
            mix = (cap-safe[1])/(risky[1]-safe[1])
            if mix == 0:
                return single(safe,price)
            cash = safe[0]*(1-mix) + risky[0]*mix
            return Certificate(True,cash,cap,price,(
                Component(1-mix,safe[2]),Component(mix,risky[2])))
        if probe[1] == cap:
            return single(probe,price)
        if probe[1] < cap:
            safe = probe
        else:
            risky = probe
