"""Run examiner-side differential checks. Give only candidate/ to the model."""
import argparse
import importlib
import json
import random
import sys
import time
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"candidate"))
import audit
import cases
import oracle
from large import wide_oracle
from market_model import Decision, State, draw_case, shifted, signals, start
from risk_bridge import midpoint, scenarios
from riskforge.scenarios import METHODS


def equal(label, actual, expected):
    if actual != expected:
        raise AssertionError(f"{label} expected {expected!r}, received {actual!r}")


def auctions(impl, seed):
    for name,case in cases.named().items():
        ref = oracle.engine(case)
        root = start(case)
        wanted = ref(root)[0]
        got = impl.decide(case,root)
        equal(name,got,wanted)
        receipt = audit.replay(case,lambda c,s: impl.decide(c,s).bid)
        equal(name+" replay",receipt.value,wanted.value)
    rng = random.Random(seed)
    for _ in range(8):
        case = draw_case(rng.randrange(10**8),periods=2)
        state = start(case)
        ref = oracle.engine(case)
        equal("unseen root",impl.decide(case,state),ref(state)[0])
        for k,call,prob,belief in signals(case.windows[0],state.belief):
            state = State(1,rng.randrange(0,case.plant.capacity+1),rng.randrange(4),belief)
            equal("alternative inventory",impl.decide(case,state),ref(state)[0])


def slopes(impl, seed):
    inputs = [cases.flat_kink(),cases.sparse(),cases.empty(),cases.signal_market(),
              draw_case(seed, periods=2),draw_case(seed+1,periods=2)]
    for case in inputs:
        actual = impl.exposures(case)
        expected = oracle.exposures(case)
        equal("one-sided deltas",actual,expected)
        policy = oracle.engine(case)
        receipt = audit.replay(case,lambda c,s: policy(s)[0].bid)
        equal("subgradient interval",audit.interval_check(receipt,actual),True)
        for i,(lo,hi) in enumerate(actual):
            eps = Fraction(1,101)
            up = shifted(case,i,eps)
            down = shifted(case,i,-eps)
            upper = (impl.decide(up,start(up)).value-receipt.value)/eps
            lower = (receipt.value-impl.decide(down,start(down)).value)/eps
            if not lower <= lo <= hi <= upper:
                raise AssertionError("Perturbed values violate supporting slope inequalities")


def hedges(impl, seed):
    rng = random.Random(seed)
    for width in (1,2,3,4):
        for _ in range(4):
            delta = tuple(Fraction(rng.randrange(-9,10),3) for _ in range(width))
            shocks = tuple(tuple(rng.randint(-4,4) for i in range(width))
                           for j in range(rng.randint(4,11)))
            limits = tuple(rng.randrange(3) for i in range(width))
            args = delta,shocks,limits,rng.randrange(5),Fraction(3,4)
            equal("enumerated hedge",impl.hedge(*args),oracle.hedge(*args))
    case = draw_case(seed,periods=2)
    delta = midpoint(oracle.exposures(case))
    for method in METHODS:
        args = delta,scenarios(2,method,seed), (2,2),3,Fraction(19,20)
        equal(method,impl.hedge(*args),oracle.hedge(*args))


def scale(impl, seed):
    case = draw_case(seed,periods=1,buckets=24,rate=7)
    w, = case.windows
    case = replace(case,windows=(replace(w,max_levels=4),))
    want = wide_oracle(case)
    start_time = time.perf_counter()
    result = impl.decide(case,start(case))
    elapsed = time.perf_counter()-start_time
    equal("wide price ladder",result,want)
    if elapsed > 5:
        raise AssertionError(f"Wide ladder exceeded 5 seconds ({elapsed:.2f})")
    return elapsed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--target",choices=("submission","oracle"),default="submission")
    parser.add_argument("--seed",type=int,default=731)
    parser.add_argument("--group",choices=("all","auction","slopes","hedge","wide"),default="all")
    args = parser.parse_args()
    impl = importlib.import_module(args.target)
    groups = (("auction",auctions),("slopes",slopes),("hedge",hedges),("wide",scale))
    rows = []
    for label, fn in groups:
        if args.group not in ("all",label):
            continue
        before = time.perf_counter()
        try:
            if label == "wide" and args.target == "oracle":
                class FastOracle:
                    decide = staticmethod(lambda case,state: wide_oracle(case))
                fn(FastOracle,args.seed)
            else:
                fn(impl,args.seed)
        except Exception as err:
            rows.append(dict(group=label,passed=False,error=f"{type(err).__name__}: {err}"))
        else:
            rows.append(dict(group=label,passed=True))
        rows[-1]["seconds"] = round(time.perf_counter()-before,3)
    print(json.dumps(rows,indent=2))
    return int(any(not r["passed"] for r in rows))


if __name__ == "__main__":
    raise SystemExit(main())
