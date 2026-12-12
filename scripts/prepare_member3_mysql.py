"""Generate the CARE schema and fixtures for a new MySQL database."""

import argparse
from pathlib import Path
import re
import sys


DATABASE = Path(__file__).resolve().parents[1] / "database"
AUTO_ALTERS = re.compile(
    r"^ALTER TABLE rsy_\w+\s+MODIFY COLUMN \w+ INT NOT NULL AUTO_INCREMENT;",
    re.MULTILINE,
)
FIRST_FOREIGN_KEY = re.compile(
    r"^ALTER TABLE rsy_activity\s+ADD CONSTRAINT rsy_activity_ship_fk FOREIGN KEY",
    re.MULTILINE,
)
SCHEMA_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")


def read(name):
    return (DATABASE / name).read_text(encoding="utf-8")


def target_schema(sql, database_name):
    if not SCHEMA_NAME.fullmatch(database_name):
        raise ValueError("Use 1–64 letters, digits or underscores, starting with a letter.")
    return sql.replace("USE RSY_CARE;", f"USE `{database_name}`;").replace("'RSY_CARE'", f"'{database_name}'")


def bootstrap_sql(database_name):
    base = read("RSY_CARE_MySQL_Create_Tables.sql")
    extension = read("schema_update.sql")
    numbering = AUTO_ALTERS.findall(extension)
    first_link = FIRST_FOREIGN_KEY.search(base)
    if len(numbering) != 6 or not first_link:
        raise ValueError("The supplied schema changed. Review the initialization order against the current team files.")

    # MySQL rejects changes to AUTO_INCREMENT on keys already referenced by a foreign key.
    early_numbering = "\n".join(numbering + [read("migrations/member3_auto_ids.sql")])
    base = base[:first_link.start()] + early_numbering + "\n" + base[first_link.start():]
    scripts = (
        base,
        read("RSY_CARE_PartC_Sample_Data.sql"),
        AUTO_ALTERS.sub("", extension),
        read("part2_sample_data.sql"),
        read("migrations/member3_local_part1_checks.sql"),
        read("migrations/booking_price_snapshot.sql"),
        read("stored_procedures.sql"),
    )
    sql = target_schema("\n\n".join(scripts), database_name)
    # A pre-existing schema must stop the import before any application tables are touched.
    return sql.replace("CREATE DATABASE IF NOT EXISTS RSY_CARE;", f"CREATE DATABASE `{database_name}`;")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default="RSY_CARE_M3_DEV", help="a fresh schema name")
    args = parser.parse_args()
    try:
        sql = bootstrap_sql(args.database)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    sys.stdout.write(sql)


if __name__ == "__main__":
    main()
