import unittest
import numpy as np
from market_making import OrderBook, Config, simulate, compare


class BookTests(unittest.TestCase):
    def test_price_time_priority_partial_fill_and_sweep(self):
        book = OrderBook()
        book.limit("first", "sell", 101, 2)
        book.limit("second", "sell", 101, 3)
        book.limit("higher", "sell", 102, 4)
        fills = book.market("taker", "buy", 6)
        self.assertEqual([(f.maker, f.quantity) for f in fills], [("first", 2), ("second", 3), ("higher", 1)])
        self.assertEqual(book.levels["sell"][102][0].quantity, 3)

    def test_crossing_limit_residual_and_cancellation(self):
        book = OrderBook()
        book.limit("seller", "sell", 100, 2)
        fills = book.limit("buyer", "buy", 101, 5)
        self.assertEqual(sum(f.quantity for f in fills), 2)
        self.assertEqual(book.levels["buy"][101][0].quantity, 3)
        book.cancel_owner("buyer")
        self.assertIsNone(book.best("buy"))

    def test_cash_inventory_accounting_and_limits(self):
        cfg = Config(duration=100, position_limit=3, fee_per_unit=.1)
        path, result = simulate(cfg, 17)
        self.assertTrue((path.inventory.abs() <= 3).all())
        np.testing.assert_allclose(path.equity, path.cash + path.inventory * path.fair)
        self.assertAlmostEqual(path.cash.iloc[-1] + path.inventory.iloc[-1] * path.fair.iloc[-1], path.equity.iloc[-1])
        self.assertTrue(np.isfinite(result["pnl_ticks"]))
        np.testing.assert_allclose(path.inventory.diff().fillna(path.inventory.iloc[0]).abs(), path.fills)

    def test_reproducibility_and_zero_skew_control(self):
        cfg = Config(duration=20, skew=0)
        results, _ = compare(3, 10, cfg)
        for column in ["pnl_ticks", "inventory_variance", "fills"]:
            wide = results.pivot(index="seed", columns="strategy", values=column)
            np.testing.assert_allclose(wide.skewed, wide.symmetric)

    def test_empty_event_session_and_validation(self):
        _, result = simulate(Config(duration=1e-12), 42)
        self.assertEqual(result["fills"], 0)
        self.assertEqual(result["pnl_ticks"], 0)
        with self.assertRaises(ValueError):
            Config(informed_fraction=1.1)
        with self.assertRaises(ValueError):
            OrderBook().market("x", "buy", 0)


if __name__ == "__main__":
    unittest.main()
