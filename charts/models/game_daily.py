"""
Pydantic models for daily game snapshot data.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class Creator(BaseModel):
    """Game creator information."""

    id: int
    name: str
    type: str  # "User" or "Group"
    has_verified_badge: bool = False


class GameDaily(BaseModel):
    """
    Daily snapshot of full game details from the games API.

    One document per game per date in MongoDB.
    """

    # Composite key for deduplication: {universe_id}_{date}
    game_date_key: str

    # Identifiers
    date: str  # YYYY-MM-DD
    universe_id: int
    root_place_id: int

    # Core info
    name: str
    description: str = ""

    # Creator
    creator: Creator

    # Point-in-time stats
    playing: int = 0  # Current players
    visits: int = 0  # Total visits
    favorited_count: int = 0
    max_players: int = 0  # Per server

    # Classification
    genre: str = ""
    genre_l1: Optional[str] = None  # Primary genre
    genre_l2: Optional[str] = None  # Sub-genre

    # Game dates
    game_created: Optional[str] = None  # ISO timestamp
    game_updated: Optional[str] = None  # ISO timestamp

    # Settings
    universe_avatar_type: str = ""
    copying_allowed: bool = False
    create_vip_servers_allowed: bool = False

    # Price (for paid access games)
    price: Optional[int] = None

    # Timestamps
    scraped_at: datetime = Field(default_factory=datetime.utcnow)

    @classmethod
    def create_game_date_key(cls, universe_id: int, date: str) -> str:
        """Generate the composite key for a daily game snapshot."""
        return f"{universe_id}_{date}"
