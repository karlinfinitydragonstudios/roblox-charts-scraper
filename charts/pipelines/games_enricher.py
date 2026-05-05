"""
Games enricher pipeline component.

Fetches detailed game data for all unique games found in charts.
"""

import time
from typing import Set, List
from datetime import datetime

from ..config import GAMES_BATCH_SIZE, GAMES_RATE_LIMIT
from ..api.games_api import GamesAPI
from ..database.games_daily_db import GamesDailyDBManager
from ..database.games_master_db import GamesMasterDBManager
from ..database.scrape_jobs_db import GamesJobsDBManager


class GamesEnricher:
    """Enricher for game details."""

    def __init__(
        self,
        date: str = None,
        rate_limit: float = GAMES_RATE_LIMIT,
        verbose: bool = True
    ):
        """
        Initialize games enricher.

        Args:
            date: Date to enrich (YYYY-MM-DD), defaults to today
            rate_limit: Requests per second
            verbose: Print progress messages
        """
        self.date = date or datetime.utcnow().strftime("%Y-%m-%d")
        self.rate_limit = rate_limit
        self.verbose = verbose

        self.api = GamesAPI()
        self.daily_db = GamesDailyDBManager()
        self.master_db = GamesMasterDBManager()
        self.jobs_db = GamesJobsDBManager()

    def log(self, msg: str):
        """Print message if verbose mode is on."""
        if self.verbose:
            print(msg)

    def create_batches(self, universe_ids: Set[int]) -> List[List[int]]:
        """
        Split universe IDs into batches of GAMES_BATCH_SIZE.

        Args:
            universe_ids: Set of universe IDs

        Returns:
            List of batches (each batch is a list of up to 100 IDs)
        """
        ids_list = sorted(universe_ids)  # Sort for deterministic batching
        return [
            ids_list[i:i + GAMES_BATCH_SIZE]
            for i in range(0, len(ids_list), GAMES_BATCH_SIZE)
        ]

    def initialize_batch_jobs(self, universe_ids: Set[int]) -> int:
        """
        Create batch job entries for all games.

        Args:
            universe_ids: Set of universe IDs to enrich

        Returns:
            Number of batch jobs created
        """
        batches = self.create_batches(universe_ids)

        self.log(f"Creating {len(batches)} batch jobs for {len(universe_ids)} games...")

        created = 0
        for batch_num, batch_ids in enumerate(batches):
            self.jobs_db.create_batch_job(self.date, batch_num, batch_ids)
            created += 1

        return created

    def enrich_batch(self, batch_number: int, universe_ids: List[int]) -> int:
        """
        Enrich a single batch of games.

        Args:
            batch_number: Batch number for tracking
            universe_ids: List of universe IDs in this batch

        Returns:
            Number of games successfully enriched
        """
        job_key = GamesJobsDBManager.create_job_key(self.date, batch_number)
        start_time = time.perf_counter()

        self.jobs_db.mark_in_progress(job_key)

        try:
            games = self.api.fetch_games_batch(universe_ids, self.date)

            # Store in daily collection
            self.daily_db.bulk_upsert_games(games)

            # Update master collection
            self.master_db.bulk_upsert_from_daily(games)

            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            self.jobs_db.mark_completed(job_key, elapsed_ms)

            return len(games)

        except Exception as e:
            self.jobs_db.mark_failed(job_key, str(e))
            raise

    def enrich_games(self, universe_ids: Set[int]) -> int:
        """
        Enrich all games with rate limiting.

        Args:
            universe_ids: Set of universe IDs to enrich

        Returns:
            Total number of games enriched
        """
        if not universe_ids:
            self.log("No games to enrich")
            return 0

        # Filter out games we already have for today
        existing_ids = self.daily_db.get_existing_game_ids_for_date(self.date)
        new_ids = universe_ids - existing_ids

        if not new_ids:
            self.log(f"All {len(universe_ids)} games already enriched for {self.date}")
            return 0

        self.log(f"Need to enrich {len(new_ids)} games ({len(existing_ids)} already done)")

        batches = self.create_batches(new_ids)
        total_batches = len(batches)
        delay = 1.0 / self.rate_limit

        self.log(f"Processing {total_batches} batches at {self.rate_limit} req/s...")
        self.log(f"Estimated time: {total_batches / self.rate_limit / 60:.1f} minutes")

        total_enriched = 0
        failed_batches = 0

        for batch_num, batch_ids in enumerate(batches):
            try:
                count = self.enrich_batch(batch_num, batch_ids)
                total_enriched += count

                if self.verbose and ((batch_num + 1) % 10 == 0 or batch_num == total_batches - 1):
                    pct = (batch_num + 1) / total_batches * 100
                    self.log(
                        f"[{batch_num + 1}/{total_batches}] "
                        f"{pct:.1f}% complete | "
                        f"{total_enriched} games enriched"
                    )

            except Exception as e:
                failed_batches += 1
                if self.verbose:
                    self.log(f"[FAIL] Batch {batch_num}: {e}")

            # Rate limiting
            if batch_num < total_batches - 1:
                time.sleep(delay)

        self.log(f"\nCompleted: {total_batches - failed_batches} batches, Failed: {failed_batches}")
        self.log(f"Total games enriched: {total_enriched}")

        return total_enriched

    def enrich_pending_batches(self) -> int:
        """
        Process any pending batch jobs (for resuming).

        Returns:
            Total number of games enriched
        """
        pending = self.jobs_db.get_pending_batches(self.date)

        if not pending:
            self.log("No pending batch jobs")
            return 0

        self.log(f"Resuming {len(pending)} pending batches...")

        total_enriched = 0
        delay = 1.0 / self.rate_limit

        for i, job in enumerate(pending):
            try:
                count = self.enrich_batch(job["batch_number"], job["universe_ids"])
                total_enriched += count
            except Exception as e:
                self.log(f"[FAIL] Batch {job['batch_number']}: {e}")

            if i < len(pending) - 1:
                time.sleep(delay)

        return total_enriched

    def get_progress(self) -> dict:
        """Get current enrichment progress."""
        return self.jobs_db.get_progress(self.date)

    def reset_failed(self) -> int:
        """Reset failed batch jobs to pending."""
        count = self.jobs_db.reset_failed_jobs(self.date)
        self.log(f"Reset {count} failed batch jobs to pending")
        return count

    def reset_stuck(self) -> int:
        """Reset stuck in_progress batch jobs to pending."""
        count = self.jobs_db.reset_in_progress_jobs(self.date)
        self.log(f"Reset {count} stuck batch jobs to pending")
        return count

    def close(self):
        """Close database connections."""
        self.daily_db.close()
        self.master_db.close()
        self.jobs_db.close()


if __name__ == "__main__":
    # Quick test
    enricher = GamesEnricher()

    # Test with a few game IDs
    test_ids = {920587237, 3508322461, 6701277882, 7018190066, 245662005}
    print(f"Testing with {len(test_ids)} games...")

    count = enricher.enrich_games(test_ids)
    print(f"Enriched {count} games")

    enricher.close()
