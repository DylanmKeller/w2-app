-- FAKE sample data for local development. No real company data.
-- Run after schema.sql: psql "$DATABASE_URL" -f seed.sql
-- Each item's location matches the to_location of its latest move.

BEGIN;

INSERT INTO items
    (name, item_type, dimensions, quantity, unit_value, location, assigned_job,
     status, photo_url, latitude, longitude, demob_date, last_updated)
VALUES
    ('Road plate', 'Shoring & Trench', '8x20x1 in', 12, 1850.00, 'South Yard', NULL,
     'verified', 'https://example.com/photos/road-plate.jpg', 41.801200, -87.912300, NULL, '2026-11-20 15:10-06'),
    ('Crane mat', 'Mats & Timber', '4 ft x 16 ft x 8 in', 20, 900.00, 'Job 1042 Maple Ave', '1042',
     'needs review', NULL, 41.823400, -87.884500, '2027-01-15', '2026-11-18 09:00-06'),
    ('Hydraulic shore', 'Shoring & Trench', '18-30 in', 16, 450.00, 'Job 1057 Cedar St', '1057',
     'verified', NULL, 41.790100, -87.950700, '2026-12-19', '2026-11-24 13:45-06'),
    ('HDPE pipe', 'Pipe', '8 in x 40 ft', 30, 320.00, 'North Yard', NULL,
     'verified', NULL, 41.855000, -87.931000, NULL, '2026-11-10 11:30-06'),
    ('Gate valve', 'Fittings & Valves', '6 in', 6, 780.00, 'North Yard', NULL,
     'needs review', NULL, 41.855000, -87.931000, NULL, '2026-11-12 08:15-06'),
    ('Wire rope sling', 'Rigging', '1/2 in x 20 ft', 25, 85.00, 'Job 1042 Maple Ave', '1042',
     'needs review', NULL, NULL, NULL, '2027-01-15', '2026-11-19 07:40-06'),
    ('Traffic barrel', 'Traffic & Safety', NULL, 60, 45.00, 'South Yard', NULL,
     'verified', NULL, 41.801200, -87.912300, NULL, '2026-11-15 14:00-06'),
    ('Extension cord', 'Electrical & Cable', '12/3 x 100 ft', 15, 60.00, 'Job 1057 Cedar St', '1057',
     'needs review', NULL, NULL, NULL, '2026-12-19', '2026-11-21 10:20-06'),
    ('Scrap steel plate', 'Scrap', '4x8x0.5 in', 3, 0.00, 'South Yard', NULL,
     'needs review', NULL, NULL, NULL, NULL, '2026-11-22 16:05-06');

INSERT INTO item_moves
    (item_id, quantity_moved, from_location, to_location, moved_by, moved_at, note)
VALUES
    ((SELECT id FROM items WHERE name = 'Road plate'), 12,
     'North Yard', 'Job 1042 Maple Ave', 'Sam Rivera', '2026-11-03 07:30-06', 'Covering open trench at Maple Ave'),
    ((SELECT id FROM items WHERE name = 'Road plate'), 12,
     'Job 1042 Maple Ave', 'South Yard', 'Jordan Lee', '2026-11-20 15:10-06', 'Trench backfilled, plates returned'),
    ((SELECT id FROM items WHERE name = 'Crane mat'), 20,
     'North Yard', 'Job 1042 Maple Ave', 'Sam Rivera', '2026-11-18 09:00-06', NULL),
    ((SELECT id FROM items WHERE name = 'Hydraulic shore'), 16,
     'South Yard', 'Job 1057 Cedar St', 'Alex Kim', '2026-11-24 13:45-06', 'For 10 ft deep sewer trench'),
    ((SELECT id FROM items WHERE name = 'Wire rope sling'), 25,
     'North Yard', 'Job 1042 Maple Ave', 'Jordan Lee', '2026-11-19 07:40-06', NULL),
    ((SELECT id FROM items WHERE name = 'Extension cord'), 15,
     'South Yard', 'Job 1057 Cedar St', 'Alex Kim', '2026-11-21 10:20-06', NULL);

COMMIT;
