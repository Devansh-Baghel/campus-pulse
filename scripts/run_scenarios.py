"""Run the six scenario cohorts with a checkpoint after every seed/case."""
import argparse
import json
from pathlib import Path

from engine.checkpoints import completed_units, new_result
from engine.evaluation import evaluate, summarize
from engine.scenarios import SCENARIOS, cohort


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--seeds', type=int, nargs='+', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--resume', action='store_true', help='Resume a compatible checkpoint at --output')
    args = parser.parse_args(argv)
    if len(set(args.seeds)) != len(args.seeds) or any(s < 31 or s > 2**32 - 1 or 1000 <= s <= 1003 for s in args.seeds):
        parser.error('use unique seeds >= 31, excluding reserved seeds 1000-1003')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = {**new_result(), 'seeds': args.seeds}
    completed = set()
    if args.resume:
        if not args.output.is_file():
            parser.error('--resume requires an existing checkpoint')
        try:
            result = json.loads(args.output.read_text(encoding='utf-8'))
            if result.get('seeds') != args.seeds:
                raise ValueError('Checkpoint seeds must match exactly, including order')
            completed = completed_units(result, args.seeds, SCENARIOS)
        except (ValueError, TypeError, AttributeError) as exc:
            parser.error(str(exc))
    elif args.output.exists():
        raise SystemExit(f'{args.output} already exists; choose a new output path')
    for seed in args.seeds:
        for case in SCENARIOS:
            if (seed, case) in completed:
                continue
            result['runs'].append({'seed': seed, 'case': case, 'results': evaluate(cohort(case, seed))})
            complete = [r['results'] for r in result['runs'] if r['case'] == case]
            result['summary'][case] = summarize(complete)
            temporary = args.output.with_suffix(args.output.suffix + '.tmp')
            temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
            temporary.replace(args.output)
            print(f'{seed} {case}: {len(result["runs"])}/{len(args.seeds) * len(SCENARIOS)}', flush=True)


if __name__ == '__main__':
    main()
