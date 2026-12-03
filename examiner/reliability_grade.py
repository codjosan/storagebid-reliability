"""Audit a submitted primal policy and independently bound its objective from above."""
import argparse
import importlib
import sys
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path
from random import Random

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"candidate"))
from market_model import draw_case
from reliability import Contract, audit
from reliability_cases import recovery, split, unreachable
from reliable_oracle import support


def check(impl,case,contract):
    cert = impl.reliable(case,contract)
    cash,fail = audit(case,contract,cert)
    if cert.feasible:
        best,prob,_ = support(case,contract,cert.price)
        upper = best + cert.price*(contract.cap-prob)
        if upper != cash:
            raise ValueError(f"Dual gap {upper-cash}")
    else:
        best,prob,_ = support(case,contract,None)
        if (best,prob) != (cash,fail):
            raise ValueError("Invalid minimum-risk optimum")
    return cert


def suite(seed):
    yield "binding mixture",split()
    yield "loose cap",split(F(1))
    yield "frontier vertex",split(F(1,2))
    yield "unconditional strict cap",split(F(0))
    yield "near vertex",split(F(1,2)-F(1,10**12+39))
    yield "absorbing first passage",recovery()
    yield "impossible obligation",unreachable()
    rng = Random(seed)
    for i in range(6):
        case = draw_case(rng.randrange(2**31),periods=2+i%2,buckets=2,rate=1)
        # Lower terminal penalties expose actual revenue/reliability tradeoffs.
        case = replace(case,plant=replace(case.plant,shortfall=i%3,salvage=1))
        yield f"seeded {i}",(case,Contract(1+i%2,1+i%3,F(rng.randrange(1,8),9)))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--seed",type=int,default=731)
    p.add_argument("--reference",action="store_true")
    args = p.parse_args()
    impl = importlib.import_module("reliable_oracle" if args.reference else "submission")
    for label,(case,contract) in suite(args.seed):
        cert = check(impl,case,contract)
        print(label,cert.feasible,cert.cash,cert.failure)


if __name__ == "__main__":
    main()
