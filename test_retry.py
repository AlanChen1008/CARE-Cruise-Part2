
from decimal import Decimal
from unittest.mock import patch, MagicMock
from mysql.connector import Error
from transactions import create_booking


first_connection = MagicMock()
second_connection = MagicMock()

first_cursor = first_connection.cursor.return_value
second_cursor = second_connection.cursor.return_value


# First attempt: simulate a deadlock

first_cursor.execute.side_effect = Error(
    msg="Deadlock found",
    errno=1213
)


# Second attempt: simulate successful queries

second_cursor.fetchone.side_effect = [

    # 1. Valid customer account
    {"user_id": 1},

    # 2. Valid room and rate
    {
        "rate_id": 1,
        "nightly_price": Decimal("125.25"),
        "total_nights": 5,
        "bed_count": 4
    },

    # 3. Trip has not departed
    {"before_departure": 1},

    # 4. Valid group ownership
    {"group_id": 4},

    # 6. Room is not booked
    None
]


second_cursor.fetchall.side_effect = [

    # 5. Passenger records
    [
        {"passenger_id": 1, "age": 25}
    ],

    # 7. No existing group bookings
    []
]


second_cursor.lastrowid = 100
second_cursor.rowcount = 1


with patch(
    "transactions.get_db_connection",
    side_effect=[
        first_connection,
        second_connection
    ]
) as mock_connection:

    result = create_booking(
        group_id=4,
        trip_id=4,
        room_id=12,
        user_id=1,
        expected_total_amount="626.25"
    )

    print("Simulated deadlock: Error 1213")
    print("Total attempts:", mock_connection.call_count)
    print("Final result:", result)

    assert mock_connection.call_count == 2
    assert result["success"] is True

    assert Decimal(
        result["confirmed_total_amount"]
    ) == Decimal("626.25")

    first_connection.rollback.assert_called_once()
    second_connection.commit.assert_called_once()

    print("Deadlock retry test PASSED.")
