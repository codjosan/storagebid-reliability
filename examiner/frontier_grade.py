"""Validate exact efficient vertices by independent primal replay and segment bounds."""
import argparse
import importlib
from dataclasses import replace
from fractions import Fraction as F

from reliability_grade import suite, support
from reliability import exact, forward, Contract
from cases import auction, plant, make


def frontier_reference(case, contract):
    safe = support(case,contract,None)
    best = support(case,contract,0)
    def interval(a,b):
        if a[1] == b[1]:
            return [a]
        slope = (b[0]-a[0])/(b[1]-a[1])
        hit = support(case,contract,slope)
        if hit[0]-slope*hit[1] == a[0]-slope*a[1]:
            return [a,b]
        return interval(a,hit)[:-1]+interval(hit,b)
    return tuple((risk,cash,policy) for cash,risk,policy in interval(safe,best))


def narrow():
    w = auction([1,7,15],[1000001,0,1,0,1,0],reserve=-1)
    return make(plant(),[w],soc=1,budget=1),Contract(0,1,F(1,3))


def verify(case,contract,rows):
    if not isinstance(rows,tuple) or not rows:
        raise ValueError("Expected nonempty tuple of vertices")
    for risk,cash,policy in rows:
        if not exact(risk) or not exact(cash):
            raise ValueError("Exact coordinates required")
        if forward(case,contract,policy) != (cash,risk):
            raise ValueError("Vertex witness mismatch")
    for row,price in ((rows[0],None),(rows[-1],0)):
        cash,risk,_ = support(case,contract,price)
        if row[:2] != (risk,cash):
            raise ValueError("Incorrect endpoint")
    previous = None
    for (p,v,_),(q,w,_) in zip(rows,rows[1:]):
        if not p < q or not v < w:
            raise ValueError("Dominated or duplicate vertex")
        price = F(w-v,q-p)
        if previous is not None and price >= previous:
            raise ValueError("Segment prices must strictly decrease")
        cash,risk,_ = support(case,contract,price)
        if cash-price*risk != v-price*p:
            raise ValueError("Missing efficient vertex between certified endpoints")
        previous = price


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--reference",action="store_true")
    p.add_argument("--seed",type=int,default=731)
    args = p.parse_args()
    fn = frontier_reference if args.reference else importlib.import_module("submission").frontier
    examples = list(suite(args.seed))
    for name,(case,contract) in [("narrow segment",narrow()),*examples[5:]]:
        rows = fn(case,contract)
        verify(case,contract,rows)
        print(name,len(rows))


if __name__ == "__main__":
    main()
