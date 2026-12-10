
import threading

from mysql.connector import Error
from db import get_db_connection

barrier = threading.Barrier(2)


def transaction(name, first_room, second_room):

    connection = get_db_connection()
    cursor = connection.cursor(buffered=True)

    try:
        cursor.execute(
            "SET SESSION innodb_lock_wait_timeout = 10"
        )

        connection.start_transaction()

        cursor.execute(
            """
            SELECT room_id
            FROM rsy_stateroom
            WHERE room_id = %s
            FOR UPDATE
            """,
            (first_room,)
        )

        if cursor.fetchone() is None:
            raise RuntimeError("Test room does not exist.")

        print(f"{name}: Locked room {first_room}")

        barrier.wait(timeout=10)

        print(f"{name}: Requesting room {second_room}")

        cursor.execute(
            """
            SELECT room_id
            FROM rsy_stateroom
            WHERE room_id = %s
            FOR UPDATE
            """,
            (second_room,)
        )

        cursor.fetchone()

        connection.commit()

        print(f"{name}: COMMIT successful.")

    except Error as e:

        connection.rollback()

        print(f"{name}: Error {e.errno}")

        if e.errno == 1213:
            print(f"{name}: Deadlock detected.")
        elif e.errno == 1205:
            print(f"{name}: Lock wait timeout.")
        else:
            print(f"{name}: {e}")

        print(f"{name}: ROLLBACK completed.")

    except Exception as e:

        connection.rollback()
        print(f"{name}: {e}")

    finally:

        cursor.close()
        connection.close()


if __name__ == "__main__":

    thread1 = threading.Thread(
        target=transaction,
        args=("Transaction A", 3, 6)
    )

    thread2 = threading.Thread(
        target=transaction,
        args=("Transaction B", 6, 3)
    )

    thread1.start()
    thread2.start()

    thread1.join()
    thread2.join()

    print("Deadlock test completed.")
