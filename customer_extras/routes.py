"""Customer checkout from an owned booking."""

from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, session, url_for
from flask_wtf.csrf import CSRFError
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from mysql.connector import Error

from auth.security import role_required
from customer import data
from customer_extras import services
from member3_common import ChangeError, ZERO, database_message, integer, positive_money


extras_bp = Blueprint("customer_extras", __name__, url_prefix="/customer")
QUOTE_SECONDS = 900


@extras_bp.before_request
@role_required("CUSTOMER")
def require_customer():
    pass


@extras_bp.after_request
def prevent_private_caching(response):
    response.cache_control.no_store = True
    return response


@extras_bp.errorhandler(Error)
def database_error(error):
    message, status = database_message(error)
    return render_template("customer/error.html", title="Booking services", message=message), status


@extras_bp.errorhandler(data.CustomerConflict)
def busy(error):
    return render_template("customer/error.html", title="Booking services", message=str(error)), 409


@extras_bp.errorhandler(CSRFError)
def csrf_error(_error):
    return render_template("customer/error.html", title="Form expired", message="Open your booking and try again."), 400


@extras_bp.errorhandler(404)
def unavailable(_error):
    return render_template("customer/error.html", title="Booking unavailable",
                           message="This record was not found in your customer portal."), 404


def serializer(action):
    return URLSafeTimedSerializer(current_app.secret_key, salt=f"care-checkout-{action}")


def quote_token(action, booking_id, approval):
    return serializer(action).dumps(dict(user=session["user_id"], booking=booking_id, approval=approval))


def approved_quote(action, booking_id):
    if set(request.form) != {"csrf_token", "quote"} or len(request.form.getlist("quote")) != 1:
        raise ChangeError("Submit the displayed confirmation form to approve the transaction.", 400)
    try:
        payload = serializer(action).loads(request.form["quote"], max_age=QUOTE_SECONDS)
    except SignatureExpired:
        raise ChangeError("This confirmation expired. Review the current amounts and try again.") from None
    except BadSignature:
        raise ChangeError("This confirmation could not be verified. Review the current amounts and try again.", 400) from None
    if payload["user"] != session["user_id"] or payload["booking"] != booking_id:
        abort(404)
    return payload["approval"]


def packages_page(booking_id, status=200, error=None, allow_review=True):
    selected = {"passenger": request.args.get("passenger", ""), "package": request.args.get("package", "")}
    with data.db_cursor() as cursor:
        booking, travelers = services.booking_context(cursor, booking_id, session["user_id"])
        catalog = services.package_catalog(cursor, booking["total_nights"])
        purchases = services.purchase_history(cursor, booking["group_id"], booking["trip_id"])
        review, token = None, None
        if allow_review and (selected["passenger"] or selected["package"]):
            try:
                passenger_id = integer(selected["passenger"])
                package_id = integer(selected["package"])
                review = services.package_quote(cursor, booking, travelers, passenger_id, package_id)
                token = quote_token("package", booking_id, {
                    "passenger": passenger_id, "package": package_id, "amount": f"{review['offer']['amount']:.2f}",
                })
            except ValueError:
                error, status = "Choose a traveler and a package.", 400
            except ChangeError as conflict:
                error, status = str(conflict), conflict.status
    return render_template("customer_extras/packages.html", booking=booking, travelers=travelers, catalog=catalog,
                           selected=selected, purchases=purchases, review=review, token=token, error=error,
                           total=sum((entry["total_amount"] for entry in purchases), ZERO)), status


@extras_bp.route("/bookings/<int:booking_id>/packages", methods=["GET", "POST"])
def packages(booking_id):
    if request.method == "GET":
        return packages_page(booking_id)
    try:
        approval = approved_quote("package", booking_id)
        purchase_id = services.buy_package(booking_id, session["user_id"], approval["passenger"],
                                           approval["package"], approval["amount"])
    except ChangeError as error:
        return packages_page(booking_id, error.status, str(error), allow_review=False)
    flash(f"Package purchase #{purchase_id} recorded.", "success")
    return redirect(url_for(".packages", booking_id=booking_id, _anchor="purchase-history"), 303)


def payment_context(booking_id):
    with data.db_cursor() as cursor:
        booking, travelers = services.booking_context(cursor, booking_id, session["user_id"])
        account = services.group_account(cursor, booking["group_id"], booking["trip_id"], travelers)
    return booking, account


def payment_page(booking_id, status=200, error=None):
    booking, account = payment_context(booking_id)
    return render_template("customer_extras/payment.html", booking=booking, account=account,
                           methods=services.PAYMENT_METHODS, error=error), status


@extras_bp.route("/bookings/<int:booking_id>/payment", methods=["GET", "POST"])
def payment(booking_id):
    if request.method == "GET":
        return payment_page(booking_id)
    try:
        approved = approved_quote("payment", booking_id)
        amount = positive_money(approved["amount"])
        payment_id = services.record_payment(booking_id, session["user_id"], approved["method"], amount, approved["state"])
    except ChangeError as error:
        return payment_page(booking_id, error.status, str(error))
    flash(f"Simulated payment #{payment_id} recorded.", "success")
    return redirect(url_for(".payment", booking_id=booking_id, _anchor="payment-history"), 303)


@extras_bp.post("/bookings/<int:booking_id>/payment/review")
def review_payment(booking_id):
    booking, account = payment_context(booking_id)
    method = request.form.get("method", "").strip()
    entered = request.form.get("amount", "").strip()
    amount = account["remaining"]
    try:
        if entered:
            amount = positive_money(entered)
        if amount is None:
            raise ChangeError(account["reason"])
        services.validate_payment(account, method, amount)
    except ValueError:
        message, status = "Enter a positive USD amount with up to two decimal places.", 400
    except ChangeError as error:
        message, status = str(error), error.status
    else:
        approval = dict(method=method, amount=f"{amount:.2f}", state=services.payment_state(account))
        return render_template("customer_extras/review_payment.html", booking=booking, account=account,
                               method=method, amount=amount,
                               token=quote_token("payment", booking_id, approval))
    return render_template("customer_extras/payment.html", booking=booking, account=account,
                           methods=services.PAYMENT_METHODS, error=message,
                           selected_method=method, entered=entered), status
