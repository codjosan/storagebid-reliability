"""Power strip hedge workflow. Forward hedges are marked in the same price units."""
from dataclasses import asdict
from fractions import Fraction

from riskforge import Trade
from riskforge.backtest import coverage, walk_forward
from riskforge.market import FACTORS, REDUCED, generate_history
from riskforge.replay import Amendment, Limits, replay
from riskforge.scenarios import METHODS, ScenarioConfig, build_tape, generate


def scenarios(width, method, seed, draws=40):
    if not 1 <= width <= len(FACTORS):
        raise ValueError("Choose between one and twelve strips")
    history = generate_history(seed, 120)
    rows = generate(history, ScenarioConfig(method,count=draws,days=1,seed=seed+1))
    # The integer-tick convention applies identically to every method.
    return tuple(tuple(round(x*10) for x in row[:width]) for row in rows)


def midpoint(slopes):
    return tuple(Fraction(left+right, 2) for left,right in slopes)


def trades(delta, lots):
    if len(delta) != len(lots):
        raise ValueError("Asset and hedge strips must align")
    asset = Trade("battery", "physical", tuple((i,float(x)) for i,x in enumerate(delta)))
    forwards = Trade("forward-hedge", "hedging", tuple((i,float(x)) for i,x in enumerate(lots)))
    return asset, forwards


def comparison(delta, hedge_fn, seed, draws=40):
    width = len(delta)
    limits = (2,)*width
    gross = 3
    summaries = []
    for method in METHODS:
        shocks = scenarios(width,method,seed,draws)
        lots, es, mean = hedge_fn(delta,shocks,limits,gross,Fraction(19,20))
        summaries.append(dict(method=method, lots=lots, es=str(es), mean=str(mean)))
    return summaries


def desk_report(delta, lots, seed):
    history = generate_history(seed,150)
    stressed = generate_history(seed+1,150,stressed=True)
    config = ScenarioConfig("student-t", count=100, days=10, seed=seed+2)
    tape = build_tape(tuple(f.horizon for f in FACTORS),REDUCED,history,stressed,config)
    asset, forwards = trades(delta, lots)
    events = (Amendment(1,(asset,)), Amendment(2,(forwards,)))
    receipts = list(replay(tape,events,0.95,Limits(100000)))
    forecasts = walk_forward((asset, forwards),history,config,0.95,lookback=60)
    return {
        "before": asdict(receipts[0].report),
        "after": asdict(receipts[1].report),
        "amendment_digest": receipts[1].fingerprint,
        "coverage": asdict(coverage(forecasts,0.95)),
    }
