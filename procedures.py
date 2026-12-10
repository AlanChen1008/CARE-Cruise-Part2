
from db import get_db_connection


def _call_procedure(procedure_name, parameters):

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:

        cursor.callproc(
            procedure_name,
            parameters
        )

        results = []

        for result in cursor.stored_results():
            results.extend(result.fetchall())

        return results

    finally:

        cursor.close()
        connection.close()


def get_available_rooms(trip_id):

    return _call_procedure(
        "sp_get_available_rooms",
        (trip_id,)
    )


def get_trip_revenue(trip_id):

    return _call_procedure(
        "sp_get_trip_revenue",
        (trip_id,)
    )


def get_customer_bookings(user_id):

    return _call_procedure(
        "sp_get_customer_bookings",
        (user_id,)
    )


def get_trip_summary(trip_id):

    return _call_procedure(
        "sp_get_trip_summary",
        (trip_id,)
    )
