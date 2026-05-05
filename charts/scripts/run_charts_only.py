#!/usr/bin/env python3
"""
CLI entry point for charts-only scraping.

Usage:
    python run_charts_only.py                    # Scrape all charts for today
    python run_charts_only.py --date 2025-11-28  # Scrape for specific date
    python run_charts_only.py --limit 100        # Scrape only 100 combinations
    python run_charts_only.py --reset-failed     # Reset failed jobs and retry
"""

import argparse
import sys
from pathlib import Path

# Add project root to path so `charts` package can be imported when running as a script
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from charts.pipelines.charts_scraper import ChartsScraper
from charts.config import TOTAL_COMBINATIONS, CHARTS_RATE_LIMIT


def main():
    parser = argparse.ArgumentParser(
        description="Scrape Roblox chart rankings"
    )

    parser.add_argument(
        "--date",
        help="Date to scrape (YYYY-MM-DD). Defaults to today."
    )

    parser.add_argument(
        "--rate",
        type=float,
        default=CHARTS_RATE_LIMIT,
        help=f"Rate limit (req/s). Default: {CHARTS_RATE_LIMIT}"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Maximum number of chart combinations to scrape (0 = all)"
    )

    parser.add_argument(
        "--reset-failed",
        action="store_true",
        help="Reset failed jobs to pending before starting"
    )

    parser.add_argument(
        "--reset-stuck",
        action="store_true",
        help="Reset stuck in_progress jobs to pending"
    )

    parser.add_argument(
        "--status",
        action="store_true",
        help="Show progress and exit"
    )

    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress progress output"
    )

    args = parser.parse_args()

    scraper = ChartsScraper(
        date=args.date,
        rate_limit=args.rate,
        verbose=not args.quiet
    )

    try:
        # Status mode
        if args.status:
            progress = scraper.get_progress()
            print(f"\nCharts Scraping Progress for {scraper.date}")
            print("=" * 40)
            print(f"Total combinations: {TOTAL_COMBINATIONS:,}")
            print(f"Completed: {progress['completed']:,} ({progress['completed']/TOTAL_COMBINATIONS*100:.1f}%)")
            print(f"Pending: {progress['pending']:,}")
            print(f"Failed: {progress['failed']:,}")
            print(f"In Progress: {progress['in_progress']:,}")
            return

        # Initialize jobs
        scraper.initialize_jobs()

        # Reset if requested
        if args.reset_failed:
            scraper.reset_failed()
        if args.reset_stuck:
            scraper.reset_stuck()

        # Scrape
        universe_ids = scraper.scrape_all_pending(max_jobs=args.limit)

        # Final stats
        progress = scraper.get_progress()
        print(f"\nFinal Progress:")
        print(f"  Completed: {progress['completed']:,}")
        print(f"  Failed: {progress['failed']:,}")
        print(f"  Unique games found: {len(universe_ids):,}")

        if progress['failed'] > 0:
            sys.exit(1)

    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        print("Run again to resume from where you left off.")
        sys.exit(130)

    finally:
        scraper.close()


if __name__ == "__main__":
    main()
