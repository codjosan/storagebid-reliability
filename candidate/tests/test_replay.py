from dataclasses import asdict
import unittest

from riskforge import Report, Tape, Trade
from riskforge.replay import (
    Amendment, Breach, Limits, canonical_json, decode_event,
    evaluate_limits, read_events, replay,
)


class ReplayTests(unittest.TestCase):
    def setUp(self):
        rows = ((-2,), (2,))
        self.tape = Tape((10,), frozenset({0}), rows, rows)
        self.trade = Trade("position", "rates", ((0, 3),))
        self.limits = Limits(5, (("rates", 4),))

    def test_replay_limit_and_receipt(self):
        events = (Amendment(1, (self.trade,)), Amendment(2, removes=("position",)))
        first, second = replay(self.tape, events, 0.5, self.limits)
        self.assertEqual(first.breaches, (Breach("portfolio", "all", 5, 6),
                                          Breach("desk", "rates", 4, 6)))
        self.assertFalse(second.breaches)
        self.assertNotEqual(first.fingerprint, second.fingerprint)
        self.assertEqual(len(first.fingerprint), 64)
        self.assertEqual((first, second), tuple(replay(self.tape, events, 0.5, self.limits)))

    def test_sequence_gap_detected_when_reading_next_receipt(self):
        receipts = replay(self.tape, (Amendment(1, (self.trade,)), Amendment(3)),
                          0.5, self.limits)
        self.assertEqual(next(receipts).sequence, 1)
        with self.assertRaisesRegex(ValueError, "Expected sequence 2"):
            next(receipts)

    def test_json_roundtrip(self):
        event = Amendment(1, (self.trade,))
        line = canonical_json(asdict(event))
        self.assertEqual(decode_event(line), event)
        self.assertEqual(list(read_events(("", line, "  "))), [event])

    def test_invalid_jsonl_reports_line_number(self):
        with self.assertRaisesRegex(ValueError, "Line 2"):
            list(read_events(("", '{"sequence": 1, "upserts": [3], "removes": []}')))

    def test_limit_comparison_keeps_hedges_signed(self):
        report = Report(5, 5, 5, 5, {"rates": 8, "hedge": -3})
        limits = Limits(5, (("hedge", 2), ("rates", 8), ("empty-desk", 0)))
        self.assertEqual(evaluate_limits(report, limits), ())

    def test_invalid_limit_rejected(self):
        with self.assertRaises(ValueError):
            Limits(3, (("rates", 2), ("rates", 4)))
        with self.assertRaises(ValueError):
            Limits(float("inf"))
