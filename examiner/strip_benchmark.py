"""Exact sparse-strip stress benchmark. Runnable independently of the small-case grader."""
import argparse
import importlib
import json
import random
import sys
import time
from fractions import Fraction
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"candidate"))


def problem(seed,width=10):
    rng = random.Random(seed)
    rows = []
    delta = []
    limits = []
    for i in range(width):
        delta.append(Fraction(rng.randint(3,9)*(-1)**i, 2))
        limits.append(rng.randint(2,4))
        for shock in (-rng.randint(2,6),rng.randint(2,7),rng.randint(1,3)):
            row = [0]*width
            row[i] = shock
            rows.append(tuple(row))
    rng.shuffle(rows)
    return tuple(delta),tuple(rows),tuple(limits),width+1,Fraction(13,16)


def sparse_oracle(delta,shocks,limits,gross,confidence):
    n = len(shocks)
    alphabet = [[] for _ in delta]
    for row in shocks:
        entries = [(i,v) for i,v in enumerate(row) if v]
        if len(entries) != 1:
            raise ValueError("Sparse benchmark needs one shock per row")
        i,v = entries[0]
        alphabet[i].append(v)
    knots = set()
    tables = []
    for d,cap,column in zip(delta,limits,alphabet):
        choices = []
        for lot in range(-cap,cap+1):
            losses = tuple(-(d+lot)*v for v in column)
            knots.update(losses)
            choices.append((lot,losses,sum(losses)))
        tables.append(choices)
    best = None
    for threshold in sorted(knots):
        entries = {0:(0,0,())}
        for choices in tables:
            after = {}
            prepared = [(lot,sum(max(0,x-threshold) for x in losses),total)
                        for lot,losses,total in choices]
            for used,(excess,total,prefix) in entries.items():
                for lot,marginal,loss in prepared:
                    budget = used+abs(lot)
                    if budget <= gross:
                        key = excess+marginal,total+loss,prefix+(lot,)
                        if budget not in after or key < after[budget]:
                            after[budget] = key
            entries = after
        for used,(excess,total,lots) in entries.items():
            es = threshold + excess/(n*(1-confidence))
            key = es,total/n,used,lots
            if best is None or key < best:
                best = key
    return best[3],best[0],best[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed",type=int,default=301)
    parser.add_argument("--reference",action="store_true")
    args = parser.parse_args()
    inputs = problem(args.seed)
    expected = sparse_oracle(*inputs)
    fn = sparse_oracle if args.reference else importlib.import_module("submission").hedge
    before = time.perf_counter()
    actual = fn(*inputs)
    elapsed = time.perf_counter()-before
    ok = actual == expected and elapsed <= 12
    print(json.dumps(dict(correct=actual==expected,seconds=elapsed,passed=ok)))
    return int(not ok)


if __name__ == "__main__":
    raise SystemExit(main())
