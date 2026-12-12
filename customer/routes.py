from datetime import date
import re

from flask import (
    Blueprint, abort, current_app, flash, redirect, render_template,
    request, session, url_for,
)
from flask_wtf.csrf import CSRFError
from mysql.connector import Error, IntegrityError

from auth.security import role_required
from procedures import get_customer_bookings
from transactions import create_booking
from customer import data


customer_bp = Blueprint("customer", __name__, url_prefix="/customer")

PASSENGER_FIELDS = (
    ("first_name", "First name", 50, True),
    ("last_name", "Last name", 50, True),
    ("age", "Age", 3, True),
    ("address", "Address", 200, True),
    ("nationality", "Nationality", 50, True),
    ("gender", "Gender", 20, False),
    ("email", "Email", 100, False),
    ("phone", "Phone", 20, False),
)
EMAIL = re.compile(r"[^@\s\x00-\x1f\x7f]+@[^@\s\x00-\x1f\x7f]+\.[^@\s\x00-\x1f\x7f]+")


@customer_bp.before_request
@role_required("CUSTOMER")
def require_customer():
    pass


@customer_bp.after_request
def prevent_private_caching(response):
    response.cache_control.no_store = True
    return response


@customer_bp.errorhandler(Error)
def database_error(error):
    current_app.logger.warning("Customer request failed with database error %s", error.errno)
    if error.errno in (1062, 1205, 1213):
        return error_page("Please try again", "A concurrent change prevented this request.", 409)
    return error_page("Service unavailable", "CARE could not load or save your information. Please try again shortly.", 503)


@customer_bp.errorhandler(data.CustomerConflict)
def customer_conflict(error):
    return error_page("Change unavailable", str(error), 409)


@customer_bp.errorhandler(CSRFError)
def csrf_error(_error):
    return error_page("Form expired", "Reload the page and submit the form again.", 400)


@customer_bp.errorhandler(404)
def record_not_found(_error):
    return error_page("Page unavailable", "This record could not be found in your customer portal.", 404)


def error_page(title, message, status):
    return render_template("customer/error.html", title=title, message=message), status


def integer(value, minimum=1, maximum=2147483647):
    if not re.fullmatch(r"[0-9]{1,10}", value):
        raise ValueError
    number = int(value)
    if not minimum <= number <= maximum:
        raise ValueError
    return number


def optional_room():
    value = request.args.get("room_id")
    if not value:
        return None
    try:
        return integer(value)
    except ValueError:
        abort(400)


def filter_date(value):
    if not value:
        return None
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError
    return date.fromisoformat(value)


@customer_bp.get("/dashboard")
def dashboard():
    return render_template("customer/dashboard.html", trips=data.list_trips(featured=True))


@customer_bp.get("/trips")
def trips():
    ports = data.fetch_all("SELECT port_id, port_name FROM rsy_port ORDER BY port_name")
    filters = {key: request.args.get(key, "").strip() for key in ("port", "from", "to", "nights")}
    try:
        port = integer(filters["port"]) if filters["port"] else None
        if port is not None and port not in {item["port_id"] for item in ports}:
            raise ValueError
        nights = integer(filters["nights"]) if filters["nights"] else None
        start, end = filter_date(filters["from"]), filter_date(filters["to"])
    except ValueError:
        return render_template("customer/trips.html", ports=ports, filters=filters,
                               error="Select a listed port, valid dates, and a positive number of nights."), 400
    if start and end and start > end:
        return render_template("customer/trips.html", ports=ports, filters=filters,
                               error="Enter an end date on or after the start date."), 400
    return render_template("customer/trips.html", ports=ports, filters=filters,
                           trips=data.list_trips(port, start, end, nights))


@customer_bp.get("/trips/<int:trip_id>")
def trip_detail(trip_id):
    trip = data.get_trip(trip_id)
    return render_template("customer/trip.html", trip=trip, **data.trip_details(trip))


@customer_bp.get("/trips/<int:trip_id>/rooms")
def rooms(trip_id):
    trip = data.get_trip(trip_id)
    return render_template("customer/rooms.html", trip=trip, rooms=data.available_rooms(trip))


def choose_room(trip, room_id):
    if not trip["before_departure"]:
        raise data.CustomerConflict("This sailing has already departed.")
    room = next((row for row in data.available_rooms(trip) if row["room_id"] == room_id), None)
    if not room:
        raise data.CustomerConflict("This stateroom is unavailable for the selected cruise. Saved travel groups are available under Travel groups.")
    return room


@customer_bp.get("/trips/<int:trip_id>/rooms/<int:room_id>")
def select_group(trip_id, room_id):
    trip = data.get_trip(trip_id)
    room = choose_room(trip, room_id)
    groups = data.list_groups(session["user_id"], trip_id)
    return render_template("customer/groups.html", trip=trip, room=room, groups=groups)


@customer_bp.get("/groups")
def groups():
    return render_template("customer/groups.html", groups=data.list_groups(session["user_id"]))


@customer_bp.post("/trips/<int:trip_id>/groups")
def create_group(trip_id):
    room_id = optional_room()
    group_id = data.create_group(trip_id, session["user_id"])
    flash("Travel group saved. Add your travelers below.", "success")
    return redirect(url_for(".group_detail", trip_id=trip_id, group_id=group_id, room_id=room_id), 303)


def group_context(trip_id, group_id):
    with data.db_cursor() as cursor:
        group = data.owned_group(cursor, trip_id, group_id, session["user_id"])
        passengers = data.group_passengers(cursor, group_id)
        booked = data.group_booking_count(cursor, trip_id, group_id)
    return group, passengers, booked


@customer_bp.get("/trips/<int:trip_id>/groups/<int:group_id>")
def group_detail(trip_id, group_id):
    group, passengers, booked = group_context(trip_id, group_id)
    return render_template("customer/group.html", trip=data.get_trip(trip_id),
                           group=group, passengers=passengers, booked=booked, room_id=optional_room())


@customer_bp.route("/trips/<int:trip_id>/groups/<int:group_id>/passengers/new", methods=["GET", "POST"])
@customer_bp.route("/trips/<int:trip_id>/groups/<int:group_id>/passengers/<int:passenger_id>",
                   methods=["GET", "POST"])
def passenger(trip_id, group_id, passenger_id=None):
    group, passengers, booked = group_context(trip_id, group_id)
    room_id = optional_room()
    if passenger_id is None:
        if booked:
            raise data.CustomerConflict("Adding travelers requires an unbooked group.")
        values = {}
    else:
        values = next((item for item in passengers if item["passenger_id"] == passenger_id), None)
        if values is None:
            abort(404)
    errors = {}
    if request.method == "POST":
        values = {name: request.form.get(name, "").strip() for name, *_ in PASSENGER_FIELDS}
        for name, label, limit, required in PASSENGER_FIELDS:
            value = values[name]
            if required and not value:
                errors[name] = f"Enter {label.lower()}."
            elif len(value) > limit or any(ord(char) < 32 for char in value):
                errors[name] = f"Use up to {limit} characters without control characters."
        try:
            age = integer(values["age"], 0, 125)
        except ValueError:
            errors["age"] = "Enter a whole age from 0 to 125."
        if values["email"] and not EMAIL.fullmatch(values["email"]):
            errors["email"] = "Enter a valid email address."
        phone = values["phone"]
        if phone and (not re.fullmatch(r"\+?[0-9 ().-]+", phone) or not any(c.isdigit() for c in phone)):
            errors["phone"] = "Enter a phone number with digits and standard separators."
        if not errors:
            fields = tuple(age if name == "age" else values[name] or None
                           for name, *_ in PASSENGER_FIELDS)
            data.save_passenger(trip_id, group_id, session["user_id"], passenger_id, fields)
            flash("Traveler saved.", "success")
            return redirect(url_for(".group_detail", trip_id=trip_id, group_id=group_id, room_id=room_id), 303)
    return render_template("customer/passenger.html", trip_id=trip_id, group=group,
                           passenger_id=passenger_id, room_id=room_id, booked=booked,
                           values=values, errors=errors, fields=PASSENGER_FIELDS), 400 if errors else 200


@customer_bp.route("/trips/<int:trip_id>/rooms/<int:room_id>/groups/<int:group_id>/review",
                   methods=["GET", "POST"])
def review_booking(trip_id, room_id, group_id):
    user_id = session["user_id"]
    submitted = request.method == "POST"
    trip = data.get_trip(trip_id)
    if submitted:
        # Authorize before contending for the group lock, then read a fresh snapshot.
        with data.db_cursor() as cursor:
            data.owned_group(cursor, trip_id, group_id, user_id)
    with data.db_cursor() as cursor:
        if submitted:
            data.lock_portal_group(cursor, group_id)
        group = data.owned_group(cursor, trip_id, group_id, user_id)
        passengers = data.group_passengers(cursor, group_id)
        booked = data.group_booking_count(cursor, trip_id, group_id)
        room = choose_room(trip, room_id)
        quote = data.estimate(room, passengers)
        problem = None
        if booked:
            problem = "Use an unbooked travel group. Additional rooms for this group require assistance."
        elif not passengers:
            problem = "Add at least one traveler to this group."
        elif len(passengers) > room["bed_count"]:
            problem = "This group exceeds the stateroom capacity. Choose a larger stateroom."
        error = problem
        if submitted and not problem:
            # The echo detects a changed quote. Calculation always uses stored data.
            if request.form.get("estimate") != f"{quote['total']:.2f}":
                error = "The estimate changed. Review the current estimate and confirm again."
            else:
                result = create_booking(
                    group_id=group_id, trip_id=trip_id, room_id=room_id, user_id=user_id,
                    expected_total_amount=request.form.get("estimate"),
                )
                if result["success"]:
                    flash(f"Stateroom reserved. Booking #{result['booking_id']}.", "success")
                    return redirect(url_for(".booking_detail", booking_id=result["booking_id"]), 303)
                error = f"{result['message']} Your travel group is still saved."
                if result.get("code") == "PRICE_CHANGED":
                    # Reload availability outside this read snapshot before inviting confirmation again.
                    trip = data.get_trip(trip_id)
                    room = choose_room(trip, room_id)
                    quote = data.estimate(room, passengers)
                    if len(passengers) > room["bed_count"]:
                        problem = "This group exceeds the updated stateroom capacity."
                        error = problem
    return render_template("customer/review.html", trip=trip, group=group, room=room,
                           passengers=passengers, quote=quote, error=error, can_confirm=not problem), (
                               409 if submitted and error else 200
                           )


@customer_bp.get("/bookings")
def bookings():
    return render_template("customer/bookings.html", bookings=get_customer_bookings(session["user_id"]))


@customer_bp.get("/bookings/<int:booking_id>")
def booking_detail(booking_id):
    with data.db_cursor() as cursor:
        booking = data.owned_booking(cursor, booking_id, session["user_id"])
        passengers = data.group_passengers(cursor, booking["group_id"])
        block = data.cancellation_block(cursor, booking["trip_id"], booking["group_id"])
    return render_template("customer/booking.html", booking=booking, passengers=passengers, block=block)


@customer_bp.route("/bookings/<int:booking_id>/cancel", methods=["GET", "POST"])
def cancel_booking(booking_id):
    user_id = session["user_id"]
    if request.method == "POST":
        data.cancel_booking(booking_id, user_id)
        flash(f"Booking #{booking_id} was cancelled. Your travel group is still saved.", "success")
        return redirect(url_for(".bookings"), 303)
    with data.db_cursor() as cursor:
        booking = data.owned_booking(cursor, booking_id, user_id)
        block = data.cancellation_block(cursor, booking["trip_id"], booking["group_id"])
    if block:
        raise data.CustomerConflict(block)
    return render_template("customer/cancel.html", booking=booking)


@customer_bp.route("/profile", methods=["GET", "POST"])
def profile():
    user_id = session["user_id"]
    errors = {}
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        if not username or len(username) > 50 or any(ord(c) < 32 for c in username):
            errors["username"] = "Enter a username of 1 to 50 characters without control characters."
        if len(email) > 100 or not EMAIL.fullmatch(email):
            errors["email"] = "Enter a valid email address up to 100 characters."
        if not errors:
            try:
                with data.db_cursor(write=True) as cursor:
                    cursor.execute("""
                        SELECT user_id FROM rsy_user
                        WHERE user_id = %s AND role = 'CUSTOMER' AND is_active = TRUE
                        FOR UPDATE
                    """, (user_id,))
                    if not cursor.fetchone():
                        abort(404)
                    cursor.execute("""
                        UPDATE rsy_user SET username = %s, email = %s WHERE user_id = %s
                    """, (username, email, user_id))
            except IntegrityError as error:
                if error.errno != 1062:
                    raise
                return render_template("customer/profile.html", values=dict(username=username, email=email),
                                       errors={"duplicate": "This username or email is already in use."}), 409
            session["username"] = username
            flash("Profile saved.", "success")
            return redirect(url_for(".profile"), 303)
        values = dict(username=username, email=email)
    else:
        accounts = data.fetch_all("SELECT username, email FROM rsy_user WHERE user_id = %s", (user_id,))
        if not accounts:
            abort(404)
        values = accounts[0]
    return render_template("customer/profile.html", values=values, errors=errors), 400 if errors else 200
