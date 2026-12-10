"""Operational reporting. Payment revenue is counted from the payment ledger."""

from customer.data import db_cursor
from member3_common import one, rows


def dashboard():
    with db_cursor() as cursor:
        totals = one(cursor, """
            SELECT
                (SELECT COUNT(*) FROM rsy_ship) AS ships,
                (SELECT COUNT(*) FROM rsy_trip) AS trips,
                (SELECT COUNT(*) FROM rsy_passenger) AS passengers,
                (SELECT COUNT(*) FROM rsy_booking) AS bookings,
                (SELECT COUNT(*) FROM rsy_trip WHERE start_datetime >= CURRENT_TIMESTAMP) AS upcoming,
                (SELECT COUNT(*) FROM rsy_package_purchase) AS purchases,
                (SELECT COALESCE(SUM(payment_amount), 0) FROM rsy_payment) AS revenue
        """)
        upcoming = rows(cursor, """
            SELECT t.trip_id, t.trip_name, t.start_datetime, s.ship_name, p.port_name
            FROM rsy_trip t
            JOIN rsy_ship s ON s.ship_id = t.ship_id
            JOIN rsy_port p ON p.port_id = t.start_port_id
            WHERE t.start_datetime >= CURRENT_TIMESTAMP
            ORDER BY t.start_datetime, t.trip_id LIMIT 5
        """)
        bookings = rows(cursor, """
            SELECT b.booking_id, b.booking_date, t.trip_name, s.room_number
            FROM rsy_booking b
            JOIN rsy_trip t ON t.trip_id = b.trip_id
            JOIN rsy_stateroom s ON s.room_id = b.room_id
            ORDER BY b.booking_date DESC, b.booking_id DESC LIMIT 5
        """)
        payments = rows(cursor, """
            SELECT payment_id, payment_amount, payment_method, payment_date
            FROM rsy_payment ORDER BY payment_date DESC, payment_id DESC LIMIT 5
        """)
        months = rows(cursor, """
            SELECT DATE_FORMAT(payment_date, '%Y-%m') AS label, SUM(payment_amount) AS value
            FROM rsy_payment GROUP BY label ORDER BY label DESC LIMIT 12
        """)
        packages = rows(cursor, """
            SELECT k.package_name AS label, COUNT(p.purchase_id) AS value
            FROM rsy_package k JOIN rsy_package_purchase p ON p.package_id = k.package_id
            GROUP BY k.package_id, k.package_name ORDER BY value DESC, label LIMIT 5
        """)
        methods = rows(cursor, """
            SELECT payment_method AS label, COUNT(*) AS value
            FROM rsy_payment GROUP BY label ORDER BY value DESC, label
        """)
    return dict(totals=totals, upcoming=upcoming, bookings=bookings, payments=payments,
                charts={"revenue": list(reversed(months)), "packages": packages, "methods": methods})
