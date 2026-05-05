"""
MongoDB database manager for daily game snapshots.
"""

from pymongo import MongoClient, ASCENDING, DESCENDING, UpdateOne
from pymongo.errors import ConnectionFailure
from typing import Optional, Dict, List
from dotenv import load_dotenv
import os
from datetime import datetime

from ..models.game_daily import GameDaily

load_dotenv()


class GamesDailyDBManager:
    """Manager class for roblox_games_daily collection."""

    def __init__(self):
        """Initialize MongoDB connection."""
        self.connection_string = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        self.database_name = os.getenv('ROBLOX_DATABASE_NAME', 'roblox_games')
        self.collection_name = 'roblox_games_daily'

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
            self.collection.create_index([("game_date_key", ASCENDING)], unique=True)
            self.collection.create_index([("universe_id", ASCENDING), ("date", DESCENDING)])
            self.collection.create_index([("date", DESCENDING)])
            self.collection.create_index([("creator.id", ASCENDING), ("date", DESCENDING)])
            self.collection.create_index([("genre_l1", ASCENDING), ("date", DESCENDING)])

            print(f"[OK] Connected to MongoDB: {self.database_name}.{self.collection_name}")

        except ConnectionFailure as e:
            print(f"[FAIL] Failed to connect to MongoDB: {e}")
            raise

    def close(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            print("[OK] MongoDB connection closed")

    def upsert_game(self, game: GameDaily) -> str:
        """
        Insert or update a daily game snapshot.

        Args:
            game: GameDaily model instance

        Returns:
            Inserted/updated document ID as string
        """
        data = game.model_dump()

        result = self.collection.update_one(
            {"game_date_key": game.game_date_key},
            {"$set": data, "$setOnInsert": {"created_at": datetime.utcnow()}},
            upsert=True
        )

        if result.upserted_id:
            return str(result.upserted_id)
        else:
            doc = self.collection.find_one({"game_date_key": game.game_date_key})
            return str(doc["_id"]) if doc else ""

    def bulk_upsert_games(self, games: List[GameDaily]) -> int:
        """
        Bulk upsert multiple games.

        Args:
            games: List of GameDaily model instances

        Returns:
            Number of documents modified/inserted
        """
        if not games:
            return 0

        operations = []
        for game in games:
            data = game.model_dump()
            operations.append(
                UpdateOne(
                    {"game_date_key": game.game_date_key},
                    {"$set": data, "$setOnInsert": {"created_at": datetime.utcnow()}},
                    upsert=True
                )
            )

        result = self.collection.bulk_write(operations, ordered=False)
        return result.upserted_count + result.modified_count

    def get_game(self, universe_id: int, date: str) -> Optional[Dict]:
        """Get a game snapshot by universe ID and date."""
        game_date_key = GameDaily.create_game_date_key(universe_id, date)
        return self.collection.find_one({"game_date_key": game_date_key})

    def get_games_by_date(self, date: str, limit: int = 0) -> List[Dict]:
        """Get all games for a given date."""
        cursor = self.collection.find({"date": date})
        if limit > 0:
            cursor = cursor.limit(limit)
        return list(cursor)

    def get_game_history(self, universe_id: int, limit: int = 30) -> List[Dict]:
        """Get historical snapshots for a game."""
        return list(
            self.collection.find({"universe_id": universe_id})
            .sort("date", -1)
            .limit(limit)
        )

    def count_games(self, date: str = None) -> int:
        """Count games, optionally filtered by date."""
        query = {"date": date} if date else {}
        return self.collection.count_documents(query)

    def get_existing_game_ids_for_date(self, date: str) -> set:
        """Get universe IDs that already have data for this date."""
        cursor = self.collection.find(
            {"date": date},
            {"universe_id": 1, "_id": 0}
        )
        return {doc["universe_id"] for doc in cursor}


if __name__ == "__main__":
    db = GamesDailyDBManager()
    print(f"Total daily game snapshots: {db.count_games()}")
    db.close()
