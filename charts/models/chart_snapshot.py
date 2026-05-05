"""
Pydantic models for chart snapshot data.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class GameRanking(BaseModel):
    """A single game's ranking within a chart."""

    rank: int
    universe_id: int
    root_place_id: int
    name: str
    player_count: int = 0
    total_up_votes: int = 0
    total_down_votes: int = 0
    minimum_age: int = 0
    age_recommendation: Optional[str] = None
    is_sponsored: bool = False


class ChartSnapshot(BaseModel):
    """
    Snapshot of a chart ranking for a specific date/device/country combination.

    One document per chart+device+country+date in MongoDB.
    """

    # Composite key for deduplication: {date}_{sort_id}_{device}_{country}
    snapshot_key: str

    # Dimensions
    date: str  # YYYY-MM-DD
    sort_id: str  # Chart slug (e.g., "top-trending")
    sort_display_name: str  # Human-readable name
    device: str  # Device code (e.g., "computer")
    country: str  # Country code (e.g., "us")

    # API metadata
    game_set_type_id: int = 23
    game_set_target_id: int
    applied_filters: str = ""  # e.g., "device=computer,age=all,country=us"
    info_text: Optional[str] = None  # Chart description from API

    # Rankings (array index = rank - 1)
    rankings: List[GameRanking] = Field(default_factory=list)

    # Aggregated stats
    games_count: int = 0
    total_players_in_chart: int = 0

    # Timestamps
    scraped_at: datetime = Field(default_factory=datetime.utcnow)

    @classmethod
    def create_snapshot_key(cls, date: str, sort_id: str, device: str, country: str) -> str:
        """Generate the composite key for a snapshot."""
        return f"{date}_{sort_id}_{device}_{country}"

    def get_universe_ids(self) -> set:
        """Extract all universe IDs from rankings."""
        return {r.universe_id for r in self.rankings}
