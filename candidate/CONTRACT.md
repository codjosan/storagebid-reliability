# StorageBid | Candidate contract

The three public APIs live in submission.py. You may add Python modules and tests. Use Python 3.11+ and the standard library. Public support modules form the stable market and audit contract. Run `python -B -m unittest discover -s tests -q` for the supplied infrastructure and `python -B check_submission.py` for five candidate acceptance examples. Run `python -B study.py --seed 17` after implementing all three APIs.

## Auction state and information

Time is discrete. State holds the next window index, inventory in internal energy lots, remaining lifetime throughput in lots and an integer pair proportional to the prior probabilities of normal and tight market conditions. All public inputs, initial priors and the model of future prices are known. Future observations and the realized latent regime are unavailable at bid time. In each window submit one bid. Then observe both price bucket k and the call flag a, collect cash, update inventory, observe the regime transition only probabilistically, and bid again. Reserve calls are public even when no reserve was offered.

Each regime has an emission row with a common total. Slot 2k+a gives the count for bucket k and call a. Multiply prior regime weights by the two relevant counts. Normalize their sum for the joint signal probability. Conditional on the posterior regime, transition to tight with probabilities transition[0]/100 and transition[1]/100 respectively. signals() performs this exact update. Signals with zero posterior-predictive mass impose no physical constraints. Their grid entries still count toward the global shape of a submitted bid.

## Bid, ledger and value

Submit Bid(reserve,curve). The first field is 0 or 1. The curve is a tuple of signed integer internal lots, one for each ascending price bucket. Negative means buy to charge. The tuple must be nondecreasing, use at most max_levels distinct quantities and have each entry between minus rate and plus rate. The single reserve decision is shared by all buckets. Positive capacity premium is paid on every outcome for reserve=1. A call forces one extra discharge lot. Capacity may be offered without deliverable headroom only if every reachable branch is feasible under its actual call flag. There is no separate prequalification check.

On a reachable branch let q be the accepted base quantity and r the offered reserve. Next inventory is soc-q-r*a, inclusive of zero and capacity. Throughput is abs(q)+r*a, bounded by both rate and remaining budget. Deduct throughput from the lifetime budget. Negative base quantities consume charge_ticks purchased at the grid price per lot. Positive base quantities and reserve delivery each sell discharge_ticks per lot. Cash equals signed grid ticks times the clearing price, plus r times reserve_price, less throughput times the sum of window fee and wear. Opposite base and reserve schedules settle separately. At maturity collect salvage*soc-shortfall*max(0,final_target-soc). All quantities refer to one window, with no discounting. Inactive energy lots do not decay.

Maximize expected total future cash including terminal settlement. Return Decision(value,bid) with exact rational value. At a tie use the lexicographically smallest (reserve, curve) including entries for impossible price buckets. At maturity return Decision(terminal value,None). Support rational prices after shifts and arbitrary valid states handed to decide. An idle bid is always feasible.

## Directional sensitivities

For window h shift every price in its grid by a common real amount x, holding emissions, reserve premiums, transitions and terminal terms fixed. Let V(x) be the reoptimized initial value. exposures(case) returns a tuple indexed by h of exact (left derivative at zero, right derivative at zero) pairs. Results are signed grid ticks. Left means lim as e decreases to zero of (V(0)-V(-e))/e. Each marginal direction may have a different optimal policy. Intervals are marginal summaries, with no assertion that all their endpoints can be attained at once. The forward auditor independently enumerates a candidate policy's cash distribution and expected metered grid ticks.

## Hedge objective

A strip hedge lot contributes one unit of sensitivity. delta is a sequence of rational sensitivities, and each scenario is an equally weighted row of signed integer strip shocks. For a signed integer lot vector l, scenario loss is minus the dot product of delta+l and that row. For every i, abs(l[i]) <= limits[i], and sum(abs(l)) <= gross. Minimize ES, then mean loss, then gross lots used, then the signed lexicographic lot tuple. Return (tuple(lots), exact ES, exact mean loss). ES averages the worst (1-confidence)*N observations, taking a fraction of the last atom when necessary. Signed profits may produce negative ES. The hedge API accepts 0 <= confidence < 1, nonempty rectangular scenarios and at least one strip; all inputs supplied for grading are valid. Avoid exporting float approximations.

Small dense workloads use up to four strips. The timed sparse stress workload has ten strips, up to four lots per strip, one nonzero per scenario and a binding gross cap. The wide auction workload has a single window, 24 price buckets, rate seven, and up to four distinct levels. Small multiwindow auctions may have sparse supports, exact ties and nearly persistent regimes.

## Research outputs

Report two seeded studies. study.py maps each window to a delivery strip and uses the midpoint of its sensitivity interval for a local linear hedge. Five scenario families share a seeded synthetic power-strip history. scenarios() rounds ten times the simulated quote changes into integer shock ticks. The scenario-hedge ES is therefore in tenths of the standard desk quote cash scale. The desk report separately fits ten-day, floating-point quote shocks, applies horizon adjustments and stress scaling, and backtests the linear book. The physical ES is computed from the full chronological auction cash law. Interpret and label the three metrics in their respective units and horizons. For one-period block draws the block method samples the first observation of sampled blocks, so it does not capture multi-day serial dependence in that experiment.

Include exact analytical examples, tests, elapsed timings and the hardware used. Explain what changes after reoptimization. Include enough information to reproduce each finding offline.
