import argparse
import json
from pathlib import Path

from engine.evaluation import benchmark


def main():
    parser = argparse.ArgumentParser(description="Run computed research comparisons, never published constants")
    parser.add_argument("command", choices=["benchmark"])
    parser.add_argument("--seeds", type=int, nargs="+", default=[1], help="Use 1 through 30 for the full evaluation")
    parser.add_argument("--output", type=Path, default=Path("output/benchmark.json"))
    args = parser.parse_args()
    result = benchmark(args.seeds)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(result['runs'])} computed run(s) to {args.output}")


if __name__ == "__main__":
    main()
