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
(the agent's plan goes here later)