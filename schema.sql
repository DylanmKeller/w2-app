-- Non-cap asset tracker schema.
-- Run once against an empty database: psql "$DATABASE_URL" -f schema.sql
-- To start over, drop and recreate the database (see README.md).

CREATE TABLE items (
    id            SERIAL PRIMARY KEY,
    name          TEXT NOT NULL CHECK (btrim(name) <> ''),
    item_type     TEXT NOT NULL CHECK (item_type IN (
                      'Mats & Timber',
                      'Pipe',
                      'Fittings & Valves',
                      'Steel',
                      'Shoring & Trench',
                      'Forms & Concrete Accessories',
                      'Rigging',
                      'Traffic & Safety',
                      'Electrical & Cable',
                      'Tools & Small Equipment',
                      'Parts & Consumables',
                      'Scrap',
                      'Other'
                  )),
    dimensions    TEXT,
    quantity      INTEGER NOT NULL CHECK (quantity >= 0),
    -- No maximum until the capital threshold is confirmed.
    unit_value    NUMERIC(12, 2) NOT NULL CHECK (unit_value >= 0),
    -- Set on create; after that it changes only through a move (enforced in app.py).
    location      TEXT NOT NULL CHECK (btrim(location) <> ''),
    assigned_job  TEXT,
    status        TEXT NOT NULL DEFAULT 'needs review'
                      CHECK (status IN ('needs review', 'verified')),
    photo_url     TEXT,
    latitude      NUMERIC(9, 6) CHECK (latitude BETWEEN -90 AND 90),
    longitude     NUMERIC(9, 6) CHECK (longitude BETWEEN -180 AND 180),
    demob_date    DATE,
    last_updated  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE item_moves (
    id              SERIAL PRIMARY KEY,
    -- RESTRICT: an item with move history can't be deleted, so history stays intact.
    item_id         INTEGER NOT NULL REFERENCES items (id) ON DELETE RESTRICT,
    quantity_moved  INTEGER NOT NULL CHECK (quantity_moved >= 0),
    from_location   TEXT NOT NULL,
    to_location     TEXT NOT NULL,
    moved_by        TEXT NOT NULL CHECK (btrim(moved_by) <> ''),
    moved_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    note            TEXT
);

CREATE INDEX item_moves_item_id_idx ON item_moves (item_id, moved_at DESC);
