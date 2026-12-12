
import argparse
import threading

from concurrent.futures import ThreadPoolExecutor

from transactions import create_booking
from db import get_db_connection
from test_booking import get_user_id


def get_booking_count(trip_id, room_id):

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
            (trip_id, room_id)
        )

        return cursor.fetchone()[0]

    finally:
        cursor.close()
        connection.close()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--trip", type=int, required=True)
    parser.add_argument("--room", type=int, required=True)

    parser.add_argument("--group1", type=int, required=True)
    parser.add_argument("--group2", type=int, required=True)

    parser.add_argument("--user1", required=True)
    parser.add_argument("--user2", required=True)

    parser.add_argument("--quote1", required=True)
    parser.add_argument("--quote2", required=True)

    args = parser.parse_args()

    user1 = get_user_id(args.user1)
    user2 = get_user_id(args.user2)

    assert user1 != user2
    assert args.group1 != args.group2

    assert get_booking_count(
        args.trip,
        args.room
    ) == 0, "The test room is already booked."

    barrier = threading.Barrier(2)

    def book_room(name, group_id, user_id, quote):

        print(f"{name}: Ready to book.")

        barrier.wait(timeout=10)

        result = create_booking(
            group_id=group_id,
            trip_id=args.trip,
            room_id=args.room,
            user_id=user_id,
            expected_total_amount=quote
        )

        print(f"{name}: {result}")

        return result

    with ThreadPoolExecutor(max_workers=2) as executor:

        future1 = executor.submit(
            book_room,
            "Customer A",
            args.group1,
            user1,
            args.quote1
        )

        future2 = executor.submit(
            book_room,
            "Customer B",
            args.group2,
            user2,
            args.quote2
        )

        results = [
            future1.result(),
            future2.result()
        ]

    success_count = sum(
        result["success"]
        for result in results
    )

    booking_count = get_booking_count(
        args.trip,
        args.room
    )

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


if __name__ == "__main__":
    main()
