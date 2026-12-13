
-- =====================================================
-- CARE Cruise Management System
-- Project Part II
-- Business Analysis SQL Queries
-- =====================================================

USE RSY_CARE;


-- =====================================================
-- Q1: Table Joins (At Least 3 Tables)
-- Business Purpose:
-- Identify cruise reservations, ships, stateroom types,
-- and travel groups to support booking management
-- and operational planning.
-- =====================================================

SELECT
    b.booking_id AS Booking_ID,
    t.trip_name AS Trip_Name,
    sh.ship_name AS Ship_Name,
    s.room_number AS Room_Number,
    st.type_name AS Room_Type,
    g.group_number AS Group_Number,
    DATE_FORMAT(b.booking_date, '%Y-%m-%d')
        AS Booking_Date
FROM rsy_booking b
JOIN rsy_trip t
    ON b.trip_id = t.trip_id
JOIN rsy_ship sh
    ON t.ship_id = sh.ship_id
JOIN rsy_stateroom s
    ON b.room_id = s.room_id
JOIN rsy_stateroom_type st
    ON s.type_id = st.type_id
JOIN rsy_travel_group g
    ON b.group_id = g.group_id
ORDER BY b.booking_date DESC, b.booking_id;


-- =====================================================
-- Q2: Multi-row Subquery
-- Business Purpose:
-- Identify passengers who have purchased packages
-- priced above the average package price to support
-- targeted marketing and premium service recommendations.
-- =====================================================

SELECT
    p.passenger_id AS Passenger_ID,
    CONCAT(p.first_name, ' ', p.last_name)
        AS Passenger_Name,
    p.nationality AS Nationality,
    p.email AS Email
FROM rsy_passenger p
WHERE p.passenger_id IN (
    SELECT pp.passenger_id
    FROM rsy_package_purchase pp
    WHERE pp.package_id IN (
        SELECT pk.package_id
        FROM rsy_package pk
        WHERE pk.package_price > (
            SELECT AVG(package_price)
            FROM rsy_package
        )
    )
)
ORDER BY p.last_name, p.first_name;


-- =====================================================
-- Q3: Correlated Subquery
-- Business Purpose:
-- Identify staterooms priced above the average room
-- price within the same cruise trip to support
-- pricing analysis and accommodation segmentation.
-- =====================================================

SELECT
    t.trip_name AS Trip_Name,
    s.room_number AS Room_Number,
    st.type_name AS Room_Type,
    ROUND(r.nightly_price, 2) AS Nightly_Price,
    (
        SELECT ROUND(AVG(r2.nightly_price), 2)
        FROM rsy_trip_room_rate r2
        WHERE r2.trip_id = r.trip_id
    ) AS Average_Trip_Price
FROM rsy_trip_room_rate r
JOIN rsy_trip t
    ON r.trip_id = t.trip_id
JOIN rsy_stateroom s
    ON r.room_id = s.room_id
JOIN rsy_stateroom_type st
    ON s.type_id = st.type_id
WHERE r.nightly_price > (
    SELECT AVG(r2.nightly_price)
    FROM rsy_trip_room_rate r2
    WHERE r2.trip_id = r.trip_id
)
ORDER BY t.trip_id, r.nightly_price DESC;


-- =====================================================
-- Q4: SET Operator (UNION)
-- Business Purpose:
-- Identify travel groups that have booked staterooms
-- or purchased cruise packages to evaluate customer
-- engagement without duplicate records.
-- =====================================================

SELECT
    g.group_id AS Group_ID,
    g.group_number AS Group_Number,
    t.trip_name AS Trip_Name,
    UPPER(sh.ship_name) AS Ship_Name
FROM rsy_travel_group g
JOIN rsy_booking b
    ON g.group_id = b.group_id
JOIN rsy_trip t
    ON g.trip_id = t.trip_id
JOIN rsy_ship sh
    ON t.ship_id = sh.ship_id

UNION

SELECT
    g.group_id AS Group_ID,
    g.group_number AS Group_Number,
    t.trip_name AS Trip_Name,
    UPPER(sh.ship_name) AS Ship_Name
FROM rsy_travel_group g
JOIN rsy_passenger p
    ON g.group_id = p.group_id
JOIN rsy_package_purchase pp
    ON p.passenger_id = pp.passenger_id
   AND pp.trip_id = g.trip_id
JOIN rsy_trip t
    ON g.trip_id = t.trip_id
JOIN rsy_ship sh
    ON t.ship_id = sh.ship_id

ORDER BY Group_ID;


-- =====================================================
-- Q5: Common Table Expression (WITH Clause)
-- Business Purpose:
-- Compare collected payment revenue and transaction counts
-- by sailing, including trips with no payments.
-- =====================================================

WITH Trip_Revenue AS (
    SELECT
        tg.trip_id,
        COUNT(p.payment_id) AS payment_count,
        SUM(p.payment_amount) AS total_revenue
    FROM rsy_travel_group AS tg
    JOIN rsy_payment AS p
        ON tg.group_id = p.group_id
    GROUP BY tg.trip_id
)
SELECT
    t.trip_id AS Trip_ID,
    t.trip_name AS Trip_Name,
    COALESCE(tr.payment_count, 0) AS Total_Payments,
    ROUND(COALESCE(tr.total_revenue, 0), 2)
        AS Total_Revenue_USD
FROM rsy_trip AS t
LEFT JOIN Trip_Revenue AS tr
    ON t.trip_id = tr.trip_id
ORDER BY Total_Revenue_USD DESC, Trip_ID;


-- =====================================================
-- Q6: TOP-N Query
-- Business Purpose:
-- Rank the five highest booking rates among priced rooms
-- on each sailing's ship. This is not live availability.
-- =====================================================

SELECT
    t.trip_id AS Trip_ID,
    t.trip_name AS Trip_Name,
    COUNT(DISTINCT r.room_id) AS Total_Rooms,
    COUNT(DISTINCT b.room_id) AS Booked_Rooms,
    ROUND(
        COUNT(DISTINCT b.room_id) * 100.0 /
        NULLIF(COUNT(DISTINCT r.room_id), 0), 2
    ) AS Booking_Rate_Percent
FROM rsy_trip AS t
JOIN rsy_trip_room_rate AS r
    ON t.trip_id = r.trip_id AND r.nightly_price > 0
JOIN rsy_stateroom AS s
    ON s.room_id = r.room_id AND s.ship_id = t.ship_id
LEFT JOIN rsy_booking AS b
    ON r.trip_id = b.trip_id AND r.room_id = b.room_id
GROUP BY t.trip_id, t.trip_name
ORDER BY Booking_Rate_Percent DESC, Booked_Rooms DESC, Trip_ID
LIMIT 5;


-- =====================================================
-- End of Business Analysis SQL Queries
-- =====================================================
