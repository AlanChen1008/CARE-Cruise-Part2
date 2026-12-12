"""Employee queries and record relationships."""

from datetime import date, timedelta

from flask import abort

from customer.data import db_cursor
from employee.catalog import Column, RESOURCES
from member3_common import integer, one, rows


PAGE_SIZE = 25
OPTION_QUERIES = {
    "ships": "SELECT ship_id AS value, ship_name AS label FROM rsy_ship ORDER BY label, value",
    "ports": "SELECT port_id AS value, CONCAT(port_name, ', ', country) AS label FROM rsy_port ORDER BY label, value",
    "room-types": "SELECT type_id AS value, type_name AS label FROM rsy_stateroom_type ORDER BY label, value",
    "trips": "SELECT trip_id AS value, trip_name AS label FROM rsy_trip ORDER BY start_datetime, value",
    "packages": "SELECT package_id AS value, package_name AS label FROM rsy_package ORDER BY label, value",
    "payment-methods": "SELECT DISTINCT payment_method AS value, payment_method AS label FROM rsy_payment ORDER BY label",
    "trip-rooms": """
        SELECT s.room_id AS value, CONCAT(s.room_number, ' · ', rt.type_name, ' · ', UPPER(s.room_location)) AS label
        FROM rsy_trip t JOIN rsy_stateroom s ON s.ship_id = t.ship_id
        JOIN rsy_stateroom_type rt ON rt.type_id = s.type_id
        WHERE t.trip_id = %s AND NOT EXISTS (
            SELECT 1 FROM rsy_trip_room_rate r WHERE r.trip_id = t.trip_id AND r.room_id = s.room_id
        ) ORDER BY s.room_number, value
    """,
}
STOP_COLUMNS = (Column("stop_sequence", "Order"), Column("port_name", "Port", link="ports", link_key="port_id"),
                Column("arrival_datetime", "Arrives", "datetime"), Column("departure_datetime", "Departs", "datetime"))
RATE_COLUMNS = (Column("room_number", "Stateroom", link="staterooms", link_key="room_id"),
                Column("trip_name", "Cruise", link="trips", link_key="trip_id"),
                Column("room_location", "Location"), Column("nightly_price", "Nightly rate", "money"))
STOP_QUERY = """
    SELECT i.*, p.port_name FROM rsy_trip_stop i JOIN rsy_port p ON p.port_id = i.port_id
"""
RATE_QUERY = """
    SELECT r.*, s.room_number, UPPER(s.room_location) AS room_location, t.trip_name FROM rsy_trip_room_rate r
    JOIN rsy_stateroom s ON s.room_id = r.room_id
    JOIN rsy_trip t ON t.trip_id = r.trip_id
"""
CHILDREN = {
    "stops": ("stop_id", STOP_QUERY, STOP_COLUMNS, "Itinerary stops", "stop"),
    "rates": ("rate_id", RATE_QUERY, RATE_COLUMNS, "Stateroom rates", "rate"),
}


def options(cursor, choice, trip_id=None):
    if choice.source:
        params = (trip_id,) if choice.source == "trip-rooms" else ()
        return rows(cursor, OPTION_QUERIES[choice.source], params)
    return [{"value": item, "label": item} for item in choice.choices]


def form_choices(fields, trip_id=None):
    with db_cursor() as cursor:
        return {field.key: options(cursor, field, trip_id) for field in fields if field.kind == "select"}


def date_argument(value):
    result = date.fromisoformat(value)
    if result.isoformat() != value or not 1000 <= result.year < 9999:
        raise ValueError
    return result


def list_records(resource, args):
    q = args.get("q", "").strip()[:120]
    values = {"q": q}
    conditions, params, errors = [], [], []
    if q:
        term = "%" + q.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "%"
        expressions = [f"{column} LIKE %s ESCAPE '!'" for column in resource.search]
        conditions.append("(" + " OR ".join(expressions) + ")")
        params.extend([term] * len(expressions))

    default = resource.default_order or resource.columns[0].key
    valid_sorts = {column.key for column in resource.columns}
    sort = args.get("sort", default.lstrip("-"))
    direction = args.get("direction", "desc" if default.startswith("-") else "asc")
    if sort not in valid_sorts or direction not in ("asc", "desc"):
        sort = default.lstrip("-")
        direction = "desc" if default.startswith("-") else "asc"
        errors.append("Select a listed sort option.")
    values.update(sort=sort, direction=direction)

    with db_cursor() as cursor:
        filter_options = {}
        for report_filter in resource.filters:
            key = report_filter.key
            selected = args.get(key, "")
            available = options(cursor, report_filter)
            filter_options[key] = available
            values[key] = selected
            if not selected:
                continue
            obj = next((item for item in available if str(item["value"]) == selected), None)
            if not obj:
                errors.append(f"Select a listed {report_filter.label.lower()}.")
                continue
            conditions.append(f"{report_filter.expression} = %s")
            params.append(obj["value"])

        if resource.date_field:
            start, end = args.get("from", ""), args.get("to", "")
            values.update({"from": start, "to": end})
            try:
                first = date_argument(start) if start else None
                last = date_argument(end) if end else None
                if first and last and first > last:
                    raise ValueError
                if first:
                    conditions.append(f"{resource.date_field} >= %s")
                    params.append(first)
                if last:
                    conditions.append(f"{resource.date_field} < %s")
                    params.append(last + timedelta(days=1))
            except ValueError:
                errors.append("Enter a valid date range with an end on or after the start.")

        if errors:
            return dict(items=[], count=0, page=1, pages=1, values=values, filter_options=filter_options,
                        errors=errors)

        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        count = one(cursor, f"SELECT COUNT(*) AS total FROM {resource.source}{where}", tuple(params))["total"]
        pages = max(1, (count + PAGE_SIZE - 1) // PAGE_SIZE)
        try:
            page = min(pages, integer(args.get("page", "1")))
        except ValueError:
            page = 1
        # Identifiers come from the catalog and the validated column whitelist.
        order = f" ORDER BY `{sort}` {direction}, e.{resource.key} {direction}"
        items = rows(cursor, resource.select + where + order + " LIMIT %s OFFSET %s",
                     (*params, PAGE_SIZE, (page - 1) * PAGE_SIZE))
    return dict(items=items, count=count, page=page, pages=pages, values=values,
                filter_options=filter_options, errors=errors)


def bookable_groups(cursor):
    return rows(cursor, """
        SELECT g.group_id, g.group_number, g.trip_id, t.trip_name, t.ship_id, u.username
        FROM rsy_travel_group g
        JOIN rsy_trip t ON t.trip_id = g.trip_id
        JOIN rsy_user u ON u.user_id = g.user_id AND u.role = 'CUSTOMER' AND u.is_active = TRUE
        WHERE t.start_datetime > CURRENT_TIMESTAMP
          AND NOT EXISTS (SELECT 1 FROM rsy_booking b WHERE b.group_id = g.group_id AND b.trip_id = t.trip_id)
        ORDER BY t.start_datetime, g.group_number, g.group_id
    """)


def get_record(cursor, resource, record_id):
    item = one(cursor, resource.select + f" WHERE e.{resource.key} = %s", (record_id,))
    if not item:
        abort(404)
    return item


def get_child(cursor, collection, trip_id, child_id):
    key, query, *_ = CHILDREN[collection]
    alias = "i" if collection == "stops" else "r"
    item = one(cursor, query + f" WHERE {alias}.trip_id = %s AND {alias}.{key} = %s", (trip_id, child_id))
    if not item:
        abort(404)
    return item


def record_sections(cursor, slug, record):
    sections = []

    def related(other, condition, value, title=None):
        resource = RESOURCES[other]
        items = rows(cursor, resource.select + f" WHERE {condition} ORDER BY e.{resource.key}", (value,))
        sections.append(dict(title=title or resource.label, slug=other, key=resource.key,
                             columns=resource.columns, items=items))

    def child(collection, query, params):
        key, _, columns, title, _ = CHILDREN[collection]
        sections.append(dict(title=title, collection=collection, key=key, columns=columns,
                             items=rows(cursor, query, params)))

    if slug == "ships":
        for other in ("trips", "staterooms", "restaurants", "activities"):
            related(other, "e.ship_id = %s", record["ship_id"])
    elif slug == "trips":
        child("stops", STOP_QUERY + " WHERE i.trip_id = %s ORDER BY stop_sequence", (record["trip_id"],))
        child("rates", RATE_QUERY + " WHERE r.trip_id = %s ORDER BY room_number, rate_id", (record["trip_id"],))
        related("bookings", "e.trip_id = %s", record["trip_id"])
    elif slug == "staterooms":
        child("rates", RATE_QUERY + " WHERE r.room_id = %s ORDER BY t.start_datetime, rate_id", (record["room_id"],))
        related("bookings", "e.room_id = %s", record["room_id"], "Stateroom reservations")
    elif slug == "room-types":
        related("staterooms", "e.type_id = %s", record["type_id"])
    elif slug == "ports":
        related("trips", "e.start_port_id = %s", record["port_id"], "Departures")
        related("trips", "e.end_port_id = %s", record["port_id"], "Arrivals")
    elif slug == "packages":
        related("purchases", "e.package_id = %s", record["package_id"])
    elif slug == "passengers":
        related("bookings", "e.group_id = %s", record["group_id"], "Travel group reservations")
        related("purchases", "e.passenger_id = %s", record["passenger_id"])
    elif slug in ("bookings", "travel-groups", "payments"):
        group_id = record["group_id"]
        related("passengers", "e.group_id = %s", group_id)
        if slug != "bookings":
            related("bookings", "e.group_id = %s", group_id)
        if slug != "payments":
            related("payments", "e.group_id = %s", group_id)
        related("purchases", "p.group_id = %s AND e.trip_id = g.trip_id", group_id)
    return sections
