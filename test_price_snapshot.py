
from decimal import Decimal
from unittest.mock import patch, MagicMock
from transactions import create_booking


def prepare_mock(nightly_price):

    connection = MagicMock()
    cursor = connection.cursor.return_value

    cursor.fetchone.side_effect = [

        # 1. Valid customer
        {"user_id": 1},

        # 2. Valid room and rate
        {
            "rate_id": 1,
            "nightly_price": Decimal(nightly_price),
            "total_nights": 5,
            "bed_count": 4
        },

        # 3. Trip has not departed
        {"before_departure": 1},

        # 4. Valid group ownership
        {"group_id": 1},

        # 6. Room is not booked
        None
    ]

    cursor.fetchall.side_effect = [

        # 5. Passenger records
        [
            {"passenger_id": 1, "age": 25},
            {"passenger_id": 2, "age": 3}
        ],

        # 7. No existing group bookings
        []
    ]

    cursor.lastrowid = 100
    cursor.rowcount = 1

    return connection, cursor


# =====================================================
# TEST 1: Stale quote rejection
# =====================================================

print("\n===== TEST 1: PRICE CHANGED =====")

connection, cursor = prepare_mock("150.25")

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

    assert result["success"] is False
    assert result["code"] == "PRICE_CHANGED"

    assert Decimal(
        result["current_total_amount"]
    ) == Decimal("751.25")

    connection.rollback.assert_called_once()
    connection.commit.assert_not_called()

    assert not any(
        "INSERT INTO rsy_booking" in call.args[0]
        for call in cursor.execute.call_args_list
    )

    print("Stale quote rejection PASSED.")


# =====================================================
# TEST 2: Confirmed price snapshot
# =====================================================

print("\n===== TEST 2: PRICE SNAPSHOT =====")

connection, cursor = prepare_mock("125.25")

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

    assert result["success"] is True

    assert Decimal(
        result["confirmed_nightly_price"]
    ) == Decimal("125.25")

    assert result["confirmed_total_nights"] == 5

    assert result["confirmed_paying_passengers"] == 1

    assert Decimal(
        result["confirmed_total_amount"]
    ) == Decimal("626.25")

    insert_sql, insert_values = cursor.execute.call_args.args

    assert "confirmed_total_amount" in insert_sql
    assert "start_datetime > CURRENT_TIMESTAMP" in insert_sql
    assert insert_values[-1] == 1

    assert insert_values[3:7] == (
        Decimal("125.25"),
        5,
        1,
        Decimal("626.25")
    )

    connection.commit.assert_called_once()
    connection.rollback.assert_not_called()

    print("Confirmed price snapshot PASSED.")


print("\nALL PRICE SNAPSHOT UNIT TESTS PASSED.")
