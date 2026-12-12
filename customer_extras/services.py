"""Read and change a booking's package and payment ledger."""

from flask import abort

from customer import data
from member3_common import ChangeError, MAX_MONEY, ZERO, one, rows, transaction


PAYMENT_METHODS = ("Credit Card", "Debit Card", "Bank Transfer")
# Provisional team rule. Use the DB clock for both eligibility and the ledger insert.
PAYMENT_WINDOW = "t.end_datetime > CURRENT_TIMESTAMP"
PAYMENT_CLOSED = "This sailing has ended. Online payments are closed."


def booking_context(cursor, booking_id, user_id, lock=False):
    booking = data.owned_booking(cursor, booking_id, user_id)
    trip_id, group_id = booking["trip_id"], booking["group_id"]
    if lock:
        # Use the same named group lock as the portal's cancellation and traveler writes.
        data.lock_portal_group(cursor, group_id)
        if not one(cursor, """
            SELECT user_id FROM rsy_user
            WHERE user_id = %s AND role = 'CUSTOMER' AND is_active = TRUE LOCK IN SHARE MODE
        """, (user_id,)):
            abort(404)
        data.owned_group(cursor, trip_id, group_id, user_id, lock=True)
    travelers = data.group_passengers(cursor, group_id, lock=lock)
    # This current read must happen after the common lock. The original booking may have been cancelled.
    actual = one(cursor, """
        SELECT t.total_nights, t.start_datetime > CURRENT_TIMESTAMP AS before_departure
        FROM rsy_booking b
        JOIN rsy_trip t ON t.trip_id = b.trip_id
        JOIN rsy_stateroom s ON s.room_id = b.room_id AND s.ship_id = t.ship_id
        WHERE b.booking_id = %s AND b.group_id = %s AND b.trip_id = %s
    """ + (" LOCK IN SHARE MODE" if lock else ""), (booking_id, group_id, trip_id))
    if not actual:
        abort(404)
    return booking | actual, travelers


def purchase_history(cursor, group_id, trip_id, lock=False):
    return rows(cursor, """
        SELECT pp.purchase_id, pp.package_id, pp.passenger_id, pp.purchase_date, pp.total_amount,
               k.package_name, p.first_name, p.last_name
        FROM rsy_package_purchase pp
        JOIN rsy_package k ON k.package_id = pp.package_id
        JOIN rsy_passenger p ON p.passenger_id = pp.passenger_id
        WHERE p.group_id = %s AND pp.trip_id = %s
        ORDER BY pp.purchase_date DESC, pp.purchase_id DESC
    """ + (" LOCK IN SHARE MODE" if lock else ""), (group_id, trip_id))


def group_account(cursor, group_id, trip_id, lock=False):
    """Use the confirmed room charge and preserve readable legacy ledgers."""
    purchases = purchase_history(cursor, group_id, trip_id, lock)
    suffix = " LOCK IN SHARE MODE" if lock else ""
    payment_history = rows(cursor, """
        SELECT payment_id, payment_date, payment_amount, payment_method
        FROM rsy_payment WHERE group_id = %s
        ORDER BY payment_date DESC, payment_id DESC
    """ + suffix, (group_id,))
    rooms = rows(cursor, f"""
        SELECT b.trip_id, b.confirmed_nightly_price, b.confirmed_total_nights,
               b.confirmed_paying_passengers, b.confirmed_total_amount,
               s.ship_id AS room_ship_id, t.ship_id, {PAYMENT_WINDOW} AS payment_open
        FROM rsy_booking b
        JOIN rsy_trip t ON t.trip_id = b.trip_id
        JOIN rsy_stateroom s ON s.room_id = b.room_id
        WHERE b.group_id = %s
    """ + suffix, (group_id,))
    package_total = sum((entry["total_amount"] for entry in purchases), ZERO)
    paid = sum((entry["payment_amount"] for entry in payment_history), ZERO)

    reason = None
    room_quote = None
    payment_closed = None
    if not rooms:
        reason = "This group has no stateroom reservation on record."
    elif len(rooms) != 1:
        reason = "Manual Review Required. This group has multiple staterooms. Contact CARE to review the balance."
    else:
        room = rooms[0]
        if (room["trip_id"] != trip_id or room["room_ship_id"] != room["ship_id"]
                or room["confirmed_total_amount"] is None):
            reason = "Manual Review Required. The confirmed stateroom price is unavailable. Contact CARE."
        else:
            room_quote = dict(total=room["confirmed_total_amount"], nightly_price=room["confirmed_nightly_price"],
                              total_nights=room["confirmed_total_nights"], paying=room["confirmed_paying_passengers"])
            if not room["payment_open"]:
                payment_closed = PAYMENT_CLOSED

    room_total = room_quote["total"] if room_quote is not None else None
    total = room_total + package_total if room_total is not None else None
    return dict(
        room_quote=room_quote, room_total=room_total, package_total=package_total,
        total=total, paid=paid, remaining=max(ZERO, total - paid) if total is not None else None,
        credit=max(ZERO, paid - total) if total is not None else ZERO, reason=reason,
        payment_closed=payment_closed, payments=payment_history,
    )


def package_terms(package, nights):
    is_bar = package["package_name"].strip().casefold() == "unlimited bar"
    minimum = max(21 if is_bar else 5, package["minimum_age"] or 0)
    price = package["package_price"]
    charge = package["charge_type"]
    amount = None
    if price > ZERO and nights > 0:
        if charge == "PER_NIGHT":
            amount = price * nights
        elif charge == "PER_TRIP" and not is_bar:
            amount = price
    if amount is not None and amount > MAX_MONEY:
        amount = None
    return package | dict(minimum=minimum, amount=amount)


def package_catalog(cursor, nights):
    return [package_terms(package, nights) for package in rows(cursor, """
        SELECT package_id, package_name, package_price, charge_type, minimum_age
        FROM rsy_package ORDER BY package_id
    """)]


def package_quote(cursor, booking, travelers, passenger_id, package_id, lock=False):
    if not booking["before_departure"]:
        raise ChangeError("Package purchases close at departure.")
    traveler = next((guest for guest in travelers if guest["passenger_id"] == passenger_id), None)
    if not traveler:
        abort(404)
    suffix = " LOCK IN SHARE MODE" if lock else ""
    package = one(cursor, """
        SELECT package_id, package_name, package_price, charge_type, minimum_age
        FROM rsy_package WHERE package_id = %s
    """ + suffix, (package_id,))
    if not package:
        abort(404)
    offer = package_terms(package, booking["total_nights"])
    if traveler["age"] < offer["minimum"]:
        raise ChangeError(f"{package['package_name']} requires travelers to be at least {offer['minimum']}.", 400)
    if offer["amount"] is None:
        raise ChangeError("CARE needs to review the price or billing terms for this package.")
    if one(cursor, """
        SELECT purchase_id FROM rsy_package_purchase
        WHERE passenger_id = %s AND trip_id = %s AND package_id = %s LIMIT 1
    """ + suffix, (passenger_id, booking["trip_id"], package_id)):
        raise ChangeError("This traveler already has that package for this cruise.")
    return dict(traveler=traveler, offer=offer)


@transaction
def buy_package(cursor, booking_id, user_id, passenger_id, package_id, approved):
    booking, travelers = booking_context(cursor, booking_id, user_id, lock=True)
    current = package_quote(cursor, booking, travelers, passenger_id, package_id, lock=True)
    amount = current["offer"]["amount"]
    if f"{amount:.2f}" != approved:
        raise ChangeError("The package price changed. Review the current price and confirm again.")
    cursor.execute("""
        INSERT INTO rsy_package_purchase (purchase_date, total_amount, package_id, passenger_id, trip_id)
        SELECT CURRENT_DATE, %s, %s, %s, trip_id
        FROM rsy_trip WHERE trip_id = %s AND start_datetime > CURRENT_TIMESTAMP
    """, (amount, package_id, passenger_id, booking["trip_id"]))
    if cursor.rowcount != 1:
        raise ChangeError("Package purchases close at departure.")
    return cursor.lastrowid


def validate_payment(account, method, amount):
    if method not in PAYMENT_METHODS:
        raise ChangeError("Choose a listed simulated payment method.", 400)
    if block := account["reason"] or account.get("payment_closed"):
        raise ChangeError(block)
    if account["remaining"] <= ZERO:
        raise ChangeError("This travel group has no balance due.")
    if not ZERO < amount <= MAX_MONEY:
        raise ChangeError("Enter a positive payment up to $99,999,999.99.", 400)
    if amount > account["remaining"]:
        raise ChangeError("The payment amount exceeds the remaining balance.", 400)


def payment_state(account):
    return [f"{account['total']:.2f}", f"{account['paid']:.2f}"]


@transaction
def record_payment(cursor, booking_id, user_id, method, amount, approved_state):
    booking, _ = booking_context(cursor, booking_id, user_id, lock=True)
    account = group_account(cursor, booking["group_id"], booking["trip_id"], lock=True)
    if block := account["reason"] or account["payment_closed"]:
        raise ChangeError(block)
    if payment_state(account) != approved_state:
        raise ChangeError("The balance changed or this payment was already recorded. Review the balance and start again.")
    validate_payment(account, method, amount)
    cursor.execute(f"""
        INSERT INTO rsy_payment (payment_date, payment_amount, payment_method, group_id)
        SELECT CURRENT_DATE, %s, %s, %s
        FROM rsy_trip t WHERE t.trip_id = %s AND {PAYMENT_WINDOW}
    """, (amount, method, booking["group_id"], booking["trip_id"]))
    if cursor.rowcount != 1:
        raise ChangeError(PAYMENT_CLOSED)
    return cursor.lastrowid
