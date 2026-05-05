"""
MongoDB database manager for master game records.
"""

from pymongo import MongoClient, ASCENDING, DESCENDING, UpdateOne
from pymongo.errors import ConnectionFailure
from typing import Optional, Dict, List
from dotenv import load_dotenv
import os
from datetime import datetime

from ..models.game_daily import GameDaily
from ..models.game_master import GameMaster

load_dotenv()


class GamesMasterDBManager:
    """Manager class for roblox_games_master collection."""

    def __init__(self):
        """Initialize MongoDB connection."""
        self.connection_string = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
        self.database_name = os.getenv('ROBLOX_DATABASE_NAME', 'roblox_games')
        self.collection_name = 'roblox_games_master'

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
            self.collection.create_index([("universe_id", ASCENDING)], unique=True)
            self.collection.create_index([("creator.id", ASCENDING)])
            self.collection.create_index([("genre_l1", ASCENDING)])
            self.collection.create_index([("last_seen_date", DESCENDING)])
            self.collection.create_index([("first_seen_date", DESCENDING)])

            print(f"[OK] Connected to MongoDB: {self.database_name}.{self.collection_name}")

        except ConnectionFailure as e:
            print(f"[FAIL] Failed to connect to MongoDB: {e}")
            raise

    def close(self):
        """Close MongoDB connection."""
        if self.client:
            self.client.close()
            print("[OK] MongoDB connection closed")

    def upsert_from_daily(self, game: GameDaily) -> str:
        """
        Insert or update a master game record from daily data.

        If game exists, updates stats and last_seen_date.
        If new, creates record with first_seen_date.

        Args:
            game: GameDaily model instance

        Returns:
            Inserted/updated document ID as string
        """
        now = datetime.utcnow()

        # Check if game exists
        existing = self.collection.find_one({"universe_id": game.universe_id})

        if existing:
            # Update existing record
            update_data = {
                "name": game.name,
                "description": game.description,
                "creator": game.creator.model_dump(),
                "genre": game.genre,
                "genre_l1": game.genre_l1,
                "genre_l2": game.genre_l2,
                "latest_playing": game.playing,
                "latest_visits": game.visits,
                "latest_favorited_count": game.favorited_count,
                "game_created": game.game_created,
                "game_updated": game.game_updated,
                "universe_avatar_type": game.universe_avatar_type,
                "copying_allowed": game.copying_allowed,
                "create_vip_servers_allowed": game.create_vip_servers_allowed,
                "price": game.price,
                "last_seen_date": game.date,
                "updated_at": now,
            }

            # Increment days_tracked if this is a new date
            if existing.get("last_seen_date") != game.date:
                result = self.collection.update_one(
                    {"universe_id": game.universe_id},
                    {"$set": update_data, "$inc": {"days_tracked": 1}}
                )
            else:
                result = self.collection.update_one(
                    {"universe_id": game.universe_id},
                    {"$set": update_data}
                )
        else:
            # Create new record
            master = GameMaster(
                universe_id=game.universe_id,
                root_place_id=game.root_place_id,
                name=game.name,
                description=game.description,
                creator=game.creator,
                genre=game.genre,
                genre_l1=game.genre_l1,
                genre_l2=game.genre_l2,
                latest_playing=game.playing,
                latest_visits=game.visits,
                latest_favorited_count=game.favorited_count,
                game_created=game.game_created,
                game_updated=game.game_updated,
                universe_avatar_type=game.universe_avatar_type,
                copying_allowed=game.copying_allowed,
                create_vip_servers_allowed=game.create_vip_servers_allowed,
                price=game.price,
                first_seen_date=game.date,
                last_seen_date=game.date,
                days_tracked=1,
                created_at=now,
                updated_at=now,
            )
            result = self.collection.insert_one(master.model_dump())
            return str(result.inserted_id)

        doc = self.collection.find_one({"universe_id": game.universe_id})
        return str(doc["_id"]) if doc else ""

    def bulk_upsert_from_daily(self, games: List[GameDaily]) -> int:
        """
        Bulk upsert master records from daily data.

        Args:
            games: List of GameDaily model instances

        Returns:
            Number of documents modified/inserted
        """
        if not games:
            return 0

        now = datetime.utcnow()
        operations = []

        for game in games:
            # For bulk operations, we use a simpler upsert that doesn't track days_tracked perfectly
            # This is a trade-off for performance
            update_data = {
                "root_place_id": game.root_place_id,
                "name": game.name,
                "description": game.description,
                "creator": game.creator.model_dump(),
                "genre": game.genre,
                "genre_l1": game.genre_l1,
                "genre_l2": game.genre_l2,
                "latest_playing": game.playing,
                "latest_visits": game.visits,
                "latest_favorited_count": game.favorited_count,
                "game_created": game.game_created,
                "game_updated": game.game_updated,
                "universe_avatar_type": game.universe_avatar_type,
                "copying_allowed": game.copying_allowed,
                "create_vip_servers_allowed": game.create_vip_servers_allowed,
                "price": game.price,
                "last_seen_date": game.date,
                "updated_at": now,
            }

            operations.append(
                UpdateOne(
                    {"universe_id": game.universe_id},
                    {
                        "$set": update_data,
                        "$setOnInsert": {
                            "first_seen_date": game.date,
                            "created_at": now,
                        },
                        "$inc": {"days_tracked": 1}  # Initializes to 1 for new docs
                    },
                    upsert=True
                )
            )

        result = self.collection.bulk_write(operations, ordered=False)
        return result.upserted_count + result.modified_count

    def get_game(self, universe_id: int) -> Optional[Dict]:
        """Get a master game record by universe ID."""
        return self.collection.find_one({"universe_id": universe_id})

    def get_games_by_creator(self, creator_id: int, limit: int = 100) -> List[Dict]:
        """Get all games by a creator."""
        return list(
            self.collection.find({"creator.id": creator_id})
            .sort("latest_visits", -1)
            .limit(limit)
        )

    def get_games_by_genre(self, genre_l1: str, limit: int = 100) -> List[Dict]:
        """Get games by primary genre."""
        return list(
            self.collection.find({"genre_l1": genre_l1})
            .sort("latest_visits", -1)
            .limit(limit)
        )

    def count_games(self) -> int:
        """Count total master game records."""
        return self.collection.count_documents({})

    def get_recently_seen_games(self, limit: int = 100) -> List[Dict]:
        """Get games sorted by last_seen_date."""
        return list(
            self.collection.find()
            .sort("last_seen_date", -1)
            .limit(limit)
        )


if __name__ == "__main__":
    db = GamesMasterDBManager()
    print(f"Total master game records: {db.count_games()}")
    db.close()
