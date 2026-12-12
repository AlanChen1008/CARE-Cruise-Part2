from contextlib import contextmanager
from decimal import Decimal

from flask import abort

from db import get_db_connection
from procedures import get_available_rooms


class CustomerConflict(Exception):
    """The current state of a record prevents a requested operation."""


@contextmanager
def db_cursor(write=False):
    with get_db_connection() as connection:
        with connection.cursor(dictionary=True, buffered=True) as cursor:
            try:
                yield cursor
                if write:
                    connection.commit()
            except Exception:
                if write:
                    connection.rollback()
                raise


def fetch_all(sql, params=()):
    with db_cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


TRIPS = """
    SELECT t.trip_id, t.trip_name, t.ship_id, t.start_datetime,
           t.end_datetime, t.total_nights, sh.ship_name,
           t.start_datetime > CURRENT_TIMESTAMP AS before_departure,
           origin.port_name AS start_port, destination.port_name AS end_port
    FROM rsy_trip t
    JOIN rsy_ship sh ON sh.ship_id = t.ship_id
    JOIN rsy_port origin ON origin.port_id = t.start_port_id
    JOIN rsy_port destination ON destination.port_id = t.end_port_id
"""


def list_trips(port=None, start=None, end=None, nights=None, featured=False):
    filters = """
        WHERE (%s IS NULL OR t.start_port_id = %s OR t.end_port_id = %s)
          AND (%s IS NULL OR DATE(t.start_datetime) >= %s)
          AND (%s IS NULL OR DATE(t.start_datetime) <= %s)
          AND (%s IS NULL OR t.total_nights = %s)
    """
    order = " ORDER BY t.start_datetime, t.trip_id"
    if featured:
        filters += """
            AND t.start_datetime > CURRENT_TIMESTAMP
            AND EXISTS (
                SELECT 1 FROM rsy_trip_room_rate r
                JOIN rsy_stateroom s ON s.room_id = r.room_id AND s.ship_id = t.ship_id
                WHERE r.trip_id = t.trip_id
                  AND NOT EXISTS (
                      SELECT 1 FROM rsy_booking b
                      WHERE b.trip_id = t.trip_id AND b.room_id = r.room_id
                  )
            )
        """
        order += " LIMIT 3"
    return fetch_all(TRIPS + filters + order,
                     (port, port, port, start, start, end, end, nights, nights))


def get_trip(trip_id):
    trips = fetch_all(TRIPS + " WHERE t.trip_id = %s", (trip_id,))
    if not trips:
        abort(404)
    return trips[0]


def trip_details(trip):
    with db_cursor() as cursor:
        cursor.execute("""
            SELECT s.stop_sequence, s.arrival_datetime, s.departure_datetime,
                   p.port_name, p.country
            FROM rsy_trip_stop s JOIN rsy_port p ON p.port_id = s.port_id
            WHERE s.trip_id = %s ORDER BY s.stop_sequence
        """, (trip["trip_id"],))
        stops = cursor.fetchall()
        cursor.execute("""
            SELECT restaurant_name, floor_number, open_time, close_time, meal_type
            FROM rsy_restaurant WHERE ship_id = %s ORDER BY floor_number, restaurant_name
        """, (trip["ship_id"],))
        restaurants = cursor.fetchall()
        cursor.execute("""
            SELECT activity_name, floor_number, age_limit
            FROM rsy_activity WHERE ship_id = %s ORDER BY floor_number, activity_name
        """, (trip["ship_id"],))
        activities = cursor.fetchall()
        cursor.execute("""
            SELECT DISTINCT st.type_id, st.type_name, st.bed_count, st.size_sqft
            FROM rsy_stateroom s JOIN rsy_stateroom_type st ON st.type_id = s.type_id
            WHERE s.ship_id = %s ORDER BY st.bed_count, st.type_id
        """, (trip["ship_id"],))
        return dict(stops=stops, restaurants=restaurants, activities=activities,
                    room_types=cursor.fetchall())


def available_rooms(trip):
    available = get_available_rooms(trip["trip_id"])
    if not available:
        return []
    details = fetch_all("""
        SELECT s.room_id, s.room_location, st.bed_count, st.size_sqft
        FROM rsy_stateroom s JOIN rsy_stateroom_type st ON st.type_id = s.type_id
        WHERE s.ship_id = %s
    """, (trip["ship_id"],))
    by_id = {room["room_id"]: room for room in details}
    return [room | by_id[room["room_id"]] for room in available
            if room["room_id"] in by_id]


def list_groups(user_id, trip_id=None):
    return fetch_all("""
        SELECT g.group_id, g.group_number, g.trip_id, t.trip_name,
               (SELECT COUNT(*) FROM rsy_passenger p WHERE p.group_id = g.group_id)
                   AS guest_count,
               (SELECT COUNT(*) FROM rsy_booking b
                WHERE b.group_id = g.group_id AND b.trip_id = g.trip_id)
                   AS booking_count
        FROM rsy_travel_group g JOIN rsy_trip t ON t.trip_id = g.trip_id
        WHERE g.user_id = %s AND (%s IS NULL OR g.trip_id = %s)
        ORDER BY t.start_datetime, g.group_number
    """, (user_id, trip_id, trip_id))


def create_group(trip_id, user_id):
    with db_cursor(write=True) as cursor:
        # Portal allocations for the same sailing take the parent lock first.
        cursor.execute("SELECT trip_id FROM rsy_trip WHERE trip_id = %s FOR UPDATE",
                       (trip_id,))
        if not cursor.fetchone():
            abort(404)
        cursor.execute("""
            SELECT group_number FROM rsy_travel_group
            WHERE trip_id = %s ORDER BY group_number DESC LIMIT 1 FOR UPDATE
        """, (trip_id,))
        last = cursor.fetchone()
        number = (last["group_number"] if last else 0) + 1
        cursor.execute("""
            INSERT INTO rsy_travel_group (trip_id, group_number, user_id)
            VALUES (%s, %s, %s)
        """, (trip_id, number, user_id))
        return cursor.lastrowid


def owned_group(cursor, trip_id, group_id, user_id, lock=False):
    sql = """
        SELECT group_id, group_number FROM rsy_travel_group
        WHERE trip_id = %s AND group_id = %s AND user_id = %s
    """
    cursor.execute(sql + (" FOR UPDATE" if lock else ""), (trip_id, group_id, user_id))
    group = cursor.fetchone()
    if not group:
        abort(404)
    return group


def group_passengers(cursor, group_id, lock=False):
    sql = """
        SELECT passenger_id, first_name, last_name, age, address,
               nationality, gender, email, phone
        FROM rsy_passenger WHERE group_id = %s ORDER BY passenger_id
    """
    cursor.execute(sql + (" FOR UPDATE" if lock else ""), (group_id,))
    return cursor.fetchall()


def group_booking_count(cursor, trip_id, group_id, lock=False):
    sql = "SELECT booking_id FROM rsy_booking WHERE trip_id = %s AND group_id = %s"
    cursor.execute(sql + (" FOR UPDATE" if lock else ""), (trip_id, group_id))
    return len(cursor.fetchall())


def lock_portal_group(cursor, group_id):
    # Closing this connection releases the lock that spans create_booking's transaction.
    cursor.execute("""
        SELECT GET_LOCK(CONCAT('care-portal:', MD5(DATABASE()), ':', %s), 5) AS acquired
    """, (group_id,))
    if cursor.fetchone()["acquired"] != 1:
        raise CustomerConflict("This travel group is busy. Please try again.")


def save_passenger(trip_id, group_id, user_id, passenger_id, values):
    with db_cursor(write=True) as cursor:
        owned_group(cursor, trip_id, group_id, user_id)
        lock_portal_group(cursor, group_id)
        owned_group(cursor, trip_id, group_id, user_id, lock=True)
        booked = group_booking_count(cursor, trip_id, group_id, lock=True)
        if passenger_id is None:
            if booked:
                raise CustomerConflict("Adding travelers requires an unbooked group.")
            cursor.execute("""
                INSERT INTO rsy_passenger
                    (first_name, last_name, age, address, nationality, gender, email, phone, group_id)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (*values, group_id))
            return

        cursor.execute("""
            SELECT age FROM rsy_passenger
            WHERE group_id = %s AND passenger_id = %s FOR UPDATE
        """, (group_id, passenger_id))
        passenger = cursor.fetchone()
        if not passenger:
            abort(404)
        if booked and passenger["age"] != values[2]:
            raise CustomerConflict("Age changes require an unbooked group. Contact details can still be edited.")
        cursor.execute("""
            UPDATE rsy_passenger
            SET first_name = %s, last_name = %s, age = %s, address = %s,
                nationality = %s, gender = %s, email = %s, phone = %s
            WHERE group_id = %s AND passenger_id = %s
        """, (*values, group_id, passenger_id))


def estimate(room, passengers):
    paying = sum(passenger["age"] >= 5 for passenger in passengers)
    total = Decimal(room["nightly_price"]) * room["total_nights"] * paying
    return dict(paying=paying, free=len(passengers) - paying, total=total)


def owned_booking(cursor, booking_id, user_id):
    cursor.execute("""
        SELECT b.booking_id, b.booking_date, b.trip_id, b.group_id, g.group_number,
               t.trip_name, t.start_datetime, t.end_datetime,
               sh.ship_name, s.room_number, st.type_name AS room_type,
               b.confirmed_nightly_price AS nightly_price,
               b.confirmed_total_nights AS total_nights,
               b.confirmed_paying_passengers AS paying_passengers,
               b.confirmed_total_amount AS total_price,
               CASE WHEN b.confirmed_total_amount IS NULL THEN 'LEGACY'
                    ELSE 'CONFIRMED' END AS price_status
        FROM rsy_booking b
        JOIN rsy_travel_group g ON g.group_id = b.group_id AND g.trip_id = b.trip_id
        JOIN rsy_trip t ON t.trip_id = b.trip_id
        JOIN rsy_ship sh ON sh.ship_id = t.ship_id
        JOIN rsy_stateroom s ON s.room_id = b.room_id
        JOIN rsy_stateroom_type st ON st.type_id = s.type_id
        WHERE b.booking_id = %s AND g.user_id = %s
    """, (booking_id, user_id))
    booking = cursor.fetchone()
    if not booking:
        abort(404)
    return booking


def trip_before_departure(cursor, trip_id, lock=False):
    sql = "SELECT start_datetime > CURRENT_TIMESTAMP AS before_departure FROM rsy_trip WHERE trip_id = %s"
    cursor.execute(sql + (" FOR UPDATE" if lock else ""), (trip_id,))
    trip = cursor.fetchone()
    return trip and trip["before_departure"]


DEPARTED_MESSAGE = "This sailing has already departed."


def cancellation_block(cursor, trip_id, group_id, lock=False):
    if not trip_before_departure(cursor, trip_id, lock=lock):
        return DEPARTED_MESSAGE
    if group_booking_count(cursor, trip_id, group_id, lock=lock) > 1:
        return "Cancellation requires assistance when the group has multiple staterooms."
    suffix = " FOR UPDATE" if lock else ""
    cursor.execute("""
        SELECT payment_id FROM rsy_payment WHERE group_id = %s LIMIT 1
    """ + suffix, (group_id,))
    if cursor.fetchone():
        return "This group has a payment on record. Contact CARE for cancellation."
    cursor.execute("""
        SELECT pp.purchase_id FROM rsy_package_purchase pp
        JOIN rsy_passenger p ON p.passenger_id = pp.passenger_id
        WHERE p.group_id = %s AND pp.trip_id = %s LIMIT 1
    """ + suffix, (group_id, trip_id))
    if cursor.fetchone():
        return "This group has a package purchase on record. Contact CARE for cancellation."
    return None


def cancel_booking(booking_id, user_id):
    with db_cursor(write=True) as cursor:
        booking = owned_booking(cursor, booking_id, user_id)
        trip_id, group_id = booking["trip_id"], booking["group_id"]
        lock_portal_group(cursor, group_id)
        # Take the trip lock before the group, as the shared booking transaction does.
        if not trip_before_departure(cursor, trip_id, lock=True):
            raise CustomerConflict(DEPARTED_MESSAGE)
        owned_group(cursor, trip_id, group_id, user_id, lock=True)
        # Lock both FK parents before checking group payments and passenger purchases.
        group_passengers(cursor, group_id, lock=True)
        block = cancellation_block(cursor, trip_id, group_id, lock=True)
        if block:
            raise CustomerConflict(block)
        # Recheck the clock in the delete in case departure passed while acquiring locks.
        cursor.execute("""
            DELETE b FROM rsy_booking b
            JOIN rsy_trip t ON t.trip_id = b.trip_id
            WHERE b.booking_id = %s AND b.group_id = %s AND b.trip_id = %s
              AND t.start_datetime > CURRENT_TIMESTAMP
        """, (booking_id, group_id, trip_id))
        if cursor.rowcount != 1:
            if not trip_before_departure(cursor, trip_id, lock=True):
                raise CustomerConflict(DEPARTED_MESSAGE)
            abort(404)
