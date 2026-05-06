#!/usr/bin/env python3
"""
Production entry point: daily Roblox charts pipeline with email notifications.

Wraps DailyPipeline.run_relentless with start/end/error emails via Microsoft
Graph. Notifier failures are swallowed inside notifier.py — they never abort
the scrape.

Task Scheduler invokes this through devops/run-relentless.ps1. For ad-hoc
local runs without notifications, use charts.scripts.run_daily directly.
"""

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from charts.pipelines.daily_pipeline import DailyPipeline
from charts.config import CHARTS_RATE_LIMIT, GAMES_RATE_LIMIT
from charts.notifier import notify_start, notify_end, notify_error


def main():
    parser = argparse.ArgumentParser(
        description="Roblox charts daily pipeline with email notifications"
    )
    parser.add_argument("--date", help="YYYY-MM-DD, defaults to today UTC")
    parser.add_argument("--charts-rate", type=float, default=CHARTS_RATE_LIMIT)
    parser.add_argument("--games-rate", type=float, default=GAMES_RATE_LIMIT)
    parser.add_argument("--charts-only", action="store_true")
    parser.add_argument("--games-only", action="store_true")
    parser.add_argument(
        "--relentless",
        action="store_true",
        help="Use run_relentless instead of run (recommended in production)"
    )
    parser.add_argument("--max-iterations", type=int, default=50)
    parser.add_argument("--quiet", action="store_true")

    args = parser.parse_args()

    pipeline = DailyPipeline(
        date=args.date,
        charts_rate=args.charts_rate,
        games_rate=args.games_rate,
        verbose=not args.quiet,
    )
    date = pipeline.date

    notify_start(date)

    try:
        if args.relentless:
            stats = pipeline.run_relentless(
                charts_only=args.charts_only,
                games_only=args.games_only,
                max_iterations=args.max_iterations,
            )
        else:
            stats = pipeline.run(
                charts_only=args.charts_only,
                games_only=args.games_only,
            )
    except KeyboardInterrupt:
        # User-initiated abort — don't email.
        print("\nAborted by user.")
        sys.exit(130)
    except BaseException as exc:
        notify_error(date, exc)
        raise

    notify_end(date, stats or {})


if __name__ == "__main__":
    main()
