#!/usr/bin/env python3
"""
CLI entry point for games-only enrichment.

Usage:
    python run_games_only.py                     # Enrich all games for today
    python run_games_only.py --date 2025-11-28   # Enrich for specific date
"""

import argparse
import sys
from pathlib import Path

# Add project root to path so `charts` package can be imported when running as a script
PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from charts.pipelines.games_enricher import GamesEnricher
from charts.database.charts_snapshot_db import ChartsSnapshotDBManager
from charts.config import GAMES_RATE_LIMIT


def main():
    parser = argparse.ArgumentParser(
        description="Enrich Roblox game details from chart data"
    )

    parser.add_argument(
        "--date",
        help="Date to enrich (YYYY-MM-DD). Defaults to today."
    )

    parser.add_argument(
        "--rate",
        type=float,
        default=GAMES_RATE_LIMIT,
        help=f"Rate limit (req/s). Default: {GAMES_RATE_LIMIT}"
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

    enricher = GamesEnricher(
        date=args.date,
        rate_limit=args.rate,
        verbose=not args.quiet
    )

    try:
        # Status mode
        if args.status:
            progress = enricher.get_progress()
            print(f"\nGames Enrichment Progress for {enricher.date}")
            print("=" * 40)
            print(f"Total batches: {progress['total']:,}")
            print(f"Completed: {progress['completed']:,}")
            print(f"Pending: {progress['pending']:,}")
            print(f"Failed: {progress['failed']:,}")
            return

        # Get universe IDs from chart snapshots
        print(f"Loading universe IDs from chart snapshots for {enricher.date}...")
        snapshot_db = ChartsSnapshotDBManager()
        universe_ids = snapshot_db.get_universe_ids_for_date(enricher.date)
        snapshot_db.close()

        if not universe_ids:
            print("No games found in chart snapshots for this date.")
            print("Run the charts scraper first.")
            sys.exit(1)

        print(f"Found {len(universe_ids):,} unique games to enrich")

        # Enrich
        count = enricher.enrich_games(universe_ids)

        print(f"\nEnriched {count:,} games")

    except KeyboardInterrupt:
        print("\n\nInterrupted by user.")
        sys.exit(130)

    finally:
        enricher.close()


if __name__ == "__main__":
    main()
