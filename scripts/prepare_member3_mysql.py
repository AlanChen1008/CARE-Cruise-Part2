
"""Generate the complete CARE database initialization SQL."""

import argparse
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "database"

AUTO_ALTERS = re.compile(
    r"^ALTER TABLE rsy_\w+\s+"
    r"MODIFY COLUMN \w+ INT NOT NULL AUTO_INCREMENT;",
    re.MULTILINE
)

FIRST_FOREIGN_KEY = re.compile(
    r"^ALTER TABLE rsy_activity\s+"
    r"ADD CONSTRAINT rsy_activity_ship_fk FOREIGN KEY",
    re.MULTILINE
)

SCHEMA_NAME = re.compile(
    r"[A-Za-z][A-Za-z0-9_]{0,63}"
)


def read(name):

    return (DATABASE / name).read_text(
        encoding="utf-8"
    )


def bootstrap_sql(database_name):

    base = read(
        "RSY_CARE_MySQL_Create_Tables.sql"
    )

    extension = read(
        "schema_update.sql"
    )

    numbering = AUTO_ALTERS.findall(extension)

    first_link = FIRST_FOREIGN_KEY.search(base)

    if len(numbering) != 6 or not first_link:
        raise ValueError(
            "The supplied schema changed. "
            "Review the initialization order "
            "against the current team files."
        )

    # Apply AUTO_INCREMENT before the original
    # foreign key constraints are created.

    early_numbering = "\n".join(
        numbering + [
            read("migrations/member3_auto_ids.sql")
        ]
    )

    base = (
        base[:first_link.start()]
        + early_numbering
        + "\n"
        + base[first_link.start():]
    )

    # Complete database initialization sequence

    scripts = (

        # 1. Original Part I database structure
        base,

        # 2. Original Part I sample data
        read(
            "RSY_CARE_PartC_Sample_Data.sql"
        ),

        # 3. Authentication and group ownership
        AUTO_ALTERS.sub("", extension),

        # 4. Part II sample data
        read(
            "part2_sample_data.sql"
        ),

        # 5. Normalize sample data and restore CHECKs
        read(
            "migrations/member3_local_part1_checks.sql"
        ),

        # 6. Booking price snapshot migration
        read(
            "migrations/booking_price_snapshot.sql"
        ),

        # 7. Stored procedures
        read(
            "stored_procedures.sql"
        ),
    )

    sql = "\n\n".join(scripts)

    sql = sql.replace(
        "CREATE DATABASE IF NOT EXISTS RSY_CARE;",
        f"CREATE DATABASE `{database_name}`;"
    )

    sql = sql.replace(
        "USE RSY_CARE;",
        f"USE `{database_name}`;"
    )

    return sql.replace(
        "'RSY_CARE'",
        f"'{database_name}'"
    )


def main():

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--database",
        default="RSY_CARE_M3_DEV",
        help="Name of a fresh database schema"
    )

    args = parser.parse_args()

    if not SCHEMA_NAME.fullmatch(args.database):

        parser.error(
            "Use a schema name of 1-64 letters, "
            "digits or underscores, starting with a letter."
        )

    try:

        sql = bootstrap_sql(args.database)

    except (OSError, ValueError) as error:

        parser.exit(1, f"{error}\n")

    sys.stdout.write(sql)


if __name__ == "__main__":
    main()
