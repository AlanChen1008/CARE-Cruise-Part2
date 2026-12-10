"""Shared transaction and input handling for the employee and booking extras."""

from decimal import Decimal
from functools import wraps
import re
import time

from flask import current_app
from mysql.connector import Error

from customer.data import db_cursor


MAX_ID = 2_147_483_647
MAX_MONEY = Decimal("99999999.99")
ZERO = Decimal("0.00")


class ChangeError(Exception):
    def __init__(self, message, status=409):
        super().__init__(message)
        self.status = status


def integer(value, minimum=1, maximum=MAX_ID):
    if not re.fullmatch(r"[0-9]{1,10}", value):
        raise ValueError
    result = int(value)
    if not minimum <= result <= maximum:
        raise ValueError
    return result


def positive_money(value):
    if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,2})?", value):
        raise ValueError
    amount = Decimal(value).quantize(Decimal("0.01"))
    if amount <= ZERO:
        raise ValueError
    return amount


def one(cursor, sql, params=()):
    cursor.execute(sql, params)
    return cursor.fetchone()


def rows(cursor, sql, params=()):
    cursor.execute(sql, params)
    return cursor.fetchall()


def transaction(operation):
    """Retry a rolled-back InnoDB transaction after a deadlock or lock timeout."""
    @wraps(operation)
    def write(*args, **kwargs):
        for attempt in range(3):
            try:
                with db_cursor(write=True) as cursor:
                    return operation(cursor, *args, **kwargs)
            except Error as error:
                if error.errno not in (1205, 1213) or attempt == 2:
                    raise
                time.sleep(0.05 * (attempt + 1))
    return write


def database_message(error):
    current_app.logger.warning("Member 3 database request failed (MySQL %s)", error.errno)
    messages = {
        1048: ("A required field is missing.", 400),
        1062: ("A record with these identifying values already exists.", 409),
        1205: ("This record is busy. Review the current data and try again.", 409),
        1213: ("This record is busy. Review the current data and try again.", 409),
        1264: ("A value is outside the supported range.", 400),
        1292: ("Enter a valid date or time in the supported range.", 400),
        1364: ("A database field is missing a default. Ask the database administrator to check the Member 3 migration.", 503),
        1406: ("A value is longer than the database allows.", 400),
        1451: ("This record is still referenced. Review its related records before deleting it.", 409),
        1452: ("A selected related record no longer exists. Reload and select an available record.", 409),
        3819: ("These values violate a database business rule.", 400),
        4025: ("These values violate a database business rule.", 400),
    }
    return messages.get(error.errno, ("The database is temporarily unavailable. Try again shortly.", 503))
