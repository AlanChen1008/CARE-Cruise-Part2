-- Optional team migration after reconciling historical duplicates.
-- The first query must return no rows before the unique key can be added.
SELECT passenger_id, trip_id, package_id, COUNT(*) AS purchase_count
FROM rsy_package_purchase
GROUP BY passenger_id, trip_id, package_id
HAVING COUNT(*) > 1;

ALTER TABLE rsy_package_purchase
ADD CONSTRAINT rsy_purchase_passenger_trip_package_uk UNIQUE (passenger_id, trip_id, package_id);
