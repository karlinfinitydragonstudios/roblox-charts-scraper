"""
MongoDB database managers for scraping job tracking.

Enables resumable scraping by tracking progress of each chart/game batch.
"""

from pymongo import MongoClient, ASCENDING, DESCENDING, UpdateOne
from pymongo.errors import ConnectionFailure
from typing import Optional, Dict, List
from dotenv import load_dotenv
import os
from datetime import datetime

load_dotenv()


class ChartsJobsDBManager:
    """Manager class for roblox_charts_scrape_jobs collection."""

    def __init__(self):
        """Initialize MongoDB connection."""
        self.connection_string = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        self.database_name = os.getenv('ROBLOX_DATABASE_NAME', 'roblox_games')
        self.collection_name = 'roblox_charts_scrape_jobs'

        self.client = None
        self.db = None
        self.collection = None

        self.connect()

    def connect(self):
        """Establish connection to MongoDB."""
        try:
            self.client = MongoClient(self.connection_string)
            self.client.admin.command('ping')

            self.db = self.client[self.database_name]
            self.collection = self.db[self.collection_name]

            # Create indexes
            self.collection.create_index([("job_key", ASCENDING)], unique=True)
            self.collection.create_index([("date", ASCENDING), ("status", ASCENDING)])
            self.collection.create_index([("date", ASCENDING), ("sort_id", ASCENDING)])

            print(f"[OK] Connected to MongoDB: {self.database_name}.{self.collection_name}")

        except ConnectionFailure as e:
            print(f"[FAIL] Failed to connect to MongoDB: {e}")
            raise

    def close(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()

    @staticmethod
    def create_job_key(date: str, sort_id: str, device: str, country: str) -> str:
        """Generate job key."""
        return f"{date}_{sort_id}_{device}_{country}"

    def create_job(self, date: str, sort_id: str, device: str, country: str) -> str:
        """
        Create a new scraping job entry (if not exists).

        Returns job_key.
        """
        job_key = self.create_job_key(date, sort_id, device, country)

        self.collection.update_one(
            {"job_key": job_key},
            {
                "$setOnInsert": {
                    "job_key": job_key,
                    "date": date,
                    "sort_id": sort_id,
                    "device": device,
                    "country": country,
                    "status": "pending",
                    "error_message": None,
                    "retry_count": 0,
                    "games_found": 0,
                    "snapshot_id": None,
                    "started_at": None,
                    "completed_at": None,
                    "duration_ms": None,
                    "created_at": datetime.utcnow(),
                }
            },
            upsert=True
        )
        return job_key

    def bulk_create_jobs(self, jobs: List[Dict]) -> int:
        """
        Bulk create job entries.

        Args:
            jobs: List of dicts with keys: date, sort_id, device, country

        Returns:
            Number of jobs created
        """
        if not jobs:
            return 0

        operations = []
        for job in jobs:
            job_key = self.create_job_key(
                job["date"], job["sort_id"], job["device"], job["country"]
            )
            operations.append(
                UpdateOne(
                    {"job_key": job_key},
                    {
                        "$setOnInsert": {
                            "job_key": job_key,
                            "date": job["date"],
                            "sort_id": job["sort_id"],
                            "device": job["device"],
                            "country": job["country"],
                            "status": "pending",
                            "error_message": None,
                            "retry_count": 0,
                            "games_found": 0,
                            "snapshot_id": None,
                            "started_at": None,
                            "completed_at": None,
                            "duration_ms": None,
                            "created_at": datetime.utcnow(),
                        }
                    },
                    upsert=True
                )
            )

        result = self.collection.bulk_write(operations, ordered=False)
        return result.upserted_count

    def mark_in_progress(self, job_key: str) -> None:
        """Mark a job as in progress."""
        self.collection.update_one(
            {"job_key": job_key},
            {
                "$set": {
                    "status": "in_progress",
                    "started_at": datetime.utcnow(),
                }
            }
        )

    def mark_completed(self, job_key: str, snapshot_id: str, games_found: int, duration_ms: int) -> None:
        """Mark a job as completed."""
        self.collection.update_one(
            {"job_key": job_key},
            {
                "$set": {
                    "status": "completed",
                    "snapshot_id": snapshot_id,
                    "games_found": games_found,
                    "completed_at": datetime.utcnow(),
                    "duration_ms": duration_ms,
                }
            }
        )

    def mark_failed(self, job_key: str, error: str) -> None:
        """Mark a job as failed."""
        self.collection.update_one(
            {"job_key": job_key},
            {
                "$set": {
                    "status": "failed",
                    "error_message": error,
                    "completed_at": datetime.utcnow(),
                },
                "$inc": {"retry_count": 1}
            }
        )

    def mark_skipped(self, job_key: str, reason: str) -> None:
        """Mark a job as skipped."""
        self.collection.update_one(
            {"job_key": job_key},
            {
                "$set": {
                    "status": "skipped",
                    "error_message": reason,
                    "completed_at": datetime.utcnow(),
                }
            }
        )

    def reset_failed_jobs(self, date: str) -> int:
        """Reset all failed jobs for a date back to pending."""
        result = self.collection.update_many(
            {"date": date, "status": "failed"},
            {"$set": {"status": "pending", "error_message": None}}
        )
        return result.modified_count

    def reset_in_progress_jobs(self, date: str) -> int:
        """Reset stuck in_progress jobs back to pending."""
        result = self.collection.update_many(
            {"date": date, "status": "in_progress"},
            {"$set": {"status": "pending"}}
        )
        return result.modified_count

    def get_pending_jobs(self, date: str, limit: int = 0) -> List[Dict]:
        """Get all pending jobs for a date."""
        cursor = self.collection.find(
            {"date": date, "status": "pending"}
        ).sort([("sort_id", 1), ("device", 1), ("country", 1)])

        if limit > 0:
            cursor = cursor.limit(limit)
        return list(cursor)

    def get_progress(self, date: str) -> Dict:
        """
        Get progress statistics for a date.

        Returns dict with: total, pending, in_progress, completed, failed, skipped
        """
        pipeline = [
            {"$match": {"date": date}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]
        result = list(self.collection.aggregate(pipeline))

        stats = {
            "total": 0,
            "pending": 0,
            "in_progress": 0,
            "completed": 0,
            "failed": 0,
            "skipped": 0,
        }

        for item in result:
            status = item["_id"]
            count = item["count"]
            if status in stats:
                stats[status] = count
            stats["total"] += count

        return stats

    def count_jobs(self, date: str = None, status: str = None) -> int:
        """Count jobs with optional filters."""
        query = {}
        if date:
            query["date"] = date
        if status:
            query["status"] = status
        return self.collection.count_documents(query)


class GamesJobsDBManager:
    """Manager class for roblox_games_scrape_jobs collection."""

    def __init__(self):
        """Initialize MongoDB connection."""
        self.connection_string = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        self.database_name = os.getenv('ROBLOX_DATABASE_NAME', 'roblox_games')
        self.collection_name = 'roblox_games_scrape_jobs'

        self.client = None
        self.db = None
        self.collection = None

        self.connect()

    def connect(self):
        """Establish connection to MongoDB."""
        try:
            self.client = MongoClient(self.connection_string)
            self.client.admin.command('ping')

            self.db = self.client[self.database_name]
            self.collection = self.db[self.collection_name]

            # Create indexes
            self.collection.create_index([("job_key", ASCENDING)], unique=True)
            self.collection.create_index([("date", ASCENDING), ("status", ASCENDING)])

            print(f"[OK] Connected to MongoDB: {self.database_name}.{self.collection_name}")

        except ConnectionFailure as e:
            print(f"[FAIL] Failed to connect to MongoDB: {e}")
            raise

    def close(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()

    @staticmethod
    def create_job_key(date: str, batch_number: int) -> str:
        """Generate job key."""
        return f"{date}_batch_{batch_number}"

    def create_batch_job(
        self,
        date: str,
        batch_number: int,
        universe_ids: List[int]
    ) -> str:
        """
        Create a new batch job entry.

        Returns job_key.
        """
        job_key = self.create_job_key(date, batch_number)

        self.collection.update_one(
            {"job_key": job_key},
            {
                "$setOnInsert": {
                    "job_key": job_key,
                    "date": date,
                    "batch_number": batch_number,
                    "universe_ids": universe_ids,
                    "universe_count": len(universe_ids),
                    "status": "pending",
                    "error_message": None,
                    "started_at": None,
                    "completed_at": None,
                    "duration_ms": None,
                    "created_at": datetime.utcnow(),
                }
            },
            upsert=True
        )
        return job_key

    def mark_in_progress(self, job_key: str) -> None:
        """Mark a batch job as in progress."""
        self.collection.update_one(
            {"job_key": job_key},
            {
                "$set": {
                    "status": "in_progress",
                    "started_at": datetime.utcnow(),
                }
            }
        )

    def mark_completed(self, job_key: str, duration_ms: int) -> None:
        """Mark a batch job as completed."""
        self.collection.update_one(
            {"job_key": job_key},
            {
                "$set": {
                    "status": "completed",
                    "completed_at": datetime.utcnow(),
                    "duration_ms": duration_ms,
                }
            }
        )

    def mark_failed(self, job_key: str, error: str) -> None:
        """Mark a batch job as failed."""
        self.collection.update_one(
            {"job_key": job_key},
            {
                "$set": {
                    "status": "failed",
                    "error_message": error,
                    "completed_at": datetime.utcnow(),
                }
            }
        )

    def get_pending_batches(self, date: str) -> List[Dict]:
        """Get all pending batch jobs for a date."""
        return list(
            self.collection.find({"date": date, "status": "pending"})
            .sort("batch_number", 1)
        )

    def reset_failed_jobs(self, date: str) -> int:
        """Reset all failed batch jobs for a date back to pending."""
        result = self.collection.update_many(
            {"date": date, "status": "failed"},
            {"$set": {"status": "pending", "error_message": None}}
        )
        return result.modified_count

    def reset_in_progress_jobs(self, date: str) -> int:
        """Reset stuck in_progress batch jobs back to pending."""
        result = self.collection.update_many(
            {"date": date, "status": "in_progress"},
            {"$set": {"status": "pending"}}
        )
        return result.modified_count

    def get_progress(self, date: str) -> Dict:
        """Get progress statistics for games enrichment."""
        pipeline = [
            {"$match": {"date": date}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]
        result = list(self.collection.aggregate(pipeline))

        stats = {
            "total": 0,
            "pending": 0,
            "in_progress": 0,
            "completed": 0,
            "failed": 0,
        }

        for item in result:
            status = item["_id"]
            count = item["count"]
            if status in stats:
                stats[status] = count
            stats["total"] += count

        return stats


if __name__ == "__main__":
    charts_db = ChartsJobsDBManager()
    games_db = GamesJobsDBManager()
    print(f"Charts jobs: {charts_db.count_jobs()}")
    charts_db.close()
    games_db.close()
