
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        use_pure=True
    )

if __name__ == "__main__":
    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        print("Database connected successfully!")

        cursor.execute("SHOW TABLES")

        for table in cursor.fetchall():
            print(table[0])

    finally:
        cursor.close()
        connection.close()
