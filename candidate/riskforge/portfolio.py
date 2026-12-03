"""Synthetic dispatch desk's linear hedge inventory."""
from riskforge import Trade


def reference_book():
    return tuple(Trade(f"forward-{i}", "forward", ((i, (-1)**i*(i+1)),))
                 for i in range(12))


def scaled_trade(trade, multiplier, desk=None):
    return Trade(trade.trade_id, desk or trade.desk,
                 tuple((i, multiplier*x) for i, x in trade.delta),
                 tuple((i, j, multiplier*x) for i, j, x in trade.gamma))
