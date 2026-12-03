"""Synthetic changes in twelve successive power-delivery strip quotations."""
from dataclasses import dataclass
from random import Random
import math


@dataclass(frozen=True)
class Factor:
    name: str
    horizon: int
    hour: int


FACTORS = tuple(Factor(f"strip_{i:02d}", (10, 20, 40)[i//4], 2*i) for i in range(12))
REDUCED = frozenset((0, 2, 4, 6, 8, 10))


def generate_history(seed, days, stressed=False):
    if type(days) is not int or days < 2:
        raise ValueError("Need two or more days")
    rng = Random(seed)
    scarce = False
    changes = []
    for day in range(days):
        chance = (0.70 if scarce else 0.06) * (1.25 if stressed else 1)
        scarce = rng.random() < chance
        level = rng.gauss(0, 2 if scarce else 1)
        slope = rng.gauss(0, 0.7)
        renewable = rng.gauss(0, 1.5)
        spike = rng.expovariate(0.15) if scarce else 0
        row = []
        for f in FACTORS:
            solar = max(0, math.sin(math.pi*(f.hour-6)/12))
            evening = max(0, 1-abs(f.hour-18)/5)
            shift = level + slope*(f.hour-11)/11 - solar*renewable + evening*spike
            row.append(shift + rng.gauss(0, 0.45))
        changes.append(tuple(row))
    return tuple(changes)
