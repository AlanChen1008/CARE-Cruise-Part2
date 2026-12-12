"""Employee writes with server-side validation and integrity checks."""

from datetime import datetime
import re

from flask import abort

from customer.data import group_booking_count, lock_portal_group
from employee.catalog import RATE_FIELDS, ROOM_LOCATIONS, STOP_FIELDS
from employee.services import CHILDREN, get_child
from member3_common import ChangeError, integer, one, positive_money, rows, transaction


TIME = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
DATETIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}(?::[0-9]{2})?")
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


def form_values(fields, form):
    submitted = {field.key: form.get(field.key, "").strip() for field in fields}
    values, errors = {}, {}
    for field in fields:
        try:
            values[field.key] = parse_field(field, submitted[field.key])
        except ValueError as error:
            errors[field.key] = str(error)
    return values, submitted, errors


def parse_field(field, value):
    if not value:
        if field.required:
            raise ValueError(f"Enter {field.label.lower()}.")
        return None

    if field.kind == "select":
        if field.source:
            try:
                return integer(value)
            except ValueError:
                raise ValueError(f"Choose a listed {field.label.lower()}.") from None
        if value not in field.choices:
            raise ValueError(f"Choose a listed {field.label.lower()}.")
        return value

    if field.kind == "int":
        try:
            return integer(value, field.minimum, field.maximum)
        except ValueError:
            raise ValueError(f"Enter a whole number from {field.minimum:,} to {field.maximum:,}.") from None

    if field.kind == "money":
        try:
            return positive_money(value)
        except ValueError:
            raise ValueError("Enter a positive USD amount with up to two decimal places.") from None

    if field.kind == "datetime":
        if DATETIME.fullmatch(value):
            try:
                return datetime.fromisoformat(value)
            except ValueError:
                pass
        raise ValueError("Enter a valid date and time.")

    if field.kind == "time":
        if not TIME.fullmatch(value):
            raise ValueError("Enter a 24-hour time in HH:MM format.")
        return value

    if len(value) > field.limit or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError(f"Use up to {field.limit} characters without control characters.")
    if field.kind == "email" and not EMAIL.fullmatch(value):
        raise ValueError("Enter a valid email address.")
    if field.kind == "phone" and (not re.fullmatch(r"\+?[0-9 ().-]+", value) or not any(c.isdigit() for c in value)):
        raise ValueError("Use digits and standard phone separators.")
    return value


def lock_row(cursor, table, key, record_id):
    record = one(cursor, f"SELECT * FROM {table} WHERE {key} = %s FOR UPDATE", (record_id,))
    if not record:
        abort(404)
    return record


def write_record(cursor, table, key, record_id, values):
    # All column names come from server-side field definitions.
    if record_id is None:
        names = ", ".join(values)
        placeholders = ", ".join(["%s"] * len(values))
        cursor.execute(f"INSERT INTO {table} ({names}) VALUES ({placeholders})", tuple(values.values()))
        return cursor.lastrowid
    assignments = ", ".join(f"{name} = %s" for name in values)
    cursor.execute(f"UPDATE {table} SET {assignments} WHERE {key} = %s", (*values.values(), record_id))
    return record_id


def validate_trip(cursor, values, current):
    start, end = values["start_datetime"], values["end_datetime"]
    nights = (end.date() - start.date()).days
    if end <= start or nights < 1:
        raise ChangeError("Enter an arrival after departure and allow at least one calendar night.", 400)
    values["total_nights"] = nights

    if current:
        trip_id = current["trip_id"]
        dates_changed = any(values[key] != current[key] for key in ("start_datetime", "end_datetime", "total_nights"))
        ship_changed = values["ship_id"] != current["ship_id"]
        if dates_changed or ship_changed:
            if one(cursor, "SELECT booking_id FROM rsy_booking WHERE trip_id = %s LIMIT 1 FOR UPDATE", (trip_id,)):
                raise ChangeError("The sailing dates and assigned ship are locked while the cruise has reservations.")
        if dates_changed and one(cursor, """
            SELECT stop_id FROM rsy_trip_stop
            WHERE trip_id = %s AND (arrival_datetime < %s OR departure_datetime > %s) LIMIT 1
        """, (trip_id, start, end)):
            raise ChangeError("Adjust the itinerary stops before changing these sailing dates.")
        if ship_changed and (
            one(cursor, "SELECT rate_id FROM rsy_trip_room_rate WHERE trip_id = %s LIMIT 1", (trip_id,))
            or one(cursor, "SELECT group_id FROM rsy_travel_group WHERE trip_id = %s LIMIT 1", (trip_id,))
        ):
            raise ChangeError("Remove rates and resolve the travel groups before changing the assigned ship.")
        if not dates_changed and not ship_changed:
            return

    ship_id = values["ship_id"]
    if not one(cursor, "SELECT ship_id FROM rsy_ship WHERE ship_id = %s FOR UPDATE", (ship_id,)):
        raise ChangeError("Select an existing ship.", 400)
    trip_id = current["trip_id"] if current else 0
    if one(cursor, """
        SELECT trip_id FROM rsy_trip WHERE ship_id = %s AND trip_id <> %s
        AND start_datetime < %s AND end_datetime > %s LIMIT 1 FOR UPDATE
    """, (ship_id, trip_id, end, start)):
        raise ChangeError("This ship already has a cruise during these dates.")


def validate_room(cursor, values, current):
    room_id = current["room_id"]
    classification_changed = (
        values["ship_id"] != current["ship_id"] or values["type_id"] != current["type_id"]
        or values["room_location"] != current["room_location"].upper()
    )
    if not classification_changed:
        return
    if one(cursor, "SELECT booking_id FROM rsy_booking WHERE room_id = %s LIMIT 1 FOR UPDATE", (room_id,)):
        raise ChangeError("Ship, type and location are locked while the stateroom has reservations.")
    if one(cursor, "SELECT rate_id FROM rsy_trip_room_rate WHERE room_id = %s LIMIT 1 FOR UPDATE", (room_id,)):
        raise ChangeError("Remove the stateroom's cruise rates before changing its ship, type or location.")


def lock_passenger_group(cursor, passenger_id):
    passenger = one(cursor, "SELECT group_id FROM rsy_passenger WHERE passenger_id = %s", (passenger_id,))
    if not passenger:
        abort(404)
    group_id = passenger["group_id"]
    lock_portal_group(cursor, group_id)
    return lock_row(cursor, "rsy_travel_group", "group_id", group_id)


def validate_passenger(cursor, values, current, group):
    group_id = group["group_id"]
    if current["group_id"] != group_id:
        raise ChangeError("The traveler changed groups. Reload the record.")
    if values["age"] == current["age"]:
        return
    if (group_booking_count(cursor, group["trip_id"], group_id, lock=True)
        or one(cursor, "SELECT payment_id FROM rsy_payment WHERE group_id = %s LIMIT 1 FOR UPDATE", (group_id,))
        or one(cursor, "SELECT purchase_id FROM rsy_package_purchase WHERE passenger_id = %s LIMIT 1 FOR UPDATE",
               (current["passenger_id"],))):
        raise ChangeError("Traveler age is locked while the group has a booking or financial record.")


@transaction
def save_record(cursor, slug, resource, record_id, values):
    group = lock_passenger_group(cursor, record_id) if slug == "passengers" else None
    current = lock_row(cursor, resource.table, resource.key, record_id) if record_id is not None else None
    values = values.copy()
    if slug == "trips":
        validate_trip(cursor, values, current)
    elif slug == "staterooms" and current:
        validate_room(cursor, values, current)
    elif slug == "restaurants":
        opens, closes = values["open_time"], values["close_time"]
        if (opens, closes) != ("00:00", "00:00") and opens >= closes:
            raise ChangeError("Closing time must be later than opening time. For all-day service use 00:00 for both.", 400)
    elif slug == "passengers":
        validate_passenger(cursor, values, current, group)
    return write_record(cursor, resource.table, resource.key, record_id, values)


@transaction
def delete_record(cursor, resource, record_id):
    lock_row(cursor, resource.table, resource.key, record_id)
    cursor.execute(f"DELETE FROM {resource.table} WHERE {resource.key} = %s", (record_id,))


def child_fields(collection, child_id):
    if collection == "stops":
        return STOP_FIELDS
    return RATE_FIELDS if child_id is None else RATE_FIELDS[1:]


def validate_stop(cursor, trip, stop_id, values):
    arrival, departure = values["arrival_datetime"], values["departure_datetime"]
    if not trip["start_datetime"] <= arrival < departure <= trip["end_datetime"]:
        raise ChangeError("Stop arrival and departure must be in order and within the sailing dates.", 400)
    others = rows(cursor, """
        SELECT stop_sequence, arrival_datetime, departure_datetime
        FROM rsy_trip_stop WHERE trip_id = %s AND stop_id <> %s FOR UPDATE
    """, (trip["trip_id"], stop_id or 0))
    sequence = values["stop_sequence"]
    for stop in others:
        if sequence == stop["stop_sequence"]:
            raise ChangeError("This itinerary already uses that stop sequence.")
        if sequence < stop["stop_sequence"] and departure > stop["arrival_datetime"]:
            raise ChangeError("Departure must occur before the next stop arrives.", 400)
        if sequence > stop["stop_sequence"] and arrival < stop["departure_datetime"]:
            raise ChangeError("Arrival must occur after the previous stop departs.", 400)


def validate_rate(cursor, trip, room_id, nightly_price):
    room = lock_row(cursor, "rsy_stateroom", "room_id", room_id)
    if room["ship_id"] != trip["ship_id"]:
        raise ChangeError("The stateroom must belong to the cruise's assigned ship.", 400)
    booking = one(cursor, """
        SELECT confirmed_total_amount FROM rsy_booking WHERE trip_id = %s AND room_id = %s FOR UPDATE
    """, (trip["trip_id"], room_id))
    if booking:
        if nightly_price is None or booking["confirmed_total_amount"] is None:
            raise ChangeError("A rate with an active reservation cannot be deleted or changed without a confirmed price.")
        before_departure = one(cursor, """
            SELECT start_datetime > CURRENT_TIMESTAMP AS allowed FROM rsy_trip WHERE trip_id = %s
        """, (trip["trip_id"],))["allowed"]
        if not before_departure:
            raise ChangeError("This sailing has already departed. Its booked rates are locked.")

    if nightly_price is None:
        return
    location = room["room_location"].strip().upper()
    if location not in ROOM_LOCATIONS:
        raise ChangeError("Set a valid stateroom location before pricing this room.", 400)
    contenders = rows(cursor, """
        SELECT UPPER(TRIM(s.room_location)) AS location, r.nightly_price
        FROM rsy_trip_room_rate r JOIN rsy_stateroom s ON s.room_id = r.room_id
        WHERE r.trip_id = %s AND s.room_id <> %s AND s.type_id = %s AND s.ship_id = %s
        LOCK IN SHARE MODE
    """, (trip["trip_id"], room_id, room["type_id"], room["ship_id"]))
    rank = ROOM_LOCATIONS.index(location)
    for contender in contenders:
        if contender["location"] not in ROOM_LOCATIONS:
            continue
        other_rank = ROOM_LOCATIONS.index(contender["location"])
        price = contender["nightly_price"]
        if (other_rank < rank and price > nightly_price) or (other_rank > rank and price < nightly_price):
            raise ChangeError("For the same room type, rates must rise from Forward to Aft, Port and Starboard.", 400)


@transaction
def change_child(cursor, collection, trip_id, child_id, values=None):
    trip = lock_row(cursor, "rsy_trip", "trip_id", trip_id)
    table = "rsy_trip_stop" if collection == "stops" else "rsy_trip_room_rate"
    key = CHILDREN[collection][0]
    current = get_child(cursor, collection, trip_id, child_id) if child_id is not None else None

    # Member 2 takes a lock on the rate when confirming a reservation. Check after taking the same lock.
    if collection == "rates":
        if current:
            current = lock_row(cursor, table, key, child_id)
        room_id = current["room_id"] if current else values["room_id"]
        validate_rate(cursor, trip, room_id, values["nightly_price"] if values else None)

    if values is None:
        cursor.execute(f"DELETE FROM {table} WHERE {key} = %s AND trip_id = %s", (child_id, trip_id))
        return None

    if collection == "stops":
        validate_stop(cursor, trip, child_id, values)
    write_values = values | {"trip_id": trip_id} if current is None else values
    return write_record(cursor, table, key, child_id, write_values)
