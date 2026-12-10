
import threading
from transactions import create_booking
from db import get_db_connection

TRIP_ID = 2
ROOM_ID = 6

barrier = threading.Barrier(2)


def book_room(customer_name, group_id):

    print(f"{customer_name}: Ready to book.")

    barrier.wait()

    result = create_booking(
        group_id=group_id,
        trip_id=TRIP_ID,
        room_id=ROOM_ID
    )

    print(f"{customer_name}: {result}")


if __name__ == "__main__":

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT COUNT(*)
        FROM rsy_booking
        WHERE trip_id = %s AND room_id = %s
        """,
        (TRIP_ID, ROOM_ID)
    )

    count = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    if count != 0:
        raise SystemExit("Test room is already booked.")

    thread1 = threading.Thread(
        target=book_room,
        args=("Customer A", 2)
    )

    thread2 = threading.Thread(
        target=book_room,
        args=("Customer B", 22)
    )

    print("Starting concurrent booking test...\n")

    thread1.start()
    thread2.start()

    thread1.join()
    thread2.join()

    print("\nConcurrent booking test completed.")
