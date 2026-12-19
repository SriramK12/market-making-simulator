import argparse
import json
from pathlib import Path
from .simulation import Config, compare, simulate


def main():
    parser = argparse.ArgumentParser(description="Compare synthetic market-making strategies")
    parser.add_argument("--sessions", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--duration", type=float, default=600)
    parser.add_argument("--informed", type=float, default=0.2)
    parser.add_argument("--queue-ahead", type=int, default=3)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    cfg = Config(duration=args.duration, informed_fraction=args.informed, queue_ahead=args.queue_ahead)
    results, report = compare(args.sessions, args.seed, cfg)
    args.output.mkdir(parents=True, exist_ok=True)
    results.to_csv(args.output / "sessions.csv", index=False)
    simulate(cfg, args.seed)[0].to_csv(args.output / "example_path.csv", index=False)
    (args.output / "summary.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
