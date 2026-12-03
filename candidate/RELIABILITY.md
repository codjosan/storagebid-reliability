# Reliability mandate

The original auction, price sensitivity and hedge APIs remain part of the assessment. Add reliable(case, contract) and frontier(case, contract) to submission.py. Use the public dataclasses and forward auditor in reliability.py. Inputs satisfy 0 <= floor,target <= capacity and 0 <= cap <= 1. A contract target is independent of the plant's terminal buy-out target.

## Pathwise event

A bidding episode fails if either of two events occurs. First, inventory closes strictly below floor at the end of two successive auctions. Second, terminal inventory lies strictly below target. A recovery after two bad closes does not extinguish the breach. Initial inventory is not an auction close. At zero horizon only the terminal test applies. Count the union once. The contract imposes an unconditional probability cap at inception. A conditional breach probability at an intermediate node may exceed cap. The original cash ledger and terminal settlement still apply, even in failed episodes.

Policies may use only observed market state, a streak flag 0/1/2, and the initial lottery outcome. Flag 2 is absorbing. At inception you may sample one of at most two complete deterministic policies, independently of market outcomes. Keep that draw for the whole episode. Publish exact weights rather than sampling when reporting the result.

## Single-cap certificate

Maximize expected cash over feasible mixtures. Return a reliability.Certificate. For feasible cases supply mixture cash V, failure probability p, nonnegative rational price lambda and one or two positive-weight Components summing to one. Each component maps exactly its own reachable nonterminal Nodes to feasible Bids. The root starts at Node(start(case),0). Different component policies may act differently at the same public node. Any valid maximizing witness is acceptable.

Let H(lambda) be the unconstrained maximum of cash minus lambda times failure probability over all causal policies. The examiner requires V = H(lambda) + lambda*cap and lambda*(cap-p) = 0. At frontier corners multiple prices may work. If cap is infeasible, set feasible=False, price=None and give one unit-weight deterministic policy attaining the smallest possible failure probability. Among equally safe policies maximize expected cash. A witness with p>cap alone is insufficient. All probabilities, cash coordinates, shadow prices and weights must be int or fractions.Fraction.

## All-cap frontier

frontier(case,contract) must recover the same complete efficient frontier for every value of contract.cap when floor and target are unchanged. Return a tuple of (failure, cash, policy_dict) vertices ordered by increasing failure probability. The first point minimizes failure then maximizes cash. The last maximizes cash then minimizes failure. Return one point if they coincide. Remove collinear interior points. Each point carries one reachable deterministic witness. Between consecutive points the best mixed cash is the linear interpolation. The function must identify every breakpoint exactly, including segments narrower than one millionth in probability. The examiner replays every vertex and tests the supporting line for every segment.

## Deliverable

Add a section to REPORT.md giving the envelope and root lottery for a public case, a numerical counterexample to imposing the root cap after every observation, and a path pair that needs the streak flag. Include your argument for strong duality and why two initial policies suffice in this finite model. Explain how you find and certify breakpoints without assuming any lower bound on their spacing. State the observed runtime and number of support-line optimizations for one three-window seed. A single shadow price or a sampled grid of cap values cannot certify the full frontier.
