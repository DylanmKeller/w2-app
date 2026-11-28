# Week 2 App Notes

## What I want
A non-capital asset tracker for a construction company's yards and job sites. Non-cap items (below the company's capital threshold, exact amount TBD), like road plates, mats, shoring, pipe and rigging, are the stuff that goes missing. The goal is visibility: anyone can see what we have, how many, where it is, what it's worth, and who moved it last. It's a real database and JSON API version of my Power Apps / SharePoint inventory tracker. Big equipment stays in Dispatcher.

## Stipulations
- Python, Flask, PostgreSQL only
- psycopg 3 (import psycopg). No psycopg2, no SQLAlchemy
- Database settings from environment variables. No hardcoded passwords
- Runnable locally
- JSON API only. No frontend today
- 1 to 2 tables max
- Fake sample data only. No real company data
- README with setup steps

## Fields I care about

### items (one row = one lot of an item at one location)
- item name (example: road plate)
- item type, one of: Mats & Timber, Pipe, Fittings & Valves, Steel, Shoring & Trench, Forms & Concrete Accessories, Rigging, Traffic & Safety, Electrical & Cable, Tools & Small Equipment, Parts & Consumables, Scrap, Other
- dimensions (text, example: 8x20x1 in)
- quantity (whole number, 0 or more)
- unit value (dollars, 0 or more; no maximum enforced until the capital threshold is confirmed)
- location (yard or job site)
- assigned job
- status: needs review or verified
- photo URL (link only; uploading photos is a later feature)
- latitude and longitude (where it was counted)
- demob date
- last updated

### item_moves (history log)
- which item
- quantity moved
- from location
- to location
- moved by
- moved at (date and time)
- note

## Rules
- A move takes the whole lot. Splitting a lot ("6 of 20 plates") is a non-goal for today.
- Location only changes through a move, so history can't be skipped.
- New items start as "needs review" until someone verifies the count.
- Changing an item's quantity sets its status back to "needs review".

## Day 4 AM plan
**Idea:** A Flask + PostgreSQL JSON API that tracks non-cap items (plates, mats, shoring, pipe, rigging) lot by lot, covering what we have, how many, where, what it's worth and who moved it last, with a move log that can't be skipped.

**MVP features**
1. Create, list, view, edit and delete item lots. New lots always start as "needs review".
2. Filter the item list by type, location, status and assigned job (query params).
3. Move a whole lot to a new location. One transaction updates the item's location and writes an `item_moves` row.
4. View the move history for an item, newest first.
5. Verify a count: set status to "verified" (and bump `last_updated`) through PATCH. Changing quantity through PATCH sets status back to "needs review".

**Non-goals today**
- Splitting a lot on a move ("6 of 20 plates")
- Photo uploads (photo is a URL only), auth/users, or any frontend
- Enforcing a capital-threshold max on unit value

**Routes**
| Method | Path | Purpose |
|---|---|---|
| GET | /health | App up + DB reachable (`SELECT 1`) |
| GET | /items | List; `?type=&location=&status=&job=` |
| GET | /items/<id> | One lot |
| POST | /items | Create; status forced to "needs review"; 400 on bad type/qty/value |
| PATCH | /items/<id> | Edit fields, including status; **rejects `location`** (400); a quantity change resets status to "needs review" |
| DELETE | /items/<id> | Delete a lot; 409 if it has move history (history stays intact) |
| POST | /items/<id>/moves | Move whole lot: `to_location`, `moved_by`, `note` |
| GET | /items/<id>/moves | Move history |

**Risk to watch:** Location changing without a move. If POST/PATCH accept `location` edits, or the move updates the item and inserts the log row in two separate commits, history gets skipped or goes out of sync. Keep PATCH location-blind and wrap each move in one transaction. Test both.

**Files to create**
- `app.py`: Flask routes and validation
- `db.py`: psycopg 3 connection from `DATABASE_URL`; fails fast if it's missing
- `schema.sql`: `items` + `item_moves` (CHECKs on type, status, qty ≥ 0, value ≥ 0; FK from moves to items)
- `seed.sql`: fake sample lots and moves
- `requirements.txt`: flask, psycopg[binary]
- `README.md`: setup (venv, createdb, run schema/seed, set env vars, `flask run`), plus curl examples
- (`.env.example`: you're creating this yourself, because the permission rule blocks it)

## Deploy target
- Day 4 PM: AWS EC2 (Flask + PostgreSQL on the server)
- Later: RDS for the database, S3 for item photos

## Review notes during build
- First attempt was a machine (capital equipment) tracker. I switched to non-cap items before committing, because that's where visibility is weakest and it matches my Power App.
- db.py: the first version silently fell back to my default database if DATABASE_URL wasn't set. I caught it reviewing with a second AI (Claude chat), told the agent, and it changed it to fail fast with a clear message.
- .env.example was blocked by my permission rule that denies .env* files. The rule works, but it also blocked a harmless template. I'll create that file myself.
- seed.sql: the agent filed the road plate under "Steel". I changed it to "Shoring & Trench", because that's where our crews file trench plates.