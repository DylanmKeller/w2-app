# Week 2 App Notes

## What I want
An equipment asset tracker for a construction company's yards. The goal is visibility: anyone can see where every asset is, what it's doing, and who moved it last, without calling around. It replaces a SharePoint list / Power Apps tracker with a real database and JSON API.

## Stipulations
- Python, Flask, PostgreSQL only
- psycopg 3 (import psycopg). No psycopg2, no SQLAlchemy
- Database settings from environment variables. No hardcoded passwords
- Runnable locally
- JSON API only. No frontend today
- 1 to 2 tables max
- Fake sample data only
- README with setup steps

## Fields I care about

### assets
- asset number (unique)
- description
- category (excavator, loader, truck, etc.)
- status (available, in use, down for repair)
- current yard / location
- assigned job
- last updated

### asset_moves (history log)
- which asset
- from location
- to location
- moved by
- moved at (date and time)
- note

## Day 4 AM plan

### 1) Product idea
A Flask + PostgreSQL JSON API that shows where each piece of construction equipment is, what it's doing and who moved it last, replacing the SharePoint/Power Apps tracker.

### 2) MVP features
1. **List and filter assets** by status, yard or category.
2. **View one asset** by asset number, with its current location, status, job and last move (who, when, from where).
3. **Add an asset** with a unique asset number, description, category, status and starting yard.
4. **Update an asset's status and job** (available / in use / down for repair). The last-updated time changes automatically.
5. **Record a move.** This logs who moved the asset, from where, to where, when and with what note, and it updates the asset's current location. You can also view each asset's move history.

### 3) Non-goals for today
- No frontend, login or user accounts. `moved_by` is a plain name field.
- No import of real SharePoint data. The database gets fake sample data only.
- No deployment this morning; EC2 this afternoon. No Docker.

### 4) Main routes
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Returns `{"status": "ok"}` |
| GET | `/assets` | List assets (`?status=&location=&category=`) |
| GET | `/assets/<asset_number>` | One asset + last move |
| POST | `/assets` | Create asset |
| PATCH | `/assets/<asset_number>` | Update status / job / description |
| DELETE | `/assets/<asset_number>` | Remove an asset and its move history |
| POST | `/assets/<asset_number>/moves` | Record a move (also updates location) |
| GET | `/assets/<asset_number>/moves` | Move history, newest first |
| GET | `/moves` | Recent moves across all assets |

### 5) Risk to watch
**Location and history getting out of sync.** If a move gets logged but the location update fails, or someone changes the location directly with PATCH, the tracker stops being trustworthy, and trust is the whole point of the app. Do both writes for a move in one database transaction, and only let the location change through the moves route.- db.py: first version silently fell back to my default database if DATABASE_URL wasn't set. Caught it while reviewing the file with a second AI (Claude chat), told the agent, and it changed it to fail fast with a clear message.

## Deploy target
- Day 4 PM: AWS EC2 (Flask + PostgreSQL on the server)
- Later: RDS for the database, S3 for equipment photos