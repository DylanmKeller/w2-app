# Non-Cap Asset Tracker

A JSON API for tracking non-capital items in yards and on job sites: road plates, mats, shoring, pipe, rigging and similar stock. It answers what we have, how many, where it is, what it's worth and who moved it last.

Built with Python, Flask, PostgreSQL and psycopg 3. There's no frontend. All sample data is fake.

## Rules the API enforces

- **A move takes the whole lot.** You can't split a lot when moving it.
- **Location only changes through a move.** `PATCH` rejects `location`. Each move updates the item and writes the history row in one transaction.
- **New items start as "needs review".** You set `"verified"` with `PATCH` after someone checks the count.
- **Changing quantity resets status to "needs review".** If a single request changes quantity and also sets status to `"verified"`, it gets a 400. Verify the new count in a separate request.
- **Items with move history can't be deleted.** Deleting one returns 409, which keeps the history intact.

## Setup (local)

You need Python 3.10+ and a running PostgreSQL server.

```bash
# 1. Create a virtual environment and install dependencies
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Create the database
createdb w2_app

# 3. Point the app at it. Locally, this connects as your own Postgres user with no password.
export DATABASE_URL='postgresql:///w2_app'
#    On a server, use a real user and password, and never commit them:
#    export DATABASE_URL='postgresql://USER:PASSWORD@HOST:5432/w2_app'

# 4. Create the tables and load the fake sample data
psql "$DATABASE_URL" -f schema.sql
psql "$DATABASE_URL" -f seed.sql

# 5. Run the API (http://127.0.0.1:5000)
flask --app app run
```

If `DATABASE_URL` isn't set, the app stops right away and tells you how to set it. It never falls back to a default database.

**Using a `.env` file:** copy `.env.example` to `.env` (`cp .env.example .env`), set `DATABASE_URL` (locally, `postgresql:///w2_app`), then load it into your shell before step 4 with `set -a; source .env; set +a`. `.env` is already in `.gitignore`.

**Starting over:** `dropdb w2_app && createdb w2_app`, then repeat step 4.

## Routes

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | Reports whether the app is up and the database is reachable. Returns 503 if the database is down |
| GET | `/items` | Lists items. Optional filters: `type`, `location`, `status`, `job`. `location` and `job` ignore case |
| GET | `/items/<id>` | Gets one item |
| POST | `/items` | Creates an item, which always starts as "needs review" |
| PATCH | `/items/<id>` | Edits fields other than `location` |
| DELETE | `/items/<id>` | Deletes an item. Returns 409 if it has move history |
| POST | `/items/<id>/moves` | Moves the whole lot to a new location and logs the move |
| GET | `/items/<id>/moves` | Lists an item's move history, newest first |

Every item response includes `total_value`, which is `quantity × unit_value`. Errors come back as `{"error": "..."}` with a 400, 404, 409 or 503 status.

### Item fields

| Field | Type | Notes |
|---|---|---|
| `name` | text | Required |
| `item_type` | text | Required. One of: Mats & Timber, Pipe, Fittings & Valves, Steel, Shoring & Trench, Forms & Concrete Accessories, Rigging, Traffic & Safety, Electrical & Cable, Tools & Small Equipment, Parts & Consumables, Scrap, Other |
| `quantity` | whole number | Required, 0 or more |
| `unit_value` | number (dollars) | Required, 0 or more. There's no maximum until the capital threshold is confirmed |
| `location` | text | Required on create. After that it changes only through a move |
| `dimensions`, `assigned_job` | text | Optional |
| `photo_url` | text | Optional. Must be an `http://` or `https://` link |
| `latitude`, `longitude` | number | Optional. Where the lot was counted |
| `demob_date` | `YYYY-MM-DD` | Optional |
| `status` | text | `needs review` or `verified`. Set it with `PATCH` |
| `id`, `last_updated`, `total_value` | | Read-only |

## Example requests

```bash
# Health check
curl http://127.0.0.1:5000/health

# Everything at South Yard
curl "http://127.0.0.1:5000/items?location=south%20yard"

# Items still waiting for a count check
curl "http://127.0.0.1:5000/items?status=needs%20review"

# Add a lot (it starts as "needs review")
curl -X POST http://127.0.0.1:5000/items \
  -H "Content-Type: application/json" \
  -d '{"name": "Steel shackle", "item_type": "Rigging", "dimensions": "3/4 in",
       "quantity": 40, "unit_value": 22.50, "location": "North Yard"}'

# Verify the count
curl -X PATCH http://127.0.0.1:5000/items/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "verified"}'

# Move the whole lot to a job site
curl -X POST http://127.0.0.1:5000/items/1/moves \
  -H "Content-Type: application/json" \
  -d '{"to_location": "Job 1057 Cedar St", "moved_by": "Sam Rivera", "note": "Trench crossing"}'

# See who moved it and when
curl http://127.0.0.1:5000/items/1/moves

# Delete a lot that has never moved
curl -X DELETE http://127.0.0.1:5000/items/5
```

## Files

- `app.py`: Flask routes, validation and the rules above
- `db.py`: the psycopg 3 connection, read from `DATABASE_URL`
- `schema.sql`: the `items` and `item_moves` tables
- `seed.sql`: fake sample data
- `requirements.txt`: Python dependencies
