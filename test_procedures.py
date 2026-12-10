
from pprint import pprint

from procedures import (
    get_available_rooms,
    get_trip_revenue,
    get_customer_bookings,
    get_trip_summary
)


if __name__ == "__main__":

    print("\n===== TEST 1: AVAILABLE ROOMS =====")
    pprint(get_available_rooms(4))

    print("\n===== TEST 2: TRIP REVENUE =====")
    pprint(get_trip_revenue(1))

    print("\n===== TEST 3: CUSTOMER BOOKINGS =====")
    pprint(get_customer_bookings(1))

    print("\n===== TEST 4: TRIP SUMMARY =====")
    pprint(get_trip_summary(1))

    print("\nAll stored procedure calls completed.")
