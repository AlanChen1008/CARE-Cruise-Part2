
from db import get_db_connection

TRIP_ID = 4
ROOM_ID = 12
GROUP_ID = 4

connection = get_db_connection()
cursor = connection.cursor(buffered=True)

count_sql = """
    SELECT COUNT(*)
    FROM rsy_booking
    WHERE trip_id = %s AND room_id = %s
"""

try:
    connection.start_transaction()

    cursor.execute(count_sql, (TRIP_ID, ROOM_ID))
    before = cursor.fetchone()[0]

    print("Before transaction:", before)

    assert before == 0, "Test room is already booked."

    cursor.execute(
        """
        INSERT INTO rsy_booking
        (booking_date, group_id, room_id, trip_id)
        VALUES (CURRENT_DATE, %s, %s, %s)
        """,
        (GROUP_ID, ROOM_ID, TRIP_ID)
    )

    cursor.execute(count_sql, (TRIP_ID, ROOM_ID))
    inserted = cursor.fetchone()[0]

    print("After INSERT:", inserted)

    assert inserted == 1

    # Simulate a business failure
    try:
        raise RuntimeError("Simulated transaction failure.")
    except RuntimeError as e:
        print("Error:", e)
        connection.rollback()
        print("Transaction rolled back.")

finally:
    connection.rollback()
    cursor.close()
    connection.close()

connection = get_db_connection()
cursor = connection.cursor()

try:
    cursor.execute(count_sql, (TRIP_ID, ROOM_ID))
    after = cursor.fetchone()[0]

    print("After ROLLBACK:", after)

    assert before == 0 and inserted == 1 and after == 0

    print("Rollback test PASSED.")

finally:
    cursor.close()
    connection.close()
