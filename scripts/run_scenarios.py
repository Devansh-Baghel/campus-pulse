"""Run the six scenario cohorts with a checkpoint after every seed/case."""
import argparse
import json
from pathlib import Path

from engine.contracts import AlgorithmConfig
from engine.evaluation import evaluate, summarize
from engine.scenarios import SCENARIOS, cohort


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', type=int, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if len(set(args.seeds)) != len(args.seeds) or any(s < 31 or s > 2**32 - 1 or 1000 <= s <= 1003 for s in args.seeds):
        parser.error('use unique seeds >= 31, excluding reserved seeds 1000-1003')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = {'kind': 'computed_simulation', 'simulator_version': '0.2.0',
              'exact_paper_reproduction': False, 'seeds': args.seeds,
              'algorithm': AlgorithmConfig().model_dump(mode='json'), 'runs': [], 'summary': {}}
    if args.output.exists():
        raise SystemExit(f'{args.output} already exists; choose a new output path')
    for seed in args.seeds:
        for case in SCENARIOS:
            result['runs'].append({'seed': seed, 'case': case, 'results': evaluate(cohort(case, seed))})
            complete = [r['results'] for r in result['runs'] if r['case'] == case]
            result['summary'][case] = summarize(complete)
            temporary = args.output.with_suffix(args.output.suffix + '.tmp')
            temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
            temporary.replace(args.output)
            print(f'{seed} {case}: {len(result["runs"])}/{len(args.seeds) * len(SCENARIOS)}', flush=True)


if __name__ == '__main__':
    main()
