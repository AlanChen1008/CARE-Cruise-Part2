
from decimal import Decimal
from unittest.mock import patch, MagicMock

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


def prepare_mock(
    active=True,
    owned=True,
    departed=False,
    booked=False,
    group_booked=False
):

    connection = MagicMock()
    cursor = connection.cursor.return_value

    cursor.fetchone.side_effect = [
        {"user_id": 1} if active else None,

        {
            "rate_id": 1,
            "nightly_price": Decimal("125.25"),
            "total_nights": 5,
            "bed_count": 4
        },

        {"before_departure": int(not departed)},

        {"group_id": 1} if owned else None,

        {"booking_id": 99} if booked else None
    ]

    cursor.fetchall.side_effect = [

        [{"passenger_id": 1, "age": 25}],

        [{"booking_id": 98}] if group_booked else []
    ]

    cursor.lastrowid = 100
    cursor.rowcount = 1

    return connection


def run_test(name, expected_message=None, **options):

    print(f"\n===== {name} =====")

    connection = prepare_mock(**options)

    with patch(
        "transactions.get_db_connection",
        return_value=connection
    ):

        result = create_booking(
            group_id=1,
            trip_id=1,
            room_id=1,
            user_id=1,
            expected_total_amount="626.25"
        )

    print(result)

    if expected_message is None:

        assert result["success"] is True

        assert Decimal(
            result["confirmed_total_amount"]
        ) == Decimal("626.25")

        connection.commit.assert_called_once()
        connection.rollback.assert_not_called()

    else:

        assert result["success"] is False
        assert result["message"] == expected_message

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()

    print(f"{name}: PASSED")


if __name__ == "__main__":

    run_test(
        "TEST 1: INVALID ACCOUNT",
        "Invalid or inactive customer account.",
        active=False
    )

    run_test(
        "TEST 2: UNAUTHORIZED GROUP",
        "Invalid travel group or access denied.",
        owned=False
    )

    run_test(
        "TEST 3: DEPARTED TRIP",
        "This trip has already departed.",
        departed=True
    )

    run_test(
        "TEST 4: DUPLICATE ROOM BOOKING",
        "This room is already booked.",
        booked=True
    )

    run_test(
        "TEST 5: EXISTING GROUP BOOKING",
        "This travel group already has a booking.",
        group_booked=True
    )

    run_test(
        "TEST 6: SUCCESSFUL BOOKING"
    )

    print("\nALL BOOKING UNIT TESTS PASSED.")
