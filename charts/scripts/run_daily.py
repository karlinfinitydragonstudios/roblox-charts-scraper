#!/usr/bin/env python3
"""
CLI entry point for daily Roblox charts extraction.

Usage:
    python run_daily.py                          # Run full pipeline for today
    python run_daily.py --date 2025-11-28        # Run for specific date
    python run_daily.py --charts-only            # Only scrape charts
    python run_daily.py --games-only             # Only enrich games
    python run_daily.py --status                 # Check progress
    python run_daily.py --resume                 # Resume interrupted run
    python run_daily.py --test 10                # Test with 10 chart jobs
"""

import argparse
import sys
from pathlib import Path

# Add project root to path so `charts` package can be imported when running as a script
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from charts.pipelines.daily_pipeline import DailyPipeline
from charts.config import TOTAL_COMBINATIONS, CHARTS_RATE_LIMIT, GAMES_RATE_LIMIT


def main():
    parser = argparse.ArgumentParser(
        description="Roblox Charts Daily Extraction Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                      Run full pipeline for today
  %(prog)s --date 2025-11-28    Run for specific date
  %(prog)s --charts-only        Only scrape chart rankings
  %(prog)s --games-only         Only enrich game details
  %(prog)s --status             Check current progress
  %(prog)s --resume             Resume interrupted pipeline
  %(prog)s --test 10            Test mode with 10 chart jobs
        """
    )

    parser.add_argument(
        "--date",
        help="Date to scrape (YYYY-MM-DD). Defaults to today."
    )

    parser.add_argument(
        "--charts-rate",
        type=float,
        default=CHARTS_RATE_LIMIT,
        help=f"Charts API rate limit (req/s). Default: {CHARTS_RATE_LIMIT}"
    )

    parser.add_argument(
        "--games-rate",
        type=float,
        default=GAMES_RATE_LIMIT,
        help=f"Games API rate limit (req/s). Default: {GAMES_RATE_LIMIT}"
    )

    parser.add_argument(
        "--charts-only",
        action="store_true",
        help="Only run charts scraping phase"
    )

    parser.add_argument(
        "--games-only",
        action="store_true",
        help="Only run games enrichment phase"
    )

    parser.add_argument(
        "--status",
        action="store_true",
        help="Show current pipeline status and exit"
    )

    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume an interrupted pipeline run"
    )

    parser.add_argument(
        "--test",
        type=int,
        metavar="N",
        help="Test mode: only process N chart jobs"
    )

    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress progress output"
    )

    parser.add_argument(
        "--relentless",
        action="store_true",
        help="Loop until the pipeline reaches done state. Resets failed/stuck "
             "jobs each pass and survives top-level errors with backoff."
    )

    parser.add_argument(
        "--max-iterations",
        type=int,
        default=50,
        help="Cap on relentless iterations (0 = unlimited). Default: 50"
    )

    args = parser.parse_args()

    # Create pipeline
    pipeline = DailyPipeline(
        date=args.date,
        charts_rate=args.charts_rate,
        games_rate=args.games_rate,
        verbose=not args.quiet
    )

    # Status mode
    if args.status:
        status = pipeline.get_status()
        print(f"\nPipeline Status for {status['date']}")
        print("=" * 40)

        charts = status["charts"]
        print(f"\nCharts Scraping:")
        print(f"  Total combinations: {TOTAL_COMBINATIONS:,}")
        print(f"  Completed: {charts['completed']:,} ({charts['completed']/TOTAL_COMBINATIONS*100:.1f}%)")
        print(f"  Pending: {charts['pending']:,}")
        print(f"  Failed: {charts['failed']:,}")
        print(f"  In Progress: {charts['in_progress']:,}")

        games = status["games"]
        print(f"\nGames Enrichment:")
        print(f"  Total batches: {games['total']:,}")
        print(f"  Completed: {games['completed']:,}")
        print(f"  Pending: {games['pending']:,}")
        print(f"  Failed: {games['failed']:,}")

        return

    # Resume mode
    if args.resume:
        stats = pipeline.resume()
        return

    # Test mode
    max_jobs = args.test if args.test else 0

    if args.test:
        print(f"\n*** TEST MODE: Processing only {args.test} chart jobs ***\n")

    # Relentless mode — loop until done or max iterations exhausted.
    if args.relentless:
        if args.test:
            print("[!] --test is ignored in --relentless mode.")
        try:
            pipeline.run_relentless(
                charts_only=args.charts_only,
                games_only=args.games_only,
                max_iterations=args.max_iterations,
            )
        except KeyboardInterrupt:
            print("\n\nRelentless run interrupted by user.")
            print("Re-run with --relentless to continue.")
            sys.exit(130)
        return

    # Run pipeline
    try:
        stats = pipeline.run(
            charts_only=args.charts_only,
            games_only=args.games_only,
            max_chart_jobs=max_jobs
        )

        # Exit with error code if there were failures
        if stats["charts_failed"] > 0:
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\nPipeline interrupted by user.")
        print("Run with --resume to continue from where you left off.")
        sys.exit(130)


if __name__ == "__main__":
    main()
