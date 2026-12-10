"""Create an active local employee account using the existing password hashing convention."""

import argparse
from getpass import getpass
import re

from mysql.connector import Error
from werkzeug.security import generate_password_hash

from db import get_db_connection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    parser.add_argument("email")
    args = parser.parse_args()
    username = args.username.strip()
    email = args.email.strip().lower()
    if not 1 <= len(username) <= 50 or any(ord(char) < 32 for char in username):
        parser.error("Use a username of 1–50 characters.")
    if len(email) > 100 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        parser.error("Use a valid email of at most 100 characters.")
    password = getpass("Employee password (8–128 characters): ")
    if not 8 <= len(password) <= 128 or password != getpass("Repeat password: "):
        parser.error("The passwords must match and contain 8–128 characters.")

    try:
        with get_db_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO rsy_user (username, email, password_hash, role)
                    VALUES (%s, %s, %s, 'EMPLOYEE')
                """, (username, email, generate_password_hash(password)))
                connection.commit()
    except Error as error:
        if error.errno == 1062:
            parser.exit(1, "That username or email already exists. Use another local employee identity.\n")
        parser.exit(1, f"Could not create the employee (MySQL error {error.errno}). Check your schema and .env.\n")
    print(f"Employee account created for {username}.")


if __name__ == "__main__":
    main()
