
from transactions import create_booking
from db import get_db_connection


def get_user_id(username):

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT user_id
            FROM rsy_user
            WHERE username = %s
              AND role = 'CUSTOMER'
              AND is_active = TRUE
            """,
            (username,)
        )

        user = cursor.fetchone()

        if not user:
            raise RuntimeError("Test user not found.")

        return user[0]

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":

    user1 = get_user_id("test_customer")
    user2 = get_user_id("test_customer2")

    print("\n===== TEST 1: UNAUTHORIZED BOOKING =====")

    result = create_booking(
        group_id=4,
        trip_id=4,
        room_id=12,
        user_id=user2
    )

    print(result)

    assert result["success"] is False
    assert result["message"] == (
        "Invalid travel group or access denied."
    )

    print("Ownership validation PASSED.")


    print("\n===== TEST 2: AUTHORIZED BOOKING =====")

    result = create_booking(
        group_id=4,
        trip_id=4,
        room_id=12,
        user_id=user1
    )

    print(result)

    assert result["success"] is True

    print("Authorized booking PASSED.")


    print("\n===== TEST 3: DUPLICATE BOOKING =====")

    result = create_booking(
        group_id=24,
        trip_id=4,
        room_id=12,
        user_id=user2
    )

    print(result)

    assert result["success"] is False
    assert result["message"] == (
        "This room is already booked."
    )

    print("Duplicate booking prevention PASSED.")

    print("\nAll booking tests PASSED.")
