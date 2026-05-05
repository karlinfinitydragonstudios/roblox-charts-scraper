"""
API client for Roblox Charts (explore-api).
"""

import requests
import uuid
from typing import List, Optional
from datetime import datetime

from ..config import (
    CHARTS_API_URL,
    CHARTS,
    GAME_SET_TYPE_ID,
    DEFAULT_HEADERS,
    get_chart_display_name,
)
from ..models.chart_snapshot import ChartSnapshot, GameRanking


class ChartsAPI:
    """Client for Roblox Charts API."""

    def __init__(self, session: requests.Session = None):
        """
        Initialize charts API client.

        Args:
            session: Optional requests session for connection pooling
        """
        self.session = session or requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    def fetch_chart(
        self,
        sort_id: str,
        device: str,
        country: str,
        date: str = None,
        timeout: int = 30
    ) -> ChartSnapshot:
        """
        Fetch a single chart.

        Args:
            sort_id: Chart identifier (e.g., "top-trending")
            device: Device filter (e.g., "computer")
            country: Country code (e.g., "us")
            date: Date for the snapshot (defaults to today)
            timeout: Request timeout in seconds

        Returns:
            ChartSnapshot with parsed data

        Raises:
            requests.RequestException: On HTTP errors
            KeyError: If sort_id is not valid
        """
        if sort_id not in CHARTS:
            raise KeyError(f"Unknown chart: {sort_id}")

        game_set_target_id = CHARTS[sort_id][0]
        date = date or datetime.utcnow().strftime("%Y-%m-%d")

        params = {
            "age": "all",
            "country": country,
            "device": device,
            "sortId": sort_id,
            "gameSetTargetId": game_set_target_id,
            "gameSetTypeId": GAME_SET_TYPE_ID,
            "sessionId": str(uuid.uuid4()),
        }

        response = self.session.get(
            CHARTS_API_URL,
            params=params,
            timeout=timeout
        )
        response.raise_for_status()

        return self._parse_response(
            response.json(),
            sort_id,
            device,
            country,
            date,
            game_set_target_id
        )

    def _parse_response(
        self,
        data: dict,
        sort_id: str,
        device: str,
        country: str,
        date: str,
        game_set_target_id: int
    ) -> ChartSnapshot:
        """Parse API response into ChartSnapshot model."""
        rankings = []
        total_players = 0

        # Extract games from response
        games = data.get("games", [])

        for rank, game in enumerate(games, start=1):
            player_count = game.get("playerCount", 0) or 0
            total_players += player_count

            ranking = GameRanking(
                rank=rank,
                universe_id=game.get("universeId", 0),
                root_place_id=game.get("rootPlaceId", 0),
                name=game.get("name", ""),
                player_count=player_count,
                total_up_votes=game.get("totalUpVotes", 0) or 0,
                total_down_votes=game.get("totalDownVotes", 0) or 0,
                minimum_age=game.get("minimumAge", 0) or 0,
                age_recommendation=game.get("ageRecommendationDisplayName", ""),
                is_sponsored=game.get("isSponsored", False),
            )
            rankings.append(ranking)

        # Build applied filters string
        applied_filters = f"device={device},age=all,country={country}"

        snapshot = ChartSnapshot(
            snapshot_key=ChartSnapshot.create_snapshot_key(date, sort_id, device, country),
            date=date,
            sort_id=sort_id,
            sort_display_name=get_chart_display_name(sort_id),
            device=device,
            country=country,
            game_set_type_id=GAME_SET_TYPE_ID,
            game_set_target_id=game_set_target_id,
            applied_filters=applied_filters,
            info_text=data.get("infoText"),
            rankings=rankings,
            games_count=len(rankings),
            total_players_in_chart=total_players,
            scraped_at=datetime.utcnow(),
        )

        return snapshot

    def test_connection(self) -> bool:
        """
        Test if the API is accessible.

        Returns:
            True if API responds successfully
        """
        try:
            # Test with a simple request
            snapshot = self.fetch_chart("top-trending", "all", "us", timeout=10)
            return snapshot.games_count > 0
        except Exception:
            return False


if __name__ == "__main__":
    # Quick test
    api = ChartsAPI()

    print("Testing Charts API...")
    if api.test_connection():
        print("[OK] API is accessible")

        snapshot = api.fetch_chart("top-trending", "computer", "us")
        print(f"Chart: {snapshot.sort_display_name}")
        print(f"Games found: {snapshot.games_count}")
        print(f"Total players: {snapshot.total_players_in_chart:,}")

        if snapshot.rankings:
            print("\nTop 5 games:")
            for game in snapshot.rankings[:5]:
                print(f"  {game.rank}. {game.name} - {game.player_count:,} players")
    else:
        print("[FAIL] Could not connect to API")
