"""
Pydantic models for master game record.
"""

from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

from .game_daily import Creator


class GameMaster(BaseModel):
    """
    Canonical/latest game info. One document per game (ever).

    Updated on each scrape with latest data.
    """

    # Primary key
    universe_id: int
    root_place_id: int

    # Latest data
    name: str
    description: str = ""
    creator: Creator

    # Classification
    genre: str = ""
    genre_l1: Optional[str] = None
    genre_l2: Optional[str] = None

    # Latest stats snapshot
    latest_playing: int = 0
    latest_visits: int = 0
    latest_favorited_count: int = 0

    # Game dates
    game_created: Optional[str] = None
    game_updated: Optional[str] = None

    # Settings
    universe_avatar_type: str = ""
    copying_allowed: bool = False
    create_vip_servers_allowed: bool = False

    # Price
    price: Optional[int] = None

    # Tracking metadata
    first_seen_date: str  # YYYY-MM-DD
    last_seen_date: str  # YYYY-MM-DD
    days_tracked: int = 1

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
