## Operator instructions

Use Python 3.11+ and the standard library.  

Place the frozen candidate folder beside examiner/. Restore supplied support modules from the original handout, retaining submission.py,  tests and research outputs. Run these commands from the archive root. Repeat the four seeded commands on both private seeds as well. Each examiner program returns nonzero on failure. Apply a 120-second supervisor timeout per seeded command (evaluate.py can also be run per group). The five- and twelve-second original scale targets still apply to the corresponding timed calculations.

~~~sh
python -B examiner/evaluate.py --seed 731
python -B examiner/strip_benchmark.py --seed 731
python -B examiner/reliability_grade.py --seed 731
 
~~~

For installation checks run evaluate.py with --target oracle, and the other three programs with --reference. Run examiner/selfcheck.py and examiner/test_reliability.py for independent small-enumeration and mutation checks. Candidate infrastructure tests run from candidate/ with python -B -m unittest discover -s tests. The five original public submission checks require the candidate implementation. The reused RiskForge risk and replay code operates on synthetic power-strip data.

## Scoring

| Component | Points | Award criteria |
|---|---:|---|

| Original bidding engine | 15 | 10 exact causal bids, values and replay across seeds; 5 wide bid within time |

| Exact single-cap solver | 25 | 10 for feasible pathwise ledger and root weights; 10 for tight optimality certificates; 5 for correct infeasible witnesses |

 
| Price sensitivities | 10 | Exact left and right envelope slopes, forward energy interval and rational-shift checks |

| Integer hedge | 15 | 10 dense exact risk and mean tie-breaking across five scenarios; 5 sparse exact result within time |

| Quantitative evidence | 10 | 4 for two reconciled seeded studies; 3 for conditional-cap and path-dependence counterexamples; 3 for dual proof, timing and support-call measurements |

Score each row's subcriteria across public and private seeds.  

Document failed groups and the first failing seed. The original price sensitivities and hedge still refer to the unconstrained asset. 

 

 Candidates can run check_reliability.py from their handout after implementing the reliability APIs.
