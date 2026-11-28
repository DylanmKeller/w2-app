# Non-Cap Asset Tracker

A JSON API for tracking non-capital items in yards and on job sites: road plates, mats, shoring, pipe, rigging and similar stock. It answers what we have, how many, where it is, what it's worth and who moved it last.

Built with Python, Flask, PostgreSQL and psycopg 3. A simple web page is served at `/`. All sample data is fake.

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

# 5. Run the API and page (http://127.0.0.1:5000)
flask --app app run
```

If `DATABASE_URL` isn't set, the app stops right away and tells you how to set it. It never falls back to a default database.

**Using a `.env` file:** copy `.env.example` to `.env` (`cp .env.example .env`), set `DATABASE_URL` (locally, `postgresql:///w2_app`), then load it into your shell before step 4 with `set -a; source .env; set +a`. `.env` is already in `.gitignore`.

**Starting over:** `dropdb w2_app && createdb w2_app`, then repeat step 4.

**Tests:** `python -m unittest test_app`

## Deploy (EC2)

Tested on Ubuntu 26.04, t3.micro.

**1. Security group:** SSH (22) from your IP only. Port 5000 open for the demo.
The app has no login, so anyone with the IP can change data. Stop the instance when you're done.

**2. Install and clone**

```bash
sudo apt update && sudo apt install -y postgresql python3-venv git
git clone https://github.com/DylanmKeller/w2-app.git ~/w2-app
cd ~/w2-app
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

**3. Database user (not a superuser) and database**

```bash
sudo -u postgres createuser --pwprompt asset_app
sudo -u postgres createdb -O asset_app w2_app
```

**4. Secrets**

```bash
cp .env.example .env
nano .env        # set DATABASE_URL=postgresql://asset_app:YOUR_PASSWORD@localhost/w2_app
chmod 600 .env   # only the ubuntu user can read it
```

`.env` is gitignored. Never commit it.

**5. Load the schema**

```bash
set -a; source .env; set +a
psql "$DATABASE_URL" -f schema.sql
```

Skip seed.sql on a real server. Enter real or test data through the app.

**6. systemd service:** `/etc/systemd/system/w2-app.service`

```ini
[Unit]
Description=w2-app asset tracker (Flask via gunicorn)
After=network.target postgresql.service

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/w2-app
EnvironmentFile=/home/ubuntu/w2-app/.env
ExecStart=/home/ubuntu/w2-app/venv/bin/gunicorn -w 2 -b 0.0.0.0:5000 --access-logfile - app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now w2-app
curl http://localhost:5000/health   # expect {"database":"ok","status":"ok"}
```

**7. Update after a push:** `cd ~/w2-app && git pull`. HTML changes go live right away. Python changes need `sudo systemctl restart w2-app`.

**8. Logs:** `journalctl -u w2-app -f`

## Routes

| Method | Path | What it does |
|---|---|---|
| GET | `/` | Serves the web page |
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
- `static/index.html`: the web page (vanilla HTML, CSS and JavaScript)
- `test_app.py`: automated tests for the rules
- `requirements.txt`: Python dependencies, pinned
- `.env.example`: template for `.env`
- `NOTES.md`: what I wanted and the rules
- `PROMPTS.md`: the prompts I gave the AI and where it got things wrong
