"""Walk-forward VaR and ES diagnostics on nonoverlapping realized horizons."""

from dataclasses import dataclass, replace
import math
from statistics import fmean

from riskforge.market import FACTORS
from riskforge.scenarios import generate, sum_rows, validate_history
from riskforge.valuation import by_desk, desk_pnl, tail, validated_book


@dataclass(frozen=True)
class Forecast:
    origin: int
    realized_through: int
    scenarios: int
    var: float
    es: float
    realized_loss: float

    @property
    def breach(self):
        return self.realized_loss > self.var


@dataclass(frozen=True)
class Coverage:
    forecasts: int
    breaches: int
    breach_rate: float
    expected_breaches: float
    kupiec_lr: float
    kupiec_p_value: float
    mean_es: float
    mean_breach_loss: float | None
    mean_tail_residual: float


def empirical_var(losses, confidence):
    """Use the empirical inverse CDF with a one-based nearest rank."""
    if not 0 < confidence < 1:
        raise ValueError("Backtesting confidence must be in (0, 1)")
    losses = tuple(losses)
    if not losses or any(not math.isfinite(loss) for loss in losses):
        raise ValueError("VaR requires at least one finite loss")
    return sorted(losses)[math.ceil(confidence * len(losses)) - 1]


def portfolio_loss(desks, row):
    return -math.fsum(desk_pnl(desks, row).values())


def walk_forward(trades, history, config, confidence=0.975, lookback=250):
    """At each origin, fit using only earlier rows and evaluate the next horizon."""
    rows = validate_history(history)
    width = len(rows[0])
    if width != len(FACTORS):
        raise ValueError("History width must match the factor catalog")
    if not 0 < confidence < 1:
        raise ValueError("Backtesting confidence must be in (0, 1)")
    if type(config.days) is not int or config.days < 1:
        raise ValueError("Invalid forecast horizon")
    if type(lookback) is not int or lookback < max(2, config.days):
        raise ValueError("Lookback must be at least two days and cover one horizon")
    if len(rows) < lookback + config.days:
        raise ValueError("History does not contain one complete forecast")
    desks = by_desk(validated_book(trades, width))
    forecasts = []
    for origin in range(lookback, len(rows) - config.days + 1, config.days):
        calibration = rows[origin - lookback:origin]
        settings = replace(config, seed=config.seed + origin)
        shocks = generate(calibration, settings)
        losses = tuple(portfolio_loss(desks, scenario) for scenario in shocks)
        horizon_end = origin + config.days
        realized = sum_rows(rows[origin:horizon_end], width)
        forecasts.append(Forecast(
            origin,
            horizon_end - 1,
            len(shocks),
            empirical_var(losses, confidence),
            tail(losses, confidence)[0],
            portfolio_loss(desks, realized),
        ))
    return tuple(forecasts)


def bernoulli_log_likelihood(hits, total, probability):
    misses = total - hits
    log_hits = hits * math.log(probability) if hits else 0.0
    log_misses = misses * math.log1p(-probability) if misses else 0.0
    return log_hits + log_misses


def coverage(forecasts, confidence):
    """Compute unconditional coverage and an ES severity diagnostic."""
    forecasts = tuple(forecasts)
    if not forecasts or not 0 < confidence < 1:
        raise ValueError("Coverage requires forecasts and confidence in (0, 1)")
    total = len(forecasts)
    breaches = tuple(row for row in forecasts if row.breach)
    hits = len(breaches)
    observed = hits / total
    alpha = 1 - confidence
    lr = max(0.0, 2 * (bernoulli_log_likelihood(hits, total, observed)
                       - bernoulli_log_likelihood(hits, total, alpha)))
    # Under the chi-square(1) approximation, survival(x) = erfc(sqrt(x/2)).
    p_value = math.erfc(math.sqrt(lr / 2))
    residuals = (max(row.realized_loss - row.var, 0.0) / alpha - (row.es - row.var)
                 for row in forecasts)
    return Coverage(total, hits, observed, total * alpha, lr, p_value,
                    fmean(row.es for row in forecasts),
                    fmean(row.realized_loss for row in breaches) if breaches else None,
                    fmean(residuals))
