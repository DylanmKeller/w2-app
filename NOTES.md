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

## Day 4 AM plan
(the agent's plan goes here)

## Deploy target
- Day 4 PM: AWS EC2 (Flask + PostgreSQL on the server)
- Later: RDS for the database, S3 for item photos

## Review notes during build
- First attempt was a machine (capital equipment) tracker. I switched to non-cap items before committing, because that's where visibility is weakest and it matches my Power App.
- db.py: the first version silently fell back to my default database if DATABASE_URL wasn't set. I caught it reviewing with a second AI (Claude chat), told the agent, and it changed it to fail fast with a clear message.
- .env.example was blocked by my permission rule that denies .env* files. The rule works, but it also blocked a harmless template. I'll create that file myself.