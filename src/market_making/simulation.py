"""Paired Monte Carlo experiments on a deliberately simplified synthetic market."""
from dataclasses import dataclass, asdict, replace
import numpy as np
import pandas as pd
from .book import OrderBook


@dataclass(frozen=True)
class Config:
    duration: float = 600.0
    arrival_rate: float = 2.0
    informed_fraction: float = 0.2
    volatility: float = 0.8  # fair-value ticks per sqrt(second)
    half_spread: int = 2
    skew: float = 0.15  # reservation-price ticks per inventory unit
    position_limit: int = 40
    fee_per_unit: float = 0.0  # ticks
    queue_ahead: int = 3

    def __post_init__(self):
        values = [self.duration, self.arrival_rate, self.informed_fraction,
                  self.volatility, self.skew, self.fee_per_unit]
        if not np.isfinite(values).all() or self.duration <= 0 or self.arrival_rate <= 0:
            raise ValueError("finite parameters and positive duration/rate required")
        if not 0 <= self.informed_fraction <= 1 or min(self.volatility, self.skew, self.fee_per_unit) < 0:
            raise ValueError("invalid probability, volatility, skew, or fee")
        if any(not isinstance(v, int) for v in [self.half_spread, self.position_limit, self.queue_ahead]):
            raise ValueError("spread, limit, queue depth must be integers")
        if self.half_spread < 1 or self.position_limit < 1 or self.queue_ahead < 0:
            raise ValueError("invalid spread, inventory limit, or queue depth")


def simulate(config=Config(), seed=42):
    rng = np.random.default_rng(seed)
    book = OrderBook()
    time, fair, inventory, cash = 0.0, 10000.0, 0, 0.0
    rows = []
    while True:
        dt = rng.exponential(1 / config.arrival_rate)
        if time + dt > config.duration:
            # Mark terminal inventory after the final remaining price increment.
            fair = max(100.0, fair + rng.normal(0, config.volatility * np.sqrt(config.duration - time)))
            break
        time += dt
        fair = max(100.0, fair + rng.normal(0, config.volatility * np.sqrt(dt)))
        # Independent event marks are always consumed, preserving paired streams.
        informed = rng.random() < config.informed_fraction
        random_buy = rng.random() < 0.5
        size = int(rng.integers(1, 10))
        signal = rng.normal(0, 3)
        side = ("buy" if signal > 0 else "sell") if informed else ("buy" if random_buy else "sell")
        fair = max(100.0, fair + signal) if informed else fair
        # The market maker sees the pre-signal value. Informed traders see the jump.
        observed = fair - signal if informed else fair
        center = int(round(observed - config.skew * inventory))
        bid, ask = max(1, center - config.half_spread), max(2, center + config.half_spread)
        book.cancel_owner("maker")
        book.cancel_owner("background")
        base = int(round(observed))
        bid = min(bid, base + config.half_spread - 1)
        ask = max(ask, base - config.half_spread + 1)
        # Queue ahead at the reference best; maker improving price gains priority.
        if config.queue_ahead:
            book.limit("background", "buy", base - config.half_spread, config.queue_ahead)
            book.limit("background", "sell", base + config.half_spread, config.queue_ahead)
        if inventory < config.position_limit:
            book.limit("maker", "buy", bid, 1)
        if inventory > -config.position_limit:
            book.limit("maker", "sell", ask, 1)
        fills = book.market("flow", side, size)
        captured, units = 0.0, 0
        for fill in fills:
            if fill.maker != "maker":
                continue
            signed = fill.quantity if fill.maker_side == "buy" else -fill.quantity
            inventory += signed
            cash -= signed * fill.price + config.fee_per_unit * fill.quantity
            captured += (observed - fill.price) * signed
            units += fill.quantity
        rows.append({"time": time, "dt": dt, "fair": fair, "inventory": inventory,
                     "cash": cash, "equity": cash + inventory * fair,
                     "fills": units, "spread_capture": captured})
    frame = pd.DataFrame(rows)
    # Time-weighted inventory moments, including the last unfilled interval.
    times = np.r_[0.0, frame.time.to_numpy() if len(frame) else [], config.duration]
    positions = np.r_[0.0, frame.inventory.to_numpy() if len(frame) else []]
    weights = np.diff(times) / config.duration
    mean_inventory = float(weights @ positions)
    variance = float(weights @ (positions - mean_inventory) ** 2)
    filled = int(frame.fills.sum()) if len(frame) else 0
    capture = float(frame.spread_capture.sum()) if len(frame) else 0.0
    summary = {"seed": seed, "inventory_variance": variance, "fills": filled,
               "spread_capture_per_fill": capture / filled if filled else 0.0,
               "terminal_inventory": inventory, "pnl_ticks": cash + inventory * fair}
    return frame, summary


def compare(sessions=200, seed=42, config=Config()):
    if sessions < 2:
        raise ValueError("at least two sessions required")
    rows = []
    for i in range(sessions):
        for strategy, cfg in [("symmetric", replace(config, skew=0)), ("skewed", config)]:
            _, result = simulate(cfg, seed + i)
            rows.append({"strategy": strategy, **result})
    results = pd.DataFrame(rows)
    means = results.groupby("strategy").mean(numeric_only=True).drop(columns="seed")
    paired = results.pivot(index="seed", columns="strategy", values="pnl_ticks")
    differences = (paired.skewed - paired.symmetric).to_numpy()
    rng = np.random.default_rng(seed + 100000)
    bootstrap = rng.choice(differences, (2000, sessions)).mean(axis=1)
    report = {"data_source": "synthetic", "config": asdict(config), "sessions": sessions,
              "means": means.to_dict(orient="index"),
              "paired_mean_pnl_difference_ticks": float(differences.mean()),
              "paired_mean_pnl_difference_90pct_bootstrap_interval": np.quantile(bootstrap, [0.05, 0.95]).tolist()}
    return results, report
