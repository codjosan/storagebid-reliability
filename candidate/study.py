"""End-to-end diagnostic for the completed candidate. Run from candidate/."""
import argparse
import json
from audit import distribution_es, interval_check, replay
from fractions import Fraction
from market_model import draw_case, start
from risk_bridge import comparison, desk_report, midpoint
import submission


def study(impl, seed):
    case = draw_case(seed,periods=3)
    root = impl.decide(case,start(case))
    receipt = replay(case,lambda c,s: impl.decide(c,s).bid)
    if root.value != receipt.value:
        raise ValueError("Forward policy value and initial bid valuation disagree")
    slopes = impl.exposures(case)
    if not interval_check(receipt,slopes):
        raise ValueError("Dispatch sensitivity outside reported envelope")
    delta = midpoint(slopes)
    methods = comparison(delta,impl.hedge,seed)
    return {
        "seed":seed,
        "auction_value":str(root.value),
        "root_bid":dict(reserve=root.bid.reserve,curve=root.bid.curve),
        "physical_loss_es95":str(distribution_es(receipt.leaves,Fraction(19,20))),
        "sensitivity_intervals":[[str(a),str(b)] for a,b in slopes],
        "expected_grid_ticks":[str(x) for x in receipt.expected_grid],
        "hedges_by_method":methods,
        "desk_risk_in_credit_units":desk_report(delta,methods[0]["lots"],seed),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed",type=int,default=17)
    args = parser.parse_args()
    print(json.dumps(study(submission,args.seed),indent=2))


if __name__ == "__main__":
    main()
