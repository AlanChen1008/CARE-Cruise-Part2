
import threading

from concurrent.futures import ThreadPoolExecutor
from transactions import create_booking
from db import get_db_connection
from test_booking import get_user_id


TRIP_ID = 5
ROOM_ID = 15

barrier = threading.Barrier(2)


def book_room(customer_name, group_id, user_id):

    print(f"{customer_name}: Ready to book.")

    barrier.wait(timeout=10)

    result = create_booking(
        group_id=group_id,
        trip_id=TRIP_ID,
        room_id=ROOM_ID,
        user_id=user_id
    )

    print(f"{customer_name}: {result}")

    return result


def get_booking_count():

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM rsy_booking
            WHERE trip_id = %s
              AND room_id = %s
            """,
            (TRIP_ID, ROOM_ID)
        )

        return cursor.fetchone()[0]

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":

    user1 = get_user_id("test_customer")
    user2 = get_user_id("test_customer2")

    assert get_booking_count() == 0, (
        "Test room is already booked."
    )

    print("Starting concurrent booking test...\n")

    with ThreadPoolExecutor(max_workers=2) as executor:

        future1 = executor.submit(
            book_room,
            "Customer A",
            5,
            user1
        )

        future2 = executor.submit(
            book_room,
            "Customer B",
            25,
            user2
        )

        results = [
            future1.result(),
            future2.result()
        ]

    success_count = sum(
        result["success"]
        for result in results
    )

    booking_count = get_booking_count()

    print("\nSuccessful requests:", success_count)
    print("Database booking count:", booking_count)

    assert success_count == 1
    assert booking_count == 1

    failed = next(
        result for result in results
        if not result["success"]
    )

    assert failed["message"] in (
        "This room is already booked.",
        "Booking conflict."
    )

    print("Concurrent booking test PASSED.")
