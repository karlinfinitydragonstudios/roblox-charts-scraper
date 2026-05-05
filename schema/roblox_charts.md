# Roblox Charts MongoDB Schema

For MCPs to query extracted Roblox chart rankings and game data without runtime discovery.

## Collections

### `roblox_chart_snapshots`

Daily snapshots of Roblox chart rankings by device and country.

- Purpose: Track game rankings across different charts over time.
- Primary key: `snapshot_key` (composite: `{date}_{sort_id}_{device}_{country}`)
- Core fields:
  - `snapshot_key`: string (unique identifier)
  - `date`: string (YYYY-MM-DD)
  - `sort_id`: string (chart slug, e.g., "top-trending", "top-earning")
  - `sort_display_name`: string (human-readable chart name)
  - `device`: string (e.g., "computer", "phone", "tablet", "console")
  - `country`: string (e.g., "us", "gb", "de")
  - `game_set_type_id`: int (API type, typically 23)
  - `game_set_target_id`: int
  - `applied_filters`: string (e.g., "device=computer,age=all,country=us")
  - `info_text`: string (optional chart description)
  - `rankings`: array of `GameRanking` objects
  - `games_count`: int (number of games in chart)
  - `total_players_in_chart`: int (sum of all player counts)
  - `scraped_at`: datetime
- Indexes: `snapshot_key` (unique), `date`, `sort_id`, `device`, `country`

#### GameRanking (embedded in rankings array)

- `rank`: int (1-based position)
- `universe_id`: int (game identifier)
- `root_place_id`: int
- `name`: string (game title)
- `player_count`: int (concurrent players)
- `total_up_votes`: int
- `total_down_votes`: int
- `minimum_age`: int
- `age_recommendation`: string (optional)
- `is_sponsored`: bool

### `roblox_games_daily`

Daily snapshots of detailed game information.

- Purpose: Track game metrics over time for historical analysis.
- Primary key: `game_date_key` (composite: `{universe_id}_{date}`)
- Core fields:
  - `game_date_key`: string (unique identifier)
  - `date`: string (YYYY-MM-DD)
  - `universe_id`: int
  - `root_place_id`: int
  - `name`: string
  - `description`: string
  - `creator`: object
    - `id`: int
    - `name`: string
    - `type`: string ("User" or "Group")
    - `has_verified_badge`: bool
  - `playing`: int (concurrent players at scrape time)
  - `visits`: int (total lifetime visits)
  - `favorited_count`: int
  - `max_players`: int (per server)
  - `genre`: string
  - `genre_l1`: string (primary genre, optional)
  - `genre_l2`: string (sub-genre, optional)
  - `game_created`: string (ISO timestamp)
  - `game_updated`: string (ISO timestamp)
  - `universe_avatar_type`: string
  - `copying_allowed`: bool
  - `create_vip_servers_allowed`: bool
  - `price`: int (optional, for paid access games)
  - `scraped_at`: datetime
- Indexes: `game_date_key` (unique), `universe_id`, `date`, `creator.id`

### `roblox_games_master`

Canonical/latest game records. One document per game ever seen.

- Purpose: Current state of each game with tracking metadata.
- Primary key: `universe_id`
- Core fields:
  - `universe_id`: int (unique)
  - `root_place_id`: int
  - `name`: string
  - `description`: string
  - `creator`: object (same structure as games_daily)
  - `genre`: string
  - `genre_l1`: string (optional)
  - `genre_l2`: string (optional)
  - `latest_playing`: int (most recent concurrent players)
  - `latest_visits`: int (most recent total visits)
  - `latest_favorited_count`: int
  - `game_created`: string (ISO timestamp)
  - `game_updated`: string (ISO timestamp)
  - `universe_avatar_type`: string
  - `copying_allowed`: bool
  - `create_vip_servers_allowed`: bool
  - `price`: int (optional)
  - `first_seen_date`: string (YYYY-MM-DD)
  - `last_seen_date`: string (YYYY-MM-DD)
  - `days_tracked`: int
  - `created_at`: datetime
  - `updated_at`: datetime
- Indexes: `universe_id` (unique), `name`, `creator.id`, `genre`

## Query Examples (pseudocode)

```javascript
// Get today's top trending games (computer, US)
db.roblox_chart_snapshots.findOne({
  date: "2024-12-04",
  sort_id: "top-trending",
  device: "computer",
  country: "us"
})

// Get a game's rank history across charts
db.roblox_chart_snapshots.aggregate([
  { $match: { "rankings.universe_id": 123456789 } },
  { $unwind: "$rankings" },
  { $match: { "rankings.universe_id": 123456789 } },
  { $project: {
    date: 1,
    sort_id: 1,
    device: 1,
    rank: "$rankings.rank",
    player_count: "$rankings.player_count"
  }},
  { $sort: { date: -1 } }
])

// Get game's daily metrics over time
db.roblox_games_daily.find({
  universe_id: 123456789
}).sort({ date: -1 }).limit(30)

// Find games by creator
db.roblox_games_master.find({ "creator.name": "Roblox" })

// Games with highest concurrent players
db.roblox_games_master.find().sort({ latest_playing: -1 }).limit(20)

// Track player count growth for a game
db.roblox_games_daily.aggregate([
  { $match: { universe_id: 123456789 } },
  { $sort: { date: 1 } },
  { $group: {
    _id: null,
    dates: { $push: "$date" },
    visits: { $push: "$visits" },
    playing: { $push: "$playing" }
  }}
])

// Find games first seen in the last 7 days
db.roblox_games_master.find({
  first_seen_date: { $gte: "2024-11-27" }
}).sort({ latest_playing: -1 })

// Compare charts across devices
db.roblox_chart_snapshots.aggregate([
  { $match: { date: "2024-12-04", sort_id: "top-trending", country: "us" } },
  { $project: { device: 1, top5: { $slice: ["$rankings", 5] } } }
])
```

## Notes

- Charts are scraped daily with multiple device/country combinations.
- `games_daily` captures point-in-time metrics; `games_master` maintains the latest state.
- `universe_id` is the stable game identifier across all collections.
- Player counts in chart rankings may differ slightly from `games_daily.playing` due to timing.
