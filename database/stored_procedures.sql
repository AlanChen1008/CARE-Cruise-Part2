
-- =====================================================
-- CARE Cruise Management System
-- Project Part II
-- Stored Procedures
-- =====================================================

USE RSY_CARE;

DROP PROCEDURE IF EXISTS sp_get_available_rooms;
DROP PROCEDURE IF EXISTS sp_get_trip_revenue;
DROP PROCEDURE IF EXISTS sp_get_customer_bookings;
DROP PROCEDURE IF EXISTS sp_get_trip_summary;

DELIMITER $$


-- =====================================================
-- Procedure 1: Get Available Rooms
-- Only return rooms for trips that have not departed.
-- =====================================================

CREATE PROCEDURE sp_get_available_rooms(
    IN p_trip_id INT
)
SQL SECURITY INVOKER
BEGIN

    SELECT
        t.trip_id,
        t.trip_name,
        s.room_id,
        s.room_number,
        s.floor_number,
        st.type_name AS room_type,
        r.nightly_price,
        t.total_nights,
        ROUND(
            r.nightly_price * t.total_nights, 2
        ) AS total_price

    FROM rsy_trip_room_rate r

    JOIN rsy_trip t
        ON r.trip_id = t.trip_id

    JOIN rsy_stateroom s
        ON r.room_id = s.room_id
       AND s.ship_id = t.ship_id

    JOIN rsy_stateroom_type st
        ON s.type_id = st.type_id

    WHERE r.trip_id = p_trip_id

    -- Prevent reservations for departed trips
    AND t.start_datetime > CURRENT_TIMESTAMP

    AND NOT EXISTS (
        SELECT 1
        FROM rsy_booking b
        WHERE b.trip_id = r.trip_id
          AND b.room_id = r.room_id
    )

    ORDER BY r.nightly_price, s.room_id;

END $$


-- =====================================================
-- Procedure 2: Get Trip Revenue
-- =====================================================

CREATE PROCEDURE sp_get_trip_revenue(
    IN p_trip_id INT
)
SQL SECURITY INVOKER
BEGIN

    SELECT
        t.trip_id,
        t.trip_name,
        COUNT(p.payment_id) AS payment_count,
        ROUND(
            COALESCE(SUM(p.payment_amount), 0), 2
        ) AS total_revenue,
        ROUND(
            COALESCE(AVG(p.payment_amount), 0), 2
        ) AS average_payment

    FROM rsy_trip t

    LEFT JOIN rsy_travel_group g
        ON t.trip_id = g.trip_id

    LEFT JOIN rsy_payment p
        ON g.group_id = p.group_id

    WHERE t.trip_id = p_trip_id

    GROUP BY
        t.trip_id,
        t.trip_name;

END $$


-- =====================================================
-- Procedure 3: Get Customer Bookings
-- Uses confirmed booking price snapshots.
-- =====================================================

CREATE PROCEDURE sp_get_customer_bookings(
    IN p_user_id INT
)
SQL SECURITY INVOKER
BEGIN

    SELECT
        b.booking_id,
        b.booking_date,
        t.trip_id,
        t.trip_name,
        t.start_datetime,
        t.end_datetime,
        sh.ship_name,
        s.room_number,
        st.type_name AS room_type,
        g.group_id,

        -- Confirmed booking price snapshot
        b.confirmed_nightly_price AS nightly_price,
        b.confirmed_total_nights AS total_nights,
        b.confirmed_paying_passengers AS paying_passengers,
        b.confirmed_total_amount AS total_price,

        -- Identify legacy bookings
        CASE
            WHEN b.confirmed_total_amount IS NULL
            THEN 'LEGACY'
            ELSE 'CONFIRMED'
        END AS price_status

    FROM rsy_user u

    JOIN rsy_travel_group g
        ON u.user_id = g.user_id

    JOIN rsy_booking b
        ON g.group_id = b.group_id
       AND g.trip_id = b.trip_id

    JOIN rsy_trip t
        ON b.trip_id = t.trip_id

    JOIN rsy_ship sh
        ON t.ship_id = sh.ship_id

    JOIN rsy_stateroom s
        ON b.room_id = s.room_id

    JOIN rsy_stateroom_type st
        ON s.type_id = st.type_id

    WHERE u.user_id = p_user_id
      AND u.role = 'CUSTOMER'
      AND u.is_active = TRUE

    ORDER BY b.booking_date DESC, b.booking_id;

END $$


-- =====================================================
-- Procedure 4: Get Trip Summary
-- =====================================================

CREATE PROCEDURE sp_get_trip_summary(
    IN p_trip_id INT
)
SQL SECURITY INVOKER
BEGIN

    SELECT
        t.trip_id,
        t.trip_name,
        sh.ship_name,
        t.total_nights,

        (
            SELECT COUNT(*)
            FROM rsy_booking b
            WHERE b.trip_id = t.trip_id
        ) AS total_bookings,

        (
            SELECT COUNT(*)
            FROM rsy_trip_room_rate r

            JOIN rsy_stateroom s
                ON r.room_id = s.room_id
               AND s.ship_id = t.ship_id

            WHERE r.trip_id = t.trip_id

            AND NOT EXISTS (
                SELECT 1
                FROM rsy_booking b
                WHERE b.trip_id = r.trip_id
                  AND b.room_id = r.room_id
            )
        ) AS available_rooms,

        (
            SELECT COUNT(*)
            FROM rsy_passenger p

            JOIN rsy_travel_group g
                ON p.group_id = g.group_id

            WHERE g.trip_id = t.trip_id
        ) AS total_passengers,

        (
            SELECT ROUND(
                COALESCE(SUM(p.payment_amount), 0), 2
            )

            FROM rsy_payment p

            JOIN rsy_travel_group g
                ON p.group_id = g.group_id

            WHERE g.trip_id = t.trip_id
        ) AS total_revenue

    FROM rsy_trip t

    JOIN rsy_ship sh
        ON t.ship_id = sh.ship_id

    WHERE t.trip_id = p_trip_id;

END $$


DELIMITER ;


-- =====================================================
-- End of Stored Procedures
-- =====================================================
