import os

from flask import Flask, jsonify
from db import get_db_connection
from auth.routes import auth_bp
from customer.routes import customer_bp
from customer_extras.routes import extras_bp
from employee.routes import employee_bp
from flask_wtf.csrf import CSRFProtect
app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
csrf = CSRFProtect(app)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.register_blueprint(auth_bp)
app.register_blueprint(customer_bp)
app.register_blueprint(employee_bp)
app.register_blueprint(extras_bp)

@app.route("/")
def home():
    return "Welcome to RSY CARE Cruise Management System"


@app.route("/api/ships")
def get_ships():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute("SELECT * FROM rsy_ship")
        ships = cursor.fetchall()
        return jsonify(ships)

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    app.run(port=5001)
