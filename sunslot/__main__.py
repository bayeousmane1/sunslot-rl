"""Command line entry point for the benchmark and external CSV replays."""

import argparse
import csv
import sys
from pathlib import Path

from .data import read_day
from .export import header
from .experiment import Bundle, benchmark, compare


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m sunslot")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("benchmark", help="fit models, train a policy and evaluate")
    run.add_argument("--out", type=Path, default=Path("out"))
    run.add_argument("--train-days", type=int, default=2048)
    run.add_argument("--test-days", type=int, default=512)
    play = commands.add_parser("replay", help="write hourly decisions to standard output")
    play.add_argument("bundle", type=Path)
    play.add_argument("day", type=Path)
    export = commands.add_parser("export-c", help="emit a standalone C99 header on stdout")
    export.add_argument("bundle", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "benchmark":
            report = benchmark(args.out, args.train_days, args.test_days)
            print("Mean daily utility | Q minus reserve (paired 95% bootstrap interval)")
            for name, result in report["scenarios"].items():
                stats = result["q_minus_reserve"]
                scores = "  ".join(f"{p}={m['score']:.2f}" for p, m in result["means"].items())
                print(f"{name:12} {scores} | {stats['delta']:+.2f}"
                      f" [{stats['low']:+.2f}, {stats['high']:+.2f}]")
        elif args.command == "export-c":
            sys.stdout.write(header(Bundle.load(args.bundle)))
        else:
            day = read_day(args.day)
            histories = compare(day, Bundle.load(args.bundle))
            writer = csv.writer(sys.stdout, lineterminator="\n")
            writer.writerow(("policy", "slot", "battery", "action", "reward", "remaining", "spill"))
            for name, history in histories.items():
                for step in history:
                    writer.writerow((name, step.state.slot, step.state.battery, step.action.name,
                                     step.reward, step.remaining, step.spill))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
