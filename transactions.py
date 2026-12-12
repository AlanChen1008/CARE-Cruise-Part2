
import time

from datetime import date
from decimal import Decimal, InvalidOperation
from mysql.connector import Error, IntegrityError
from db import get_db_connection


class BookingError(Exception):
    pass


def create_booking(
    group_id,
    trip_id,
    room_id,
    user_id,
    expected_total_amount,
    *,
    actor_role="CUSTOMER",
):

    MAX_RETRIES = 3
    MAX_TOTAL = Decimal("9999999999.99")

    if actor_role not in ("CUSTOMER", "EMPLOYEE"):
        return {"success": False, "message": "Invalid booking actor."}

    # Validate the submitted quote
    try:
        expected_total = Decimal(str(expected_total_amount))

        if (
            not expected_total.is_finite()
            or expected_total < 0
            or expected_total > MAX_TOTAL
            or expected_total != expected_total.quantize(
                Decimal("0.01")
            )
        ):
            raise ValueError

    except (InvalidOperation, ValueError, TypeError):
        return {
            "success": False,
            "message": "Invalid booking quote."
        }

    for attempt in range(MAX_RETRIES):

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            connection.start_transaction()

            # 1. Lock and verify the actual actor from the authenticated application session
            cursor.execute(
                """
                SELECT user_id
                FROM rsy_user
                WHERE user_id = %s
                  AND role = %s
                  AND is_active = TRUE
                FOR UPDATE
                """,
                (user_id, actor_role)
            )

            if not cursor.fetchone():
                raise BookingError(
                    f"Invalid or inactive {actor_role.lower()} account."
                )

            # 2. Lock rate, trip and room information
            cursor.execute(
                """
                SELECT
                    r.rate_id,
                    r.nightly_price,
                    t.total_nights,
                    t.start_datetime,
                    st.bed_count
                FROM rsy_trip_room_rate r
                JOIN rsy_trip t
                    ON r.trip_id = t.trip_id
                JOIN rsy_stateroom s
                    ON r.room_id = s.room_id
                   AND s.ship_id = t.ship_id
                JOIN rsy_stateroom_type st
                    ON s.type_id = st.type_id
                WHERE r.trip_id = %s
                  AND r.room_id = %s
                FOR UPDATE
                """,
                (trip_id, room_id)
            )

            room = cursor.fetchone()

            if not room:
                raise BookingError(
                    "Invalid trip or room."
                )

            # 3. Validate departure time
            cursor.execute(
                """
                SELECT
                    start_datetime > CURRENT_TIMESTAMP
                    AS before_departure
                FROM rsy_trip
                WHERE trip_id = %s
                FOR UPDATE
                """,
                (trip_id,)
            )

            trip = cursor.fetchone()

            if not trip or not trip["before_departure"]:
                raise BookingError(
                    "This trip has already departed."
                )

            # Staff can assist an active customer's group. Customer calls remain owner-scoped.
            cursor.execute(
                """
                SELECT g.group_id
                FROM rsy_travel_group g
                JOIN rsy_user owner ON owner.user_id = g.user_id
                WHERE g.group_id = %s AND g.trip_id = %s
                  AND owner.role = 'CUSTOMER' AND owner.is_active = TRUE
                  AND (%s = 'EMPLOYEE' OR g.user_id = %s)
                FOR UPDATE
                """,
                (group_id, trip_id, actor_role, user_id)
            )

            if not cursor.fetchone():
                raise BookingError(
                    "Invalid travel group or access denied."
                )

            # 5. Lock passenger records
            cursor.execute(
                """
                SELECT passenger_id, age
                FROM rsy_passenger
                WHERE group_id = %s
                ORDER BY passenger_id
                FOR UPDATE
                """,
                (group_id,)
            )

            passengers = cursor.fetchall()

            if not passengers:
                raise BookingError(
                    "Add at least one traveler to this group."
                )

            if len(passengers) > room["bed_count"]:
                raise BookingError(
                    "This group exceeds the stateroom capacity."
                )

            # 6. Check whether the room is already booked
            cursor.execute(
                """
                SELECT booking_id
                FROM rsy_booking
                WHERE trip_id = %s
                  AND room_id = %s
                FOR UPDATE
                """,
                (trip_id, room_id)
            )

            if cursor.fetchone():
                raise BookingError(
                    "This room is already booked."
                )

            # 7. Prevent additional self-service group bookings
            cursor.execute(
                """
                SELECT booking_id
                FROM rsy_booking
                WHERE group_id = %s
                  AND trip_id = %s
                FOR UPDATE
                """,
                (group_id, trip_id)
            )

            if cursor.fetchall():
                raise BookingError(
                    "This travel group already has a booking."
                )

            # 8. Calculate authoritative booking price
            nightly_price = Decimal(room["nightly_price"])
            total_nights = room["total_nights"]

            if nightly_price <= 0 or total_nights < 1:
                raise BookingError(
                    "Invalid room rate or trip duration."
                )

            paying_passengers = sum(
                passenger["age"] >= 5
                for passenger in passengers
            )

            confirmed_total = (
                nightly_price
                * total_nights
                * paying_passengers
            ).quantize(Decimal("0.01"))

            if confirmed_total > MAX_TOTAL:
                raise BookingError(
                    "Booking amount exceeds the supported limit."
                )

            # 9. Reject stale customer quotes
            if confirmed_total != expected_total:

                connection.rollback()

                return {
                    "success": False,
                    "code": "PRICE_CHANGED",
                    "expected_total_amount": str(expected_total),
                    "current_total_amount": str(confirmed_total),
                    "message": (
                        "The booking price has changed. "
                        "Please review and confirm the new price."
                    )
                }

            # 10. Save booking and confirmed price snapshot
            cursor.execute(
                """
                INSERT INTO rsy_booking (
                    booking_date,
                    group_id,
                    room_id,
                    trip_id,
                    confirmed_nightly_price,
                    confirmed_total_nights,
                    confirmed_paying_passengers,
                    confirmed_total_amount
                )
                SELECT %s, %s, %s, %s, %s, %s, %s, %s
                FROM rsy_trip
                WHERE trip_id = %s AND start_datetime > CURRENT_TIMESTAMP
                """,
                (
                    date.today(),
                    group_id,
                    room_id,
                    trip_id,
                    nightly_price,
                    total_nights,
                    paying_passengers,
                    confirmed_total,
                    trip_id
                )
            )
            if cursor.rowcount != 1:
                raise BookingError("This trip has already departed.")

            booking_id = cursor.lastrowid

            connection.commit()

            return {
                "success": True,
                "booking_id": booking_id,
                "confirmed_nightly_price": str(nightly_price),
                "confirmed_total_nights": total_nights,
                "confirmed_paying_passengers": paying_passengers,
                "confirmed_total_amount": str(confirmed_total),
                "message": "Booking created successfully."
            }

        except BookingError as e:

            connection.rollback()

            return {
                "success": False,
                "message": str(e)
            }

        except IntegrityError as e:

            connection.rollback()

            if e.errno == 1062:
                return {
                    "success": False,
                    "message": "Booking conflict."
                }

            raise

        except Error as e:

            connection.rollback()

            if e.errno in (1213, 1205):

                if attempt < MAX_RETRIES - 1:
                    time.sleep(0.2 * (attempt + 1))
                    continue

                return {
                    "success": False,
                    "message": (
                        "Booking system is busy. "
                        "Please retry."
                    )
                }

            raise

        finally:

            cursor.close()
            connection.close()
