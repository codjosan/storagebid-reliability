from fractions import Fraction as F
from cases import auction, make, plant
from reliability import Contract


def split(cap=F(1,4)):
    w = auction([3,9],[1,0,1,0],reserve=-10)
    return make(plant(),[w],soc=1,budget=1),Contract(0,1,cap)


def recovery():
    # Discharge now, spend a second close below floor, then refill.
    windows = [auction([p],[1,0],reserve=-10) for p in (10,3,-2)]
    return make(plant(capacity=1),windows,soc=1,budget=2),Contract(1,1,F(0))


def unreachable():
    return make(plant(),[],soc=0,budget=0),Contract(0,1,F(3,8))
