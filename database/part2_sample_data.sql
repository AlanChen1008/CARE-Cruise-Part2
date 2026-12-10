
-- CARE Cruise Management System
-- Project Part II Additional Sample Data
-- Add available staterooms for booking
-- and concurrency testing.

USE RSY_CARE;

START TRANSACTION;

INSERT INTO rsy_trip_room_rate
    (nightly_price, trip_id, room_id)
SELECT
    200.00,
    t.trip_id,
    s.room_id
FROM rsy_trip t
JOIN rsy_stateroom s
    ON t.ship_id = s.ship_id
WHERE EXISTS (
    SELECT 1
    FROM rsy_travel_group g
    WHERE g.trip_id = t.trip_id
)
AND NOT EXISTS (
    SELECT 1
    FROM rsy_trip_room_rate r
    WHERE r.trip_id = t.trip_id
      AND r.room_id = s.room_id
)
AND NOT EXISTS (
    SELECT 1
    FROM rsy_booking b
    WHERE b.trip_id = t.trip_id
      AND b.room_id = s.room_id
)
ORDER BY t.trip_id, s.room_id
LIMIT 10;

COMMIT;
