"""Trade event replay with sequence validation, limits and deterministic receipts."""

from dataclasses import asdict, dataclass
import hashlib
import json
import math

from riskforge import Engine, Report, Trade
from riskforge.portfolio import reference_book, scaled_trade


@dataclass(frozen=True)
class Amendment:
    sequence: int
    upserts: tuple[Trade, ...] = ()
    removes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Limits:
    portfolio: float
    desks: tuple[tuple[str, float], ...] = ()

    def __post_init__(self):
        if not math.isfinite(self.portfolio) or self.portfolio < 0:
            raise ValueError("Portfolio limit must be finite and nonnegative")
        seen = set()
        for desk, threshold in self.desks:
            if not desk or desk in seen or not math.isfinite(threshold) or threshold < 0:
                raise ValueError("Invalid desk limit")
            seen.add(desk)


@dataclass(frozen=True)
class Breach:
    scope: str
    name: str
    limit: float
    value: float


@dataclass(frozen=True)
class Receipt:
    sequence: int
    fingerprint: str
    report: Report
    breaches: tuple[Breach, ...]


def evaluate_limits(report, limits):
    breaches = []
    if report.stressed_metric > limits.portfolio:
        breaches.append(Breach("portfolio", "all", limits.portfolio, report.stressed_metric))
    for desk, threshold in sorted(limits.desks):
        value = report.desk_contributions.get(desk, 0.0)
        if value > threshold:
            breaches.append(Breach("desk", desk, threshold, value))
    return tuple(breaches)


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def event_digest(previous, event):
    payload = canonical_json({"previous": previous, "event": asdict(event)})
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def decode_trade(value):
    required = {"trade_id", "desk", "delta", "gamma"}
    if not isinstance(value, dict) or value.keys() != required:
        raise ValueError("Invalid trade schema")
    delta = value["delta"]
    gamma = value["gamma"]
    if (not isinstance(delta, list) or not isinstance(gamma, list)
            or any(not isinstance(term, list) or len(term) != 2 for term in delta)
            or any(not isinstance(term, list) or len(term) != 3 for term in gamma)):
        raise ValueError("Invalid coefficient schema")
    for term in delta + gamma:
        if type(term[-1]) not in (int, float) or not math.isfinite(term[-1]):
            raise ValueError("Invalid coefficient value")
    return Trade(value["trade_id"], value["desk"],
                 tuple(tuple(term) for term in delta), tuple(tuple(term) for term in gamma))


def decode_event(line):
    value = json.loads(line)
    required = {"sequence", "upserts", "removes"}
    if not isinstance(value, dict) or value.keys() != required:
        raise ValueError("Invalid amendment schema")
    if (type(value["sequence"]) is not int or value["sequence"] < 1
            or not isinstance(value["upserts"], list)
            or not isinstance(value["removes"], list)
            or any(not isinstance(item, str) for item in value["removes"])):
        raise ValueError("Invalid amendment fields")
    return Amendment(value["sequence"], tuple(decode_trade(trade) for trade in value["upserts"]),
                     tuple(value["removes"]))


def read_events(lines):
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            yield decode_event(line)
        except ValueError as error:
            raise ValueError(f"Line {line_number}: {error}") from error


def replay(tape, events, confidence, limits, engine_factory=Engine):
    """Fail at the first sequence or input error and yield one receipt per event."""
    engine = engine_factory(tape, confidence)
    digest = "0" * 64
    for expected, event in enumerate(events, 1):
        if type(event.sequence) is not int or event.sequence != expected:
            raise ValueError(f"Expected sequence {expected}, got {event.sequence}")
        digest = event_digest(digest, event)
        engine.apply(event.upserts, event.removes)
        report = engine.report()
        yield Receipt(expected, digest, report, evaluate_limits(report, limits))


def sample_events():
    """Includes a desk transfer, trade cancellation, and reinstatement."""
    original = reference_book()
    rates, option, hedge = original[0], original[4], original[6]
    return (
        Amendment(1, original),
        Amendment(2, (scaled_trade(rates, 2.4),)),
        Amendment(3, (scaled_trade(option, 1.8, "macro"),)),
        Amendment(4, removes=(hedge.trade_id,)),
        Amendment(5, (hedge, scaled_trade(rates, 0.8))),
    )
