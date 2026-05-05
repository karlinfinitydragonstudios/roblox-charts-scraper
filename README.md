# Roblox Charts Scraper

Extracts Roblox chart rankings and enriches the discovered games with full game metadata. This is a standalone copy of the scraper from `agentic-scraper`.

## Features
- Scrape all chart/device/country combinations from the Roblox Explore API.
- Track progress in MongoDB with resumable jobs for charts and game enrichment batches.
- Enrich game details in bulk via the Roblox Games API and keep both daily snapshots and a master record.

## Project Layout
- `charts/` – scraper package
  - `api/` – lightweight API clients for charts and games endpoints
  - `database/` – MongoDB managers for snapshots, master/daily games, and job tracking
  - `models/` – Pydantic models for charts and games
  - `pipelines/` – orchestration components (charts scraper, games enricher, daily pipeline)
  - `scripts/` – CLI entry points
- `schema/roblox_charts.md` – collection schemas and sample Mongo queries

## Quickstart
1) Install dependencies (ideally in a virtualenv):
   ```bash
   pip install -r requirements.txt
   ```
2) Create a `.env` file (see `.env.example`) with your Mongo connection string and database name.
3) Run the daily pipeline (scrape charts + enrich games):
   ```bash
   python -m charts.scripts.run_daily
   ```
   Common options:
   - `--date YYYY-MM-DD` – backfill a specific date
   - `--charts-only` / `--games-only` – run a single phase
   - `--test N` – process only N chart jobs for a quick sanity check
4) Monitor progress:
   ```bash
   python -m charts.scripts.run_daily --status
   ```

## Environment Variables
- `MONGODB_URI` (required) – e.g., `mongodb://localhost:27017/`
- `ROBLOX_DATABASE_NAME` (optional) – defaults to `roblox_games`

## Notes
- Rate limits default to conservative values; adjust `CHARTS_RATE_LIMIT` and `GAMES_RATE_LIMIT` in `charts/config.py` if you validate higher throughput.
- Job tracking collections let you resume safely after interruptions (`--resume` flag).
