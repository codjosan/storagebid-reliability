import unittest

from riskforge import Trade
from riskforge.backtest import Forecast, coverage, empirical_var, walk_forward
from riskforge.market import FACTORS, generate_history
from riskforge.portfolio import reference_book
from riskforge.scenarios import ScenarioConfig


class BacktestTests(unittest.TestCase):
    def test_empirical_var_discrete_rank(self):
        self.assertEqual(empirical_var([8, 2, 1, 3], 0.75), 3)
        self.assertEqual(empirical_var([8, 2, 1, 3], 0.751), 8)

    def test_exact_forecast_known_before_realization(self):
        def row(value):
            return (value,) + (0,) * (len(FACTORS) - 1)

        history = tuple(row(x) for x in (-1, -2, -3, -4, -5, -6))
        forecasts = walk_forward([Trade("a", "desk", ((0, 1),))], history,
                                 ScenarioConfig("historical", count=10, days=2),
                                 0.5, lookback=4)
        forecast, = forecasts
        self.assertEqual((forecast.origin, forecast.realized_through, forecast.scenarios), (4, 5, 3))
        self.assertEqual((forecast.var, forecast.realized_loss), (5, 11))
        self.assertAlmostEqual(forecast.es, 19 / 3)

    def test_later_rows_do_not_change_earlier_forecast(self):
        rows = generate_history(12, 110)
        config = ScenarioConfig("gaussian", count=40, days=5)
        shorter = walk_forward(reference_book(), rows[:100], config, lookback=80)
        longer = walk_forward(reference_book(), rows, config, lookback=80)
        self.assertEqual(shorter, longer[:len(shorter)])
        self.assertTrue(all(left.realized_through < right.origin
                            for left, right in zip(longer, longer[1:])))

    def test_coverage_all_breaches_and_no_breaches(self):
        breach = Forecast(20, 29, 100, 5, 10, 15)
        covered = Forecast(20, 29, 100, 5, 10, 5)
        all_breaches = coverage([breach] * 5, 0.9)
        no_breaches = coverage([covered] * 5, 0.9)
        self.assertEqual(all_breaches.breach_rate, 1)
        self.assertEqual(all_breaches.mean_breach_loss, 15)
        self.assertGreater(all_breaches.kupiec_lr, 0)
        self.assertEqual(no_breaches.breach_rate, 0)
        self.assertIsNone(no_breaches.mean_breach_loss)
        self.assertAlmostEqual(no_breaches.mean_tail_residual, -5)

    def test_underpowered_windows_are_rejected(self):
        with self.assertRaises(ValueError):
            walk_forward(reference_book(), generate_history(1, 75),
                         ScenarioConfig("historical"), lookback=70)
        with self.assertRaises(ValueError):
            coverage([], 0.95)

