"""
API client for Roblox Games API.
"""

import requests
from typing import List, Optional
from datetime import datetime

from ..config import GAMES_API_URL, GAMES_BATCH_SIZE, DEFAULT_HEADERS
from ..models.game_daily import GameDaily, Creator


class GamesAPI:
    """Client for Roblox Games API."""

    def __init__(self, session: requests.Session = None):
        """
        Initialize games API client.

        Args:
            session: Optional requests session for connection pooling
        """
        self.session = session or requests.Session()
        self.session.headers.update(DEFAULT_HEADERS)

    def fetch_games_batch(
        self,
        universe_ids: List[int],
        date: str = None,
        timeout: int = 30
    ) -> List[GameDaily]:
        """
        Fetch details for multiple games in a single request.

        Args:
            universe_ids: List of universe IDs (max 100)
            date: Date for the snapshot (defaults to today)
            timeout: Request timeout in seconds

        Returns:
            List of GameDaily objects with parsed data

        Raises:
            ValueError: If more than 100 IDs provided
            requests.RequestException: On HTTP errors
        """
        if len(universe_ids) > GAMES_BATCH_SIZE:
            raise ValueError(f"Max {GAMES_BATCH_SIZE} IDs per request, got {len(universe_ids)}")

        if not universe_ids:
            return []

        date = date or datetime.utcnow().strftime("%Y-%m-%d")

        # Build URL directly to avoid comma encoding issues
        ids_str = ",".join(map(str, universe_ids))
        url = f"{GAMES_API_URL}?universeIds={ids_str}"

        response = self.session.get(url, timeout=timeout)
        response.raise_for_status()

        data = response.json()
        games = []

        for game_data in data.get("data", []):
            game = self._parse_game(game_data, date)
            if game:
                games.append(game)

        return games

    def fetch_single_game(
        self,
        universe_id: int,
        date: str = None,
        timeout: int = 30
    ) -> Optional[GameDaily]:
        """
        Fetch details for a single game.

        Args:
            universe_id: Universe ID of the game
            date: Date for the snapshot
            timeout: Request timeout in seconds

        Returns:
            GameDaily object or None if not found
        """
        games = self.fetch_games_batch([universe_id], date, timeout)
        return games[0] if games else None

    def _parse_game(self, data: dict, date: str) -> Optional[GameDaily]:
        """Parse API response into GameDaily model."""
        try:
            universe_id = data.get("id")
            if not universe_id:
                return None

            # Parse creator
            creator_data = data.get("creator", {})
            creator = Creator(
                id=creator_data.get("id", 0),
                name=creator_data.get("name", ""),
                type=creator_data.get("type", "User"),
                has_verified_badge=creator_data.get("hasVerifiedBadge", False),
            )

            # Some fields occasionally come back as null; coerce to safe defaults.
            description = data.get("description") or ""

            game = GameDaily(
                game_date_key=GameDaily.create_game_date_key(universe_id, date),
                date=date,
                universe_id=universe_id,
                root_place_id=data.get("rootPlaceId", 0),
                name=data.get("name", ""),
                description=description,
                creator=creator,
                playing=data.get("playing", 0) or 0,
                visits=data.get("visits", 0) or 0,
                favorited_count=data.get("favoritedCount", 0) or 0,
                max_players=data.get("maxPlayers", 0) or 0,
                genre=data.get("genre", ""),
                genre_l1=data.get("genre_l1"),  # May not be present
                genre_l2=data.get("genre_l2"),  # May not be present
                game_created=data.get("created"),
                game_updated=data.get("updated"),
                universe_avatar_type=data.get("universeAvatarType", ""),
                copying_allowed=data.get("copyingAllowed", False),
                create_vip_servers_allowed=data.get("createVipServersAllowed", False),
                price=data.get("price"),
                scraped_at=datetime.utcnow(),
            )

            return game

        except Exception as e:
            print(f"[WARN] Failed to parse game data: {e}")
            return None

    def test_connection(self) -> bool:
        """
        Test if the API is accessible.

        Returns:
            True if API responds successfully
        """
        try:
            # Test with a known game (Adopt Me)
            games = self.fetch_games_batch([920587237], timeout=10)
            return len(games) > 0
        except Exception:
            return False


if __name__ == "__main__":
    # Quick test
    api = GamesAPI()

    print("Testing Games API...")
    if api.test_connection():
        print("[OK] API is accessible")

        # Test with some popular games
        test_ids = [920587237, 3508322461, 6701277882]
        games = api.fetch_games_batch(test_ids)

        print(f"\nFetched {len(games)} games:")
        for game in games:
            print(f"  - {game.name}")
            print(f"    Creator: {game.creator.name} ({game.creator.type})")
            print(f"    Playing: {game.playing:,} | Visits: {game.visits:,}")
            print()
    else:
        print("[FAIL] Could not connect to API")
