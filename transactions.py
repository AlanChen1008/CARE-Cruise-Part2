
import time

from datetime import date
from mysql.connector import Error, IntegrityError
from db import get_db_connection


class BookingError(Exception):
    pass


def create_booking(group_id, trip_id, room_id, user_id):

    MAX_RETRIES = 3

    for attempt in range(MAX_RETRIES):

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            connection.start_transaction()

            # 1. Validate the customer account
            cursor.execute(
                """
                SELECT user_id
                FROM rsy_user
                WHERE user_id = %s
                  AND role = 'CUSTOMER'
                  AND is_active = TRUE
                FOR UPDATE
                """,
                (user_id,)
            )

            if not cursor.fetchone():
                raise BookingError(
                    "Invalid or inactive customer account."
                )

            # 2. Lock the requested trip-room rate
            cursor.execute(
                """
                SELECT r.rate_id, r.nightly_price
                FROM rsy_trip_room_rate r
                JOIN rsy_trip t
                    ON r.trip_id = t.trip_id
                JOIN rsy_stateroom s
                    ON r.room_id = s.room_id
                   AND s.ship_id = t.ship_id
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

            # 3. Validate travel group ownership
            cursor.execute(
                """
                SELECT group_id
                FROM rsy_travel_group
                WHERE group_id = %s
                  AND trip_id = %s
                  AND user_id = %s
                FOR UPDATE
                """,
                (group_id, trip_id, user_id)
            )

            group = cursor.fetchone()

            if not group:
                raise BookingError(
                    "Invalid travel group or access denied."
                )

            # 4. Check existing bookings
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

            # 5. Insert booking
            cursor.execute(
                """
                INSERT INTO rsy_booking
                (booking_date, group_id, room_id, trip_id)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    date.today(),
                    group_id,
                    room_id,
                    trip_id
                )
            )

            booking_id = cursor.lastrowid

            connection.commit()

            return {
                "success": True,
                "booking_id": booking_id,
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
                    "message":
                        "Booking system is busy. Please retry."
                }

            raise

        finally:

            cursor.close()
            connection.close()
