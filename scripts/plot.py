"""Regenerate the README figure from an experiment output directory."""
import argparse
from pathlib import Path
import json
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

parser = argparse.ArgumentParser()
parser.add_argument("--results", type=Path, default=Path("examples/seed42"))
args = parser.parse_args()
root = args.results
plt.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none", "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": "#fafafa", "axes.facecolor": "#fafafa"})
data = pd.read_csv(root / "sessions.csv")
fig, axes = plt.subplots(1, 3, figsize=(12, 4))
for ax, column, label in zip(axes, ["inventory_variance", "spread_capture_per_fill", "pnl_ticks"],
                              ["Time-weighted inventory variance", "Spread capture / unit (ticks)", "Terminal marked P&L (ticks)"]):
    groups = [data[data.strategy == s][column] for s in ["symmetric", "skewed"]]
    ax.boxplot(groups, tick_labels=["Symmetric", "Skewed"], showfliers=False)
    ax.set_title(label, fontsize=10)
    ax.grid(axis="y", alpha=.2)
TITLE = "Market-making strategies · paired synthetic sessions"

fig.suptitle(TITLE, fontsize=15, fontweight="bold")
fig.text(.5, .01, "Synthetic demonstration · seed 42 by default · conditional on model assumptions", ha="center", fontsize=9, color="#555")
fig.tight_layout(rect=[0, .05, 1, .93])
fig.savefig(root / "overview.svg", bbox_inches="tight", metadata={"Date": None})
