"""Install booking snapshots and updated CARE routines on an existing Part II schema."""

import argparse
from getpass import getpass

import mysql.connector

from scripts.prepare_member3_mysql import SCHEMA_NAME, read, target_schema


BASE_COUNTS = {"tables": 16, "foreign_keys": 22, "auto_increment": 14, "enforced_checks": 13}
SNAPSHOT_TYPES = {
    "confirmed_nightly_price": "decimal(10,2)",
    "confirmed_total_nights": "int",
    "confirmed_paying_passengers": "int",
    "confirmed_total_amount": "decimal(12,2)",
}
ROUTINES = {
    "sp_get_available_rooms", "sp_get_customer_bookings", "sp_get_trip_revenue", "sp_get_trip_summary",
}


def execute_script(cursor, sql):
    cursor.execute(sql)
    while True:
        if cursor.with_rows:
            cursor.fetchall()
        if not cursor.nextset():
            break


def verify_base(cursor):
    cursor.execute("""
        SELECT
            (SELECT COUNT(*) FROM information_schema.tables
             WHERE table_schema = DATABASE() AND table_type = 'BASE TABLE') AS tables,
            (SELECT COUNT(*) FROM information_schema.table_constraints
             WHERE constraint_schema = DATABASE() AND constraint_type = 'FOREIGN KEY') AS foreign_keys,
            (SELECT COUNT(*) FROM information_schema.columns
             WHERE table_schema = DATABASE() AND extra LIKE '%auto_increment%') AS auto_increment,
            (SELECT COUNT(*) FROM information_schema.table_constraints
             WHERE constraint_schema = DATABASE() AND constraint_type = 'CHECK' AND enforced = 'YES') AS enforced_checks
    """)
    observed = cursor.fetchone()
    if observed != BASE_COUNTS:
        raise ValueError(f"Unsupported baseline. Expected {BASE_COUNTS}; found {observed}. Review the schema with Member 2.")

    cursor.execute("""
        SELECT column_name AS name, column_type AS data_type, is_nullable AS nullable, column_default AS default_value
        FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = 'rsy_booking'
    """)
    columns = {column["name"]: column for column in cursor.fetchall()}
    if not {"booking_id", "booking_date", "trip_id", "group_id", "room_id"} <= columns.keys():
        raise ValueError("The baseline rsy_booking table is missing required columns.")
    observed_snapshots = SNAPSHOT_TYPES.keys() & columns.keys()
    if observed_snapshots and observed_snapshots != SNAPSHOT_TYPES.keys():
        raise ValueError("The snapshot columns are partially installed. Review the existing DDL before retrying.")
    for name in observed_snapshots:
        column = columns[name]
        if (column["data_type"], column["nullable"], column["default_value"]) != (SNAPSHOT_TYPES[name], "YES", None):
            raise ValueError(f"Unexpected definition for {name}. Review the existing DDL before retrying.")
    return bool(observed_snapshots)


def upgrade(connection, database, check_only=False):
    with connection.cursor(dictionary=True, buffered=True) as cursor:
        cursor.execute("SELECT DATABASE() AS database_name")
        if cursor.fetchone()["database_name"] != database:
            raise ValueError("The connected schema does not match the selected upgrade target.")
        snapshot_present = verify_base(cursor)
        if check_only:
            return f"Baseline verified. Snapshot columns {'present' if snapshot_present else 'pending'}."
        if not snapshot_present:
            execute_script(cursor, target_schema(read("migrations/booking_price_snapshot.sql"), database))
        if not verify_base(cursor):
            raise ValueError("The snapshot migration did not install its four columns.")
        execute_script(cursor, target_schema(read("stored_procedures.sql"), database))
        cursor.execute("""
            SELECT routine_name AS name FROM information_schema.routines
            WHERE routine_schema = DATABASE() AND routine_type = 'PROCEDURE'
        """)
        if not ROUTINES <= {row["name"] for row in cursor.fetchall()}:
            raise ValueError("The expected stored procedures could not be verified.")
        return "Verified four snapshot columns and four updated stored procedures."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", required=True, help="existing schema to upgrade")
    parser.add_argument("--user", required=True, help="MySQL account with schema migration permissions")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=3306)
    parser.add_argument("--socket", help="optional path to a local MySQL socket")
    parser.add_argument("--prompt-password", action="store_true", help="read the MySQL password from the terminal")
    parser.add_argument("--check", action="store_true", help="verify the baseline without writing")
    args = parser.parse_args()
    if not SCHEMA_NAME.fullmatch(args.database):
        parser.error("Use 1–64 letters, digits or underscores, starting with a letter.")
    password = getpass("MySQL password: ") if args.prompt_password else ""
    try:
        with mysql.connector.connect(
            host=args.host, port=args.port, unix_socket=args.socket, database=args.database,
            user=args.user, password=password, use_pure=True, allow_local_infile=False,
        ) as connection:
            print(upgrade(connection, args.database, args.check))
    except (OSError, ValueError, mysql.connector.Error) as error:
        parser.exit(1, f"Upgrade stopped. {error}\n")


if __name__ == "__main__":
    main()
