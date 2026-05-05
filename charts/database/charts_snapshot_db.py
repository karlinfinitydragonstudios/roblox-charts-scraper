"""
MongoDB database manager for Roblox chart snapshots.
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure
from typing import Optional, Dict, List, Set
from dotenv import load_dotenv
import os
from datetime import datetime

from ..models.chart_snapshot import ChartSnapshot

load_dotenv()


class ChartsSnapshotDBManager:
    """Manager class for roblox_charts_snapshots collection."""

    def __init__(self):
        """Initialize MongoDB connection."""
        self.connection_string = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        self.database_name = os.getenv('ROBLOX_DATABASE_NAME', 'roblox_games')
        self.collection_name = 'roblox_charts_snapshots'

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
            self.collection.create_index([("snapshot_key", ASCENDING)], unique=True)
            self.collection.create_index([("date", DESCENDING), ("sort_id", ASCENDING)])
            self.collection.create_index([("date", DESCENDING), ("device", ASCENDING), ("country", ASCENDING)])
            self.collection.create_index([("rankings.universe_id", ASCENDING), ("date", DESCENDING)])

            print(f"[OK] Connected to MongoDB: {self.database_name}.{self.collection_name}")

        except ConnectionFailure as e:
            print(f"[FAIL] Failed to connect to MongoDB: {e}")
            raise

    def close(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            print("[OK] MongoDB connection closed")

    def upsert_snapshot(self, snapshot: ChartSnapshot) -> str:
        """
        Insert or update a chart snapshot.

        Args:
            snapshot: ChartSnapshot model instance

        Returns:
            Inserted/updated document ID as string
        """
        data = snapshot.model_dump()

        result = self.collection.update_one(
            {"snapshot_key": snapshot.snapshot_key},
            {
                "$set": data,
                "$setOnInsert": {"created_at": datetime.utcnow()}
            },
            upsert=True
        )

        if result.upserted_id:
            return str(result.upserted_id)
        else:
            doc = self.collection.find_one({"snapshot_key": snapshot.snapshot_key})
            return str(doc["_id"]) if doc else ""

    def get_snapshot(self, date: str, sort_id: str, device: str, country: str) -> Optional[Dict]:
        """Get a specific snapshot by its dimensions."""
        snapshot_key = ChartSnapshot.create_snapshot_key(date, sort_id, device, country)
        return self.collection.find_one({"snapshot_key": snapshot_key})

    def get_snapshots_by_date(self, date: str, limit: int = 0) -> List[Dict]:
        """Get all snapshots for a given date."""
        cursor = self.collection.find({"date": date})
        if limit > 0:
            cursor = cursor.limit(limit)
        return list(cursor)

    def get_universe_ids_for_date(self, date: str) -> Set[int]:
        """
        Get all unique universe IDs from all snapshots for a date.

        Useful for knowing which games need enrichment.
        """
        pipeline = [
            {"$match": {"date": date}},
            {"$unwind": "$rankings"},
            {"$group": {"_id": "$rankings.universe_id"}}
        ]
        result = self.collection.aggregate(pipeline)
        return {doc["_id"] for doc in result}

    def count_snapshots(self, date: str = None) -> int:
        """Count snapshots, optionally filtered by date."""
        query = {"date": date} if date else {}
        return self.collection.count_documents(query)

    def get_snapshots_by_chart(self, date: str, sort_id: str) -> List[Dict]:
        """Get all snapshots for a chart on a given date."""
        return list(self.collection.find({"date": date, "sort_id": sort_id}))


if __name__ == "__main__":
    db = ChartsSnapshotDBManager()
    print(f"Total snapshots: {db.count_snapshots()}")
    db.close()
