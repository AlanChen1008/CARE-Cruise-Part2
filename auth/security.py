
from functools import wraps
from flask import session, redirect, url_for, abort
from db import get_db_connection


def role_required(required_role):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return redirect(url_for("auth.login"))

            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)

            try:
                cursor.execute(
                    """
                    SELECT role, is_active
                    FROM rsy_user
                    WHERE user_id = %s
                    """,
                    (session["user_id"],)
                )

                user = cursor.fetchone()

            finally:
                cursor.close()
                connection.close()

            if not user or not user["is_active"]:
                session.clear()
                return redirect(url_for("auth.login"))

            if user["role"] != required_role:
                abort(403)

            return function(*args, **kwargs)

        return wrapper

    return decorator
