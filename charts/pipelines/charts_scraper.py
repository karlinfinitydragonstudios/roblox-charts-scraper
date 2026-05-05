"""
Charts scraper pipeline component.

Scrapes all chart combinations for a given date with rate limiting and resumability.
"""

import time
from typing import Set, Optional
from datetime import datetime

from ..config import CHARTS, DEVICES, COUNTRIES, CHARTS_RATE_LIMIT
from ..api.charts_api import ChartsAPI
from ..database.charts_snapshot_db import ChartsSnapshotDBManager
from ..database.scrape_jobs_db import ChartsJobsDBManager


class ChartsScraper:
    """Scraper for Roblox chart rankings."""

    def __init__(
        self,
        date: str = None,
        rate_limit: float = CHARTS_RATE_LIMIT,
        verbose: bool = True
    ):
        """
        Initialize charts scraper.

        Args:
            date: Date to scrape (YYYY-MM-DD), defaults to today
            rate_limit: Requests per second
            verbose: Print progress messages
        """
        self.date = date or datetime.utcnow().strftime("%Y-%m-%d")
        self.rate_limit = rate_limit
        self.verbose = verbose

        self.api = ChartsAPI()
        self.snapshot_db = ChartsSnapshotDBManager()
        self.jobs_db = ChartsJobsDBManager()

    def log(self, msg: str):
        """Print message if verbose mode is on."""
        if self.verbose:
            print(msg)

    def initialize_jobs(self) -> int:
        """
        Create job entries for all chart combinations.

        Returns:
            Number of jobs created
        """
        self.log(f"Initializing jobs for {self.date}...")

        jobs = []
        for sort_id in CHARTS:
            for device, _ in DEVICES:
                for country, _ in COUNTRIES:
                    jobs.append({
                        "date": self.date,
                        "sort_id": sort_id,
                        "device": device,
                        "country": country,
                    })

        created = self.jobs_db.bulk_create_jobs(jobs)
        self.log(f"Created {created} new jobs (total combinations: {len(jobs)})")
        return created

    def scrape_single(
        self,
        sort_id: str,
        device: str,
        country: str
    ) -> Set[int]:
        """
        Scrape a single chart combination.

        Args:
            sort_id: Chart identifier
            device: Device filter
            country: Country code

        Returns:
            Set of universe IDs found in this chart

        Raises:
            Exception: On API or database errors
        """
        job_key = ChartsJobsDBManager.create_job_key(self.date, sort_id, device, country)
        start_time = time.perf_counter()

        self.jobs_db.mark_in_progress(job_key)

        try:
            snapshot = self.api.fetch_chart(sort_id, device, country, self.date)
            snapshot_id = self.snapshot_db.upsert_snapshot(snapshot)

            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            universe_ids = snapshot.get_universe_ids()

            self.jobs_db.mark_completed(
                job_key,
                snapshot_id,
                len(universe_ids),
                elapsed_ms
            )

            return universe_ids

        except Exception as e:
            self.jobs_db.mark_failed(job_key, str(e))
            raise

    def scrape_all_pending(self, max_jobs: int = 0) -> Set[int]:
        """
        Scrape all pending jobs with rate limiting.

        Args:
            max_jobs: Maximum jobs to process (0 = all)

        Returns:
            Set of all unique universe IDs found
        """
        pending = self.jobs_db.get_pending_jobs(self.date, limit=max_jobs)
        total_pending = len(pending)

        if total_pending == 0:
            self.log("No pending jobs found")
            return set()

        self.log(f"Processing {total_pending} pending jobs at {self.rate_limit} req/s...")
        self.log(f"Estimated time: {total_pending / self.rate_limit / 60:.1f} minutes")

        all_universe_ids = set()
        completed = 0
        failed = 0
        delay = 1.0 / self.rate_limit

        for i, job in enumerate(pending):
            sort_id = job["sort_id"]
            device = job["device"]
            country = job["country"]

            try:
                ids = self.scrape_single(sort_id, device, country)
                all_universe_ids.update(ids)
                completed += 1

                if self.verbose and (completed % 100 == 0 or completed == total_pending):
                    progress = self.jobs_db.get_progress(self.date)
                    pct = progress["completed"] / progress["total"] * 100
                    self.log(
                        f"[{progress['completed']}/{progress['total']}] "
                        f"{pct:.1f}% complete | "
                        f"{len(all_universe_ids)} unique games found"
                    )

            except Exception as e:
                failed += 1
                if self.verbose:
                    self.log(f"[FAIL] {sort_id}/{device}/{country}: {e}")

            # Rate limiting
            if i < total_pending - 1:
                time.sleep(delay)

        self.log(f"\nCompleted: {completed}, Failed: {failed}")
        self.log(f"Total unique games found: {len(all_universe_ids)}")

        return all_universe_ids

    def get_progress(self) -> dict:
        """Get current scraping progress."""
        return self.jobs_db.get_progress(self.date)

    def reset_failed(self) -> int:
        """Reset failed jobs to pending."""
        count = self.jobs_db.reset_failed_jobs(self.date)
        self.log(f"Reset {count} failed jobs to pending")
        return count

    def reset_stuck(self) -> int:
        """Reset stuck in_progress jobs to pending."""
        count = self.jobs_db.reset_in_progress_jobs(self.date)
        self.log(f"Reset {count} stuck jobs to pending")
        return count

    def close(self):
        """Close database connections."""
        self.snapshot_db.close()
        self.jobs_db.close()


if __name__ == "__main__":
    # Quick test - scrape just a few combinations
    scraper = ChartsScraper()

    # Initialize jobs
    scraper.initialize_jobs()

    # Check progress
    progress = scraper.get_progress()
    print(f"Progress: {progress}")

    # Scrape a small batch for testing
    print("\nScraping first 10 pending jobs...")
    ids = scraper.scrape_all_pending(max_jobs=10)
    print(f"Found {len(ids)} unique games")

    scraper.close()
