# Market-Making Simulator

An event-driven limit-order-book simulator for studying the tradeoff between inventory risk and spread capture. Includes a price/time-priority matching engine, explicit queue depth, informed order flow, and paired strategy experiments.

![Synthetic experiment results](examples/seed42/overview.svg)

## Run it

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m market_making --sessions 200 --seed 42 --output results
python -m unittest discover -s tests -v
```

The installed `mm-sim` command is equivalent to `python -m market_making`. Windows: activate with `.venv\Scripts\activate`. For the numerical versions used in the checked-in examples, use Python 3.11+ and `pip install -r requirements-reproduce.txt` before installing the package.

## Experiment

Each session uses exponential interarrival times (a homogeneous Poisson process), a noisy reference value, and a 20% informed-flow assumption. An informed arrival observes a jump before the market maker refreshes its quote. Background liquidity sits ahead at the reference price. The maker cancels and replaces its quotes each event, with at most one unit on either side. All positions are marked to the terminal fair value.

Symmetric quoting centers on the observed reference value. Inventory-skewed quoting shifts the reservation price by `-skew * inventory`. Quotes remain passive relative to the background book. Buy and sell exposure are disabled at the position bounds. Market orders sweep resting liquidity in price/time order; unfilled flow is discarded.

Both strategies consume the same exogenous random stream in each paired session. Inventory variance is time-weighted, spread capture uses the maker's observed reference at the fill, and P&L includes inventory marking and configurable per-unit fees. Prices and P&L are in **ticks**, not dollars. The report bootstraps paired session P&L differences to estimate uncertainty in the mean.

## Seed 42 demonstration

| Metric, averaged over 200 synthetic sessions | Symmetric | Inventory-skewed |
| --- | ---: | ---: |
| Time-weighted inventory variance | 96.70 | 15.85 |
| Spread captured per filled unit, ticks | 2.000 | 1.911 |
| Terminal marked P&L, ticks | 1,247.52 | 1,288.43 |

The paired mean P&L difference is **+40.91 ticks**, with a 90% bootstrap interval of **[-55.75, 137.44]**. This experiment does not establish a reliable profitability advantage. See [the exact report](examples/seed42/summary.json) and [per-session results](examples/seed42/sessions.csv).

## Configuration and outputs

```bash
python -m market_making --sessions 50 --duration 300 --informed .35 --queue-ahead 5
```

For other assumptions use `Config` directly:

```python
from market_making import Config, compare
sessions, report = compare(200, seed=42, config=Config(skew=.1, fee_per_unit=.05))
```

The CLI writes `sessions.csv`, `example_path.csv`, and `summary.json`. To regenerate the README chart, install `matplotlib>=3.9` and run `python scripts/plot.py --results results`.

## Scope and assumptions

This is a newly implemented independent research prototype. The bundled data are synthetic; there is no exchange feed or public-volume calibration in this version. Queue depth, jump dynamics, instantaneous quote refresh, full cancellation of background liquidity, and terminal marking are modeling assumptions. There is no latency, hidden liquidity, maker rebate model, or execution validation. Real-world or historical resume metrics are not reproduced by these examples.

The matching engine is reusable independently of the synthetic arrival model. Tests cover price/time priority, partial fills, crossing orders, cancellation, accounting identities, position limits, and a zero-skew paired control.
