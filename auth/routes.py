
from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from mysql.connector import IntegrityError
from db import get_db_connection
from auth.security import role_required
import re

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not username or not email or not password:
            return render_template(
                "auth/register.html",
                error="All fields are required."
            ), 400

        if len(username) > 50 or len(email) > 100:
            return render_template(
                "auth/register.html",
                error="Username or email is too long."
            ), 400

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            return render_template(
                "auth/register.html",
                error="Invalid email address."
            ), 400

        if not 8 <= len(password) <= 128:
            return render_template(
                "auth/register.html",
                error="Password must contain 8-128 characters."
            ), 400

        password_hash = generate_password_hash(password)

        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            sql = """
                INSERT INTO rsy_user
                (username, email, password_hash, role)
                VALUES (%s, %s, %s, %s)
            """

            cursor.execute(
                sql,
                (username, email, password_hash, "CUSTOMER")
            )

            connection.commit()

            return render_template(
                "auth/register.html",
                success="Registration successful!"
            ), 201

        except IntegrityError as e:
            connection.rollback()

            if e.errno != 1062:
                raise

            return render_template(
                "auth/register.html",
                error="Username or email already exists."
            ), 409

        finally:
            cursor.close()
            connection.close()

    return render_template("auth/register.html")



@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            return render_template(
                "auth/login.html",
                error="Username and password are required."
            ), 400

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            sql = """
                SELECT user_id, username, password_hash,
                       role, is_active
                FROM rsy_user
                WHERE username = %s
            """

            cursor.execute(sql, (username,))
            user = cursor.fetchone()

        finally:
            cursor.close()
            connection.close()

        if (
            not user
            or not user["is_active"]
            or not check_password_hash(
                user["password_hash"], password
            )
        ):
            return render_template(
                "auth/login.html",
                error="Invalid username or password."
            ), 401

        session.clear()

        session["user_id"] = user["user_id"]
        session["username"] = user["username"]
        session["role"] = user["role"]

        if user["role"] == "EMPLOYEE":
            return redirect(
                url_for("auth.employee_dashboard")
            )

        return redirect(
            url_for("auth.customer_dashboard")
        )

    return render_template("auth/login.html")


@auth_bp.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return redirect(url_for("auth.login"))


@auth_bp.route("/customer/dashboard")
@role_required("CUSTOMER")
def customer_dashboard():

    return render_template("auth/dashboard.html")


@auth_bp.route("/employee/dashboard")
@role_required("EMPLOYEE")
def employee_dashboard():

    return render_template("auth/dashboard.html")
