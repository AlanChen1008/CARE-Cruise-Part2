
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

    # Validate customer account
    {"user_id": 1},

    # Validate trip and room
    {"rate_id": 1, "nightly_price": 200},

    # Validate travel group ownership
    {"group_id": 4},

    # No existing booking
    None
]

second_cursor.lastrowid = 100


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
        user_id=1
    )

    print("Simulated deadlock: Error 1213")
    print("Total attempts:", mock_connection.call_count)
    print("Final result:", result)

    assert mock_connection.call_count == 2
    assert result["success"] is True

    first_connection.rollback.assert_called_once()
    second_connection.commit.assert_called_once()

    print("Deadlock retry test PASSED.")
