"""
Daily pipeline orchestrator.

Coordinates the full daily extraction: charts scraping + games enrichment.
"""

import time
from datetime import datetime
from typing import Optional

from ..config import CHARTS_RATE_LIMIT, GAMES_RATE_LIMIT, TOTAL_COMBINATIONS
from ..database.charts_snapshot_db import ChartsSnapshotDBManager
from ..database.games_daily_db import GamesDailyDBManager
from .charts_scraper import ChartsScraper
from .games_enricher import GamesEnricher


class DailyPipeline:
    """Orchestrator for daily Roblox charts extraction."""

    def __init__(
        self,
        date: str = None,
        charts_rate: float = CHARTS_RATE_LIMIT,
        games_rate: float = GAMES_RATE_LIMIT,
        verbose: bool = True
    ):
        """
        Initialize daily pipeline.

        Args:
            date: Date to extract (YYYY-MM-DD), defaults to today
            charts_rate: Rate limit for charts API (req/s)
            games_rate: Rate limit for games API (req/s)
            verbose: Print progress messages
        """
        self.date = date or datetime.utcnow().strftime("%Y-%m-%d")
        self.charts_rate = charts_rate
        self.games_rate = games_rate
        self.verbose = verbose

    def log(self, msg: str):
        """Print message if verbose mode is on."""
        if self.verbose:
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"[{timestamp}] {msg}")

    def run(
        self,
        charts_only: bool = False,
        games_only: bool = False,
        max_chart_jobs: int = 0,
        skip_existing_games: bool = True
    ) -> dict:
        """
        Run the full daily extraction pipeline.

        Args:
            charts_only: Only run charts scraping phase
            games_only: Only run games enrichment phase
            max_chart_jobs: Limit chart jobs (0 = all, useful for testing)
            skip_existing_games: Skip games already enriched today

        Returns:
            Summary dict with stats
        """
        start_time = time.time()
        self.log("=" * 60)
        self.log(f"ROBLOX CHARTS DAILY PIPELINE - {self.date}")
        self.log("=" * 60)

        stats = {
            "date": self.date,
            "charts_scraped": 0,
            "charts_failed": 0,
            "unique_games_found": 0,
            "games_enriched": 0,
            "duration_seconds": 0,
        }

        universe_ids = set()

        # Phase 1: Scrape charts
        if not games_only:
            self.log("\n--- PHASE 1: SCRAPING CHARTS ---")
            self.log(f"Target: {TOTAL_COMBINATIONS} combinations")
            self.log(f"Rate limit: {self.charts_rate} req/s")

            scraper = ChartsScraper(
                date=self.date,
                rate_limit=self.charts_rate,
                verbose=self.verbose
            )

            try:
                # Initialize jobs
                scraper.initialize_jobs()

                # Reset any stuck jobs
                scraper.reset_stuck()

                # Scrape pending
                universe_ids = scraper.scrape_all_pending(max_jobs=max_chart_jobs)

                # Get final progress
                progress = scraper.get_progress()
                stats["charts_scraped"] = progress["completed"]
                stats["charts_failed"] = progress["failed"]
                stats["unique_games_found"] = len(universe_ids)

            finally:
                scraper.close()

            self.log(f"\nCharts phase complete: {stats['charts_scraped']} scraped, "
                     f"{stats['charts_failed']} failed")
            self.log(f"Unique games found: {stats['unique_games_found']}")

        # Phase 2: Enrich games
        if not charts_only:
            self.log("\n--- PHASE 2: ENRICHING GAMES ---")
            self.log(f"Rate limit: {self.games_rate} req/s")

            # If we didn't scrape charts, get universe IDs from database
            if games_only or not universe_ids:
                self.log("Fetching universe IDs from existing snapshots...")
                snapshot_db = ChartsSnapshotDBManager()
                universe_ids = snapshot_db.get_universe_ids_for_date(self.date)
                snapshot_db.close()
                self.log(f"Found {len(universe_ids)} unique games in database")
                stats["unique_games_found"] = len(universe_ids)

            if universe_ids:
                enricher = GamesEnricher(
                    date=self.date,
                    rate_limit=self.games_rate,
                    verbose=self.verbose
                )

                try:
                    stats["games_enriched"] = enricher.enrich_games(universe_ids)
                finally:
                    enricher.close()

                self.log(f"\nGames phase complete: {stats['games_enriched']} enriched")
            else:
                self.log("No games to enrich")

        # Summary
        stats["duration_seconds"] = int(time.time() - start_time)

        self.log("\n" + "=" * 60)
        self.log("PIPELINE COMPLETE")
        self.log("=" * 60)
        self.log(f"Date: {stats['date']}")
        self.log(f"Charts scraped: {stats['charts_scraped']}")
        self.log(f"Charts failed: {stats['charts_failed']}")
        self.log(f"Unique games: {stats['unique_games_found']}")
        self.log(f"Games enriched: {stats['games_enriched']}")
        self.log(f"Duration: {stats['duration_seconds'] // 60}m {stats['duration_seconds'] % 60}s")

        return stats

    def get_status(self) -> dict:
        """Get current pipeline status for the date."""
        scraper = ChartsScraper(date=self.date, verbose=False)
        enricher = GamesEnricher(date=self.date, verbose=False)

        try:
            charts_progress = scraper.get_progress()
            games_progress = enricher.get_progress()

            return {
                "date": self.date,
                "charts": charts_progress,
                "games": games_progress,
            }
        finally:
            scraper.close()
            enricher.close()

    def is_done(
        self,
        charts_only: bool = False,
        games_only: bool = False
    ) -> bool:
        """
        Check whether the pipeline has nothing left to do for self.date.

        Charts phase is done when no jobs are pending/in_progress/failed.
        Games phase is done when every universe ID seen in snapshots has a
        row in roblox_games_daily for the date.
        """
        if not games_only:
            scraper = ChartsScraper(date=self.date, verbose=False)
            try:
                charts = scraper.get_progress()
            finally:
                scraper.close()
            charts_remaining = (
                charts.get("pending", 0)
                + charts.get("in_progress", 0)
                + charts.get("failed", 0)
            )
            if charts_remaining > 0:
                return False
            # If we never initialized jobs, total will be 0 — not done.
            if charts.get("total", 0) == 0:
                return False

        if not charts_only:
            snapshot_db = ChartsSnapshotDBManager()
            daily_db = GamesDailyDBManager()
            try:
                all_ids = snapshot_db.get_universe_ids_for_date(self.date)
                existing_ids = daily_db.get_existing_game_ids_for_date(self.date)
            finally:
                snapshot_db.close()
                daily_db.close()
            if not all_ids:
                # Nothing was scraped yet — not done unless we're charts_only.
                return False
            if all_ids - existing_ids:
                return False

        return True

    def run_relentless(
        self,
        charts_only: bool = False,
        games_only: bool = False,
        max_iterations: int = 50,
        backoff_base: float = 30.0,
        backoff_cap: float = 300.0,
    ) -> dict:
        """
        Run the pipeline in a loop, resetting failed/stuck jobs each pass,
        until is_done() returns True (or max_iterations is exhausted).

        Top-level exceptions in run() (Mongo drops, network outages, etc.)
        are caught — the loop sleeps with capped exponential backoff and
        retries. KeyboardInterrupt is allowed to propagate.

        Args:
            charts_only: Only run/finish the charts phase
            games_only: Only run/finish the games phase
            max_iterations: Hard cap to surface permanent failures (0 = unlimited)
            backoff_base: Initial sleep on top-level failure (seconds)
            backoff_cap: Max sleep between iterations (seconds)
        """
        self.log("=" * 60)
        self.log(f"RELENTLESS MODE - {self.date}")
        self.log(f"max_iterations={max_iterations or 'unlimited'}, "
                 f"backoff={backoff_base}s..{backoff_cap}s")
        self.log("=" * 60)

        last_stats = {}
        backoff = backoff_base
        iteration = 0

        while True:
            iteration += 1
            if max_iterations and iteration > max_iterations:
                self.log(f"\n[!] Hit max_iterations={max_iterations} without "
                         f"reaching done state. Stopping.")
                break

            self.log(f"\n--- RELENTLESS ITERATION {iteration} ---")

            # Reset failed/stuck so this iteration can re-pick them up.
            try:
                if not games_only:
                    scraper = ChartsScraper(date=self.date, verbose=self.verbose)
                    try:
                        scraper.reset_stuck()
                        scraper.reset_failed()
                    finally:
                        scraper.close()
                if not charts_only:
                    enricher = GamesEnricher(date=self.date, verbose=self.verbose)
                    try:
                        enricher.reset_stuck()
                        enricher.reset_failed()
                    finally:
                        enricher.close()
            except Exception as e:
                self.log(f"[WARN] Reset step failed (will still attempt run): {e}")

            try:
                last_stats = self.run(
                    charts_only=charts_only,
                    games_only=games_only,
                )
                # Successful run -> reset backoff so a future failure starts small.
                backoff = backoff_base
            except KeyboardInterrupt:
                raise
            except Exception as e:
                self.log(f"[ERROR] Pipeline run raised: {e!r}")
                self.log(f"[ERROR] Sleeping {backoff:.0f}s before retrying...")
                time.sleep(backoff)
                backoff = min(backoff * 2, backoff_cap)
                continue

            # Done check uses authoritative DB state, not run() return values.
            try:
                done = self.is_done(charts_only=charts_only, games_only=games_only)
            except Exception as e:
                self.log(f"[WARN] is_done() check failed: {e!r} — will retry")
                done = False

            if done:
                self.log(f"\n[OK] Pipeline reached done state after "
                         f"{iteration} iteration(s).")
                break

            # Not done but run() didn't raise — short pause before next pass to
            # avoid hammering Roblox if all that's left is failures retrying.
            self.log(f"[..] Not done yet — pausing {backoff_base:.0f}s before next pass.")
            time.sleep(backoff_base)

        return last_stats

    def resume(self) -> dict:
        """
        Resume an interrupted pipeline run.

        Picks up where it left off based on job status.
        """
        self.log("Resuming pipeline...")

        status = self.get_status()
        charts_pending = status["charts"]["pending"]
        games_pending = status["games"]["pending"]

        self.log(f"Charts pending: {charts_pending}")
        self.log(f"Games batches pending: {games_pending}")

        return self.run(
            charts_only=(games_pending == 0 and charts_pending > 0),
            games_only=(charts_pending == 0 and games_pending > 0)
        )


if __name__ == "__main__":
    # Test with a small subset
    pipeline = DailyPipeline()

    print("Current status:")
    status = pipeline.get_status()
    print(f"  Charts: {status['charts']}")
    print(f"  Games: {status['games']}")

    # Run a small test (just 10 chart jobs)
    print("\nRunning test extraction (10 chart jobs)...")
    stats = pipeline.run(max_chart_jobs=10)
    print(f"\nFinal stats: {stats}")
