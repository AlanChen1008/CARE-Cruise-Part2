
from db import get_db_connection
from procedures import get_customer_bookings
from test_booking import get_user_id


def get_owned_groups(user_id):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.execute(
            """
            SELECT group_id, trip_id
            FROM rsy_travel_group
            WHERE user_id = %s
            """,
            (user_id,)
        )

        return cursor.fetchall()

    finally:
        cursor.close()
        connection.close()


def get_expected_booking_ids(user_id):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:

        cursor.execute(
            """
            SELECT b.booking_id
            FROM rsy_booking b
            JOIN rsy_travel_group g
                ON b.group_id = g.group_id
               AND b.trip_id = g.trip_id
            WHERE g.user_id = %s
            """,
            (user_id,)
        )

        return {row[0] for row in cursor.fetchall()}

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":

    user1 = get_user_id("test_customer")
    user2 = get_user_id("test_customer2")

    assert user1 != user2

    groups1 = get_owned_groups(user1)
    groups2 = get_owned_groups(user2)

    group_ids1 = {g["group_id"] for g in groups1}
    group_ids2 = {g["group_id"] for g in groups2}

    bookings1 = get_customer_bookings(user1)
    bookings2 = get_customer_bookings(user2)

    booking_ids1 = {
        b["booking_id"] for b in bookings1
    }

    booking_ids2 = {
        b["booking_id"] for b in bookings2
    }


    print("\n===== TEST 1: GROUP OWNERSHIP =====")

    print("Customer 1 groups:", group_ids1)
    print("Customer 2 groups:", group_ids2)

    assert group_ids1 and group_ids2
    assert group_ids1.isdisjoint(group_ids2)

    print("Group ownership test PASSED.")


    print("\n===== TEST 2: BOOKING OWNERSHIP =====")

    assert booking_ids1 or booking_ids2, (
        "No customer-owned bookings available for testing."
    )

    for booking in bookings1:
        assert booking["group_id"] in group_ids1

    for booking in bookings2:
        assert booking["group_id"] in group_ids2

    assert booking_ids1 == get_expected_booking_ids(user1)
    assert booking_ids2 == get_expected_booking_ids(user2)

    print("Booking ownership test PASSED.")


    print("\n===== TEST 3: DATA ISOLATION =====")

    print("Customer 1 bookings:", booking_ids1)
    print("Customer 2 bookings:", booking_ids2)

    assert booking_ids1.isdisjoint(booking_ids2)

    print("Customer data isolation PASSED.")


    print("\n===== TEST 4: MULTIPLE TRIPS =====")

    trip_ids = {g["trip_id"] for g in groups1}

    print("Customer 1 owned trips:", trip_ids)

    assert len(trip_ids) >= 2

    print("Multi-trip ownership test PASSED.")


    print("\n===== TEST 5: INVALID USER =====")

    invalid_bookings = get_customer_bookings(-1)

    assert len(invalid_bookings) == 0

    print("Invalid user test PASSED.")


    print("\nALL OWNERSHIP TESTS PASSED.")
