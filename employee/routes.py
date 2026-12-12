"""Employee dashboard, catalog and operational records."""

from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFError
from mysql.connector import Error

from auth.security import role_required
from customer import data
from customer_extras.services import group_account
from employee import analytics, mutations, services
from employee.catalog import NAVIGATION, RESOURCES
from member3_common import ChangeError, database_message, integer, one
from transactions import create_booking


employee_bp = Blueprint("employee", __name__, url_prefix="/employee")


@employee_bp.before_request
@role_required("EMPLOYEE")
def require_employee():
    pass


@employee_bp.after_request
def prevent_private_caching(response):
    response.cache_control.no_store = True
    return response


@employee_bp.context_processor
def navigation():
    return dict(employee_navigation=NAVIGATION, employee_resources=RESOURCES)


@employee_bp.errorhandler(ChangeError)
@employee_bp.errorhandler(data.CustomerConflict)
def change_error(error):
    return render_template("employee/error.html", message=str(error)), getattr(error, "status", 409)


@employee_bp.errorhandler(Error)
def database_error(error):
    message, status = database_message(error)
    return render_template("employee/error.html", message=message), status


@employee_bp.errorhandler(CSRFError)
def csrf_error(_error):
    return render_template("employee/error.html", message="This form expired. Open the page and try again."), 400


@employee_bp.errorhandler(404)
def missing_record(_error):
    return render_template("employee/error.html", message="This record could not be found."), 404


def get_resource(slug):
    resource = RESOURCES.get(slug)
    if resource is None:
        abort(404)
    return resource


def cancel_block(cursor, booking):
    if booking["trip_id"] != booking["group_trip_id"]:
        return "This reservation needs a travel group review."
    if not booking["user_id"]:
        return "This legacy reservation has no customer account. Review its ownership before cancellation."
    if not booking["upcoming"]:
        return "This sailing has already departed."
    return data.cancellation_block(cursor, booking["trip_id"], booking["group_id"])


@employee_bp.get("/")
def index():
    return redirect(url_for(".dashboard"))


@employee_bp.get("/dashboard")
def dashboard():
    return render_template("employee/dashboard.html", **analytics.dashboard())


@employee_bp.get("/<slug>")
def records(slug):
    resource = get_resource(slug)
    result = services.list_records(resource, request.args)
    return render_template("employee/list.html", slug=slug, resource=resource, **result), (
        400 if result["errors"] else 200
    )


@employee_bp.route("/bookings/new", methods=["GET", "POST"])
def book_stateroom():
    submitted = request.method == "POST"
    selection = request.form if submitted else request.args
    raw_group = selection.get("group_id", "")
    raw_room = selection.get("room_id", "")
    try:
        group_id = integer(raw_group) if raw_group else None
        room_id = integer(raw_room) if raw_room else None
    except ValueError:
        raise ChangeError("Choose a valid travel group and stateroom.", 400) from None

    message, status = None, 200
    if submitted:
        if group_id is None or room_id is None:
            raise ChangeError("Choose a travel group and stateroom before confirming.", 400)
        with data.db_cursor() as cursor:
            group = one(cursor, "SELECT trip_id FROM rsy_travel_group WHERE group_id = %s", (group_id,))
            if not group:
                abort(404)
            data.lock_portal_group(cursor, group_id)
            result = create_booking(
                group_id=group_id, trip_id=group["trip_id"], room_id=room_id, user_id=session["user_id"],
                expected_total_amount=selection.get("estimate"), actor_role="EMPLOYEE",
            )
        if result["success"]:
            flash("Stateroom reserved. The confirmed price has been saved.", "success")
            return redirect(url_for(".detail", slug="bookings", record_id=result["booking_id"]), 303)
        message, status = result["message"], 409

    # Read a new quote after the transaction, including after PRICE_CHANGED.
    with data.db_cursor() as cursor:
        groups = services.bookable_groups(cursor)
        group = next((item for item in groups if item["group_id"] == group_id), None)
        travelers = data.group_passengers(cursor, group_id) if group else []
    rooms = data.available_rooms(group) if group else []
    room = next((item for item in rooms if item["room_id"] == room_id), None)
    quote = data.estimate(room, travelers) if room and travelers and len(travelers) <= room["bed_count"] else None
    if group_id and not group and not message:
        message, status = "Choose an unbooked group with an active customer on a future sailing.", 409
    if group and room_id and not quote and not message:
        message, status = "Choose an available stateroom that fits the travelers in this group.", 409
    return render_template("employee/new_booking.html", slug="bookings", groups=groups, group=group, rooms=rooms,
                           room=room, quote=quote, message=message), status


@employee_bp.get("/<slug>/<int:record_id>")
def detail(slug, record_id):
    resource = get_resource(slug)
    with data.db_cursor() as cursor:
        record = services.get_record(cursor, resource, record_id)
        sections = services.record_sections(cursor, slug, record)
        account = group_account(cursor, record["group_id"], record.get("group_trip_id", record.get("trip_id"))) if (
            slug in ("bookings", "payments", "travel-groups")
        ) else None
        block = cancel_block(cursor, record) if slug == "bookings" else None
    return render_template("employee/detail.html", slug=slug, resource=resource, record=record, sections=sections,
                           account=account, block=block)


def write_error(error):
    if isinstance(error, Error):
        return database_message(error)
    return str(error), getattr(error, "status", 409)


@employee_bp.route("/<slug>/new", methods=["GET", "POST"])
@employee_bp.route("/<slug>/<int:record_id>/edit", methods=["GET", "POST"])
def edit(slug, record_id=None):
    resource = get_resource(slug)
    if not resource.fields or (record_id is None and not resource.create):
        abort(404)
    current = {}
    if record_id is not None:
        with data.db_cursor() as cursor:
            current = services.get_record(cursor, resource, record_id)
    fields = resource.fields
    errors, message, status = {}, None, 200
    values = current
    if request.method == "POST":
        parsed, values, errors = mutations.form_values(fields, request.form)
        status = 400 if errors else 200
        if not errors:
            try:
                saved = mutations.save_record(slug, resource, record_id, parsed)
            except (ChangeError, data.CustomerConflict, Error) as error:
                message, status = write_error(error)
            else:
                flash(f"{resource.singular.capitalize()} {'added' if record_id is None else 'updated'}.", "success")
                return redirect(url_for(".detail", slug=slug, record_id=saved), 303)

    back = url_for(".detail", slug=slug, record_id=record_id) if record_id is not None else url_for(".records", slug=slug)
    return render_template("employee/form.html", slug=slug, fields=fields, values=values, errors=errors,
                           message=message, note=resource.note, choices=services.form_choices(fields), back=back,
                           title=f"{'Add' if record_id is None else 'Edit'} {resource.singular}"), status


@employee_bp.route("/<slug>/<int:record_id>/delete", methods=["GET", "POST"])
def delete(slug, record_id):
    resource = get_resource(slug)
    if not resource.delete:
        abort(404)
    with data.db_cursor() as cursor:
        record = services.get_record(cursor, resource, record_id)
    message, status = None, 200
    if request.method == "POST":
        try:
            mutations.delete_record(resource, record_id)
        except (ChangeError, Error) as error:
            message, status = write_error(error)
        else:
            flash(f"{resource.singular.capitalize()} deleted.", "success")
            return redirect(url_for(".records", slug=slug), 303)
    return render_template("employee/confirm.html", slug=slug, message=message,
                           title=f"Delete {resource.singular}?", action="Delete record",
                           summary=f"{record[resource.columns[0].key]} (ID {record_id})",
                           instruction="Records in use by other modules must be resolved before deletion.",
                           back=url_for(".detail", slug=slug, record_id=record_id)), status


@employee_bp.route("/trips/<int:trip_id>/<collection>/new", methods=["GET", "POST"])
@employee_bp.route("/trips/<int:trip_id>/<collection>/<int:child_id>/edit", methods=["GET", "POST"])
def edit_child(trip_id, collection, child_id=None):
    if collection not in services.CHILDREN:
        abort(404)
    with data.db_cursor() as cursor:
        trip = services.get_record(cursor, RESOURCES["trips"], trip_id)
        current = services.get_child(cursor, collection, trip_id, child_id) if child_id is not None else {}
    fields = mutations.child_fields(collection, child_id)
    errors, message, status = {}, None, 200
    values = current
    if request.method == "POST":
        parsed, values, errors = mutations.form_values(fields, request.form)
        status = 400 if errors else 200
        if not errors:
            try:
                mutations.change_child(collection, trip_id, child_id, parsed)
            except (ChangeError, Error) as error:
                message, status = write_error(error)
            else:
                flash(f"{services.CHILDREN[collection][4].capitalize()} saved.", "success")
                return redirect(url_for(".detail", slug="trips", record_id=trip_id, _anchor=collection), 303)

    title = f"{'Add' if child_id is None else 'Edit'} {services.CHILDREN[collection][4]}"
    note = trip["trip_name"]
    if collection == "rates":
        if current:
            note += f" · Stateroom {current['room_number']} ({current['room_location']})"
        note += ". For comparable room types, price locations in this order: Forward, Aft, Port, Starboard."
    return render_template("employee/form.html", slug="trips", title=title, note=note, fields=fields,
                           values=values, errors=errors, message=message,
                           choices=services.form_choices(fields, trip_id),
                           back=url_for(".detail", slug="trips", record_id=trip_id, _anchor=collection)), status


@employee_bp.route("/trips/<int:trip_id>/<collection>/<int:child_id>/delete", methods=["GET", "POST"])
def delete_child(trip_id, collection, child_id):
    if collection not in services.CHILDREN:
        abort(404)
    with data.db_cursor() as cursor:
        child = services.get_child(cursor, collection, trip_id, child_id)
    message, status = None, 200
    back = url_for(".detail", slug="trips", record_id=trip_id, _anchor=collection)
    if request.method == "POST":
        try:
            mutations.change_child(collection, trip_id, child_id)
        except (ChangeError, Error) as error:
            message, status = write_error(error)
        else:
            flash(f"{services.CHILDREN[collection][4].capitalize()} deleted.", "success")
            return redirect(back, 303)
    label = services.CHILDREN[collection][4]
    summary = child["port_name"] if collection == "stops" else f"{child['trip_name']} · Stateroom {child['room_number']}"
    return render_template("employee/confirm.html", slug="trips", title=f"Delete {label}?",
                           action=f"Delete {label}", summary=summary, back=back, message=message,
                           instruction="Rates for booked staterooms cannot be deleted." if collection == "rates" else None), status


@employee_bp.route("/bookings/<int:record_id>/cancel", methods=["GET", "POST"])
def cancel_booking(record_id):
    with data.db_cursor() as cursor:
        booking = services.get_record(cursor, RESOURCES["bookings"], record_id)
        block = cancel_block(cursor, booking)
    if block:
        raise ChangeError(block)
    if request.method == "POST":
        data.cancel_booking(record_id, booking["user_id"])
        flash(f"Booking #{record_id} cancelled. The travel group has been retained.", "success")
        return redirect(url_for(".records", slug="bookings"), 303)
    return render_template("employee/confirm.html", slug="bookings", title="Cancel reservation?",
                           action="Cancel reservation", summary=f"Booking #{record_id} · {booking['trip_name']}",
                           instruction="This releases the stateroom and keeps the saved travel group.",
                           back=url_for(".detail", slug="bookings", record_id=record_id))
