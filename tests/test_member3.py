"""Member 3 tests. Database cases use an opt-in disposable loopback schema."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
import os
import re
from threading import Barrier, Event, current_thread
import unittest
from unittest.mock import patch
from uuid import uuid4

from dotenv import load_dotenv
from mysql.connector import Error
from mysql.connector.connection import MySQLConnection

from customer import data
from customer_extras import services
from member3_common import positive_money, one

load_dotenv()


class Member3UnitTest(unittest.TestCase):
    def test_strict_decimal_input(self):
        self.assertEqual(positive_money("12.01"), Decimal("12.01"))
        self.assertEqual(positive_money("99999999.99"), Decimal("99999999.99"))
        for value in ("0", "-1", "1.001", "1e2", "NaN", "100000000", "1,000", ""):
            with self.subTest(value=value), self.assertRaises(ValueError):
                positive_money(value)

    def test_package_terms_use_catalog_and_final_age_rule(self):
        bar = dict(package_name=" Unlimited Bar ", minimum_age=18, charge_type="PER_NIGHT",
                   package_price=Decimal("80.00"))
        water = bar | dict(package_name="Water and Non-Alcoholic", minimum_age=5, package_price=Decimal("40.00"))
        internet = water | dict(package_name="Unlimited internet", charge_type="PER_TRIP",
                                package_price=Decimal("250.00"))
        self.assertEqual(services.package_terms(bar, 5)["minimum"], 21)
        self.assertEqual(services.package_terms(water, 5)["amount"], Decimal("200.00"))
        self.assertEqual(services.package_terms(internet, 5)["amount"], Decimal("250.00"))
        self.assertIsNone(services.package_terms(bar | {"charge_type": "PER_TRIP"}, 5)["amount"])
        self.assertEqual(services.package_terms(water | {"minimum_age": 8}, 5)["minimum"], 8)

    def test_approved_amount_cannot_exceed_current_balance(self):
        from member3_common import ChangeError

        account = {"remaining": Decimal("225.55"), "reason": None}
        services.validate_payment(account, "Credit Card", Decimal("14.50"))
        with self.assertRaises(ChangeError):
            services.validate_payment(account, "Credit Card", Decimal("225.56"))
        with self.assertRaises(ChangeError):
            services.validate_payment(account, "Unsupported", Decimal("14.50"))


@unittest.skipUnless(os.getenv("CARE_RUN_MEMBER3_DB_TESTS") == "1", "Opt in on the isolated MySQL fixture.")
class Member3DatabaseTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.getenv("DB_HOST") not in ("127.0.0.1", "localhost") or not os.getenv("DB_NAME", "").endswith("_M3_TEST"):
            raise RuntimeError("Use a dedicated loopback schema ending in _M3_TEST.")
        from app import app

        cls.app = app

    def setUp(self):
        self.tag = uuid4().hex[:12]
        self.user_ids = []
        self.created = []
        self.ship = None
        self.trip = None
        self.addCleanup(self.cleanup_records)
        self.ship = self.sql("INSERT INTO rsy_ship (ship_name, capacity) VALUES (%s, 600)", (f"QA Ship {self.tag}",))
        timeline = self.fetch("SELECT CURRENT_TIMESTAMP AS server_now")[0]["server_now"]
        self.start = (timeline + timedelta(days=45)).replace(hour=13, minute=0, second=0, microsecond=0)
        self.end = self.start + timedelta(days=5)
        self.trip = self.sql("""
            INSERT INTO rsy_trip (trip_name, start_datetime, end_datetime, total_nights, ship_id, start_port_id, end_port_id)
            VALUES (%s, %s, %s, 5, %s, 1, 2)
        """, (f"QA Sailing {self.tag}", self.start, self.end, self.ship))
        self.room = self.room_for_trip("201", Decimal("125.25"))

    @staticmethod
    def sql(sql, params=()):
        with data.db_cursor(write=True) as cursor:
            cursor.execute(sql, params)
            return cursor.lastrowid

    def fetch(self, sql, params=()):
        return data.fetch_all(sql, params)

    def room_for_trip(self, number, nightly=None):
        room = self.sql("""
            INSERT INTO rsy_stateroom (room_number, floor_number, room_location, ship_id, type_id)
            VALUES (%s, 2, 'AFT', %s, 1)
        """, (number, self.ship))
        if nightly is not None:
            self.sql("INSERT INTO rsy_trip_room_rate (trip_id, room_id, nightly_price) VALUES (%s, %s, %s)",
                     (self.trip, room, nightly))
        return room

    def cleanup_records(self):
        with data.db_cursor(write=True) as cursor:
            for user_id in self.user_ids:
                cursor.execute("""
                    DELETE pp FROM rsy_package_purchase pp
                    JOIN rsy_passenger p ON p.passenger_id = pp.passenger_id
                    JOIN rsy_travel_group g ON g.group_id = p.group_id WHERE g.user_id = %s
                """, (user_id,))
                for table in ("rsy_payment", "rsy_booking", "rsy_passenger"):
                    cursor.execute(f"""DELETE item FROM {table} item JOIN rsy_travel_group g
                                   ON g.group_id = item.group_id WHERE g.user_id = %s""", (user_id,))
                cursor.execute("DELETE FROM rsy_travel_group WHERE user_id = %s", (user_id,))
                cursor.execute("DELETE FROM rsy_user WHERE user_id = %s", (user_id,))
            for table, key, ident in reversed(self.created):
                cursor.execute(f"DELETE FROM {table} WHERE {key} = %s", (ident,))
            if self.trip:
                cursor.execute("DELETE FROM rsy_trip_stop WHERE trip_id = %s", (self.trip,))
                cursor.execute("DELETE FROM rsy_trip_room_rate WHERE trip_id = %s", (self.trip,))
                cursor.execute("DELETE FROM rsy_trip WHERE trip_id = %s", (self.trip,))
            if self.ship:
                cursor.execute("DELETE FROM rsy_stateroom WHERE ship_id = %s", (self.ship,))
                cursor.execute("DELETE FROM rsy_ship WHERE ship_id = %s", (self.ship,))

    def hidden(self, response, name="csrf_token"):
        match = re.search(rf'name="{name}"\s+value="([^"]+)"', response.get_data(as_text=True))
        self.assertIsNotNone(match, response.get_data(as_text=True)[:600])
        return match.group(1)

    def expect(self, response, status, text=None):
        self.assertEqual(response.status_code, status, response.get_data(as_text=True)[-1100:])
        if text:
            self.assertIn(text, response.get_data(as_text=True))
        return response

    def post(self, client, path, form=None, token_path=None):
        csrf = self.hidden(client.get(token_path or path))
        return client.post(path, data=(form or {}) | {"csrf_token": csrf})

    def user(self, employee=False):
        client = self.app.test_client()
        name = f"qa-m3-{uuid4().hex[:16]}"
        password = uuid4().hex
        self.expect(self.post(client, "/register", dict(username=name, email=f"{name}@example.test",
                                                        password=password)), 201)
        user_id = self.fetch("SELECT user_id FROM rsy_user WHERE username = %s", (name,))[0]["user_id"]
        self.user_ids.append(user_id)
        if employee:
            self.sql("UPDATE rsy_user SET role = 'EMPLOYEE' WHERE user_id = %s", (user_id,))
        login = self.expect(self.post(client, "/login", dict(username=name, password=password)), 302)
        self.assertEqual(login.location, "/employee/dashboard" if employee else "/customer/dashboard")
        return client, user_id

    def make_group(self, client, ages=(21, 20, 4, 5)):
        trip = f"/customer/trips/{self.trip}"
        location = self.expect(self.post(client, trip + "/groups", token_path="/customer/dashboard"), 303).location
        group_id = int(location.rsplit("/", 1)[1])
        for index, age in enumerate(ages):
            traveler = dict(first_name=f"Guest {index}", last_name="M3", address="New York", nationality="USA", age=str(age))
            self.expect(self.post(client, f"{location}/passengers/new", traveler), 303)
        guests = self.fetch("SELECT passenger_id, age FROM rsy_passenger WHERE group_id = %s ORDER BY passenger_id", (group_id,))
        return group_id, guests

    def reserve(self, client, ages=(21, 20, 4, 5)):
        group, guests = self.make_group(client, ages)
        path = f"/customer/trips/{self.trip}/rooms/{self.room}/groups/{group}/review"
        estimate = self.hidden(self.expect(client.get(path), 200), "estimate")
        booking = self.expect(self.post(client, path, {"estimate": estimate}), 303)
        return booking.location, group, guests, Decimal(estimate)

    def package_form(self, client, base, traveler, package, cost=None):
        page = self.expect(client.get(f"{base}/packages", query_string={"passenger": traveler, "package": package}), 200, cost)
        return {"quote": self.hidden(page, "quote"), "csrf_token": self.hidden(page)}

    def payment_form(self, client, base, amount="", cost=None):
        page = self.post(client, f"{base}/payment/review", dict(method="Credit Card", amount=amount), f"{base}/payment")
        self.expect(page, 200, cost)
        return {"quote": self.hidden(page, "quote"), "csrf_token": self.hidden(page)}

    def created_id(self, response, table, key):
        ident = int(self.expect(response, 303).location.rsplit("/", 1)[1])
        self.created.append((table, key, ident))
        return ident

    def clone_client(self, client):
        clone = self.app.test_client()
        clone.set_cookie("session", client.get_cookie("session").value)
        return clone

    def concurrent_posts(self, client, path, form):
        clients = (self.clone_client(client), self.clone_client(client))
        barrier = Barrier(2)

        def send(browser):
            barrier.wait(timeout=5)
            return browser.post(path, data=form).status_code

        with ThreadPoolExecutor(2) as pool:
            return sorted(pool.map(send, clients))

    def test_permissions_dashboard_and_all_employee_lists(self):
        guest = self.app.test_client()
        self.expect(guest.get("/employee/dashboard"), 302)
        self.expect(guest.get("/customer/bookings/1/payment"), 302)
        customer, customer_id = self.user()
        self.expect(customer.get("/employee/ships"), 403)
        staff, _ = self.user(employee=True)
        self.expect(staff.get("/customer/bookings/1/packages"), 403)
        self.expect(staff.get("/customer/bookings/1/payment"), 403)
        self.expect(staff.get("/employee/dashboard"), 200, "Monthly payments")
        self.expect(staff.get("/employee/not-a-module"), 404)
        from employee.catalog import RESOURCES
        for slug, resource in RESOURCES.items():
            with self.subTest(slug=slug):
                self.expect(staff.get(f"/employee/{slug}"), 200, resource.label)
                first = self.fetch(f"SELECT {resource.key} AS ident FROM {resource.table} ORDER BY {resource.key} LIMIT 1")
                self.expect(staff.get(f"/employee/{slug}/{first[0]['ident']}"), 200)
        self.sql("UPDATE rsy_user SET is_active = FALSE WHERE user_id = %s", (customer_id,))
        self.expect(customer.get("/customer/bookings/1/packages"), 302)

    def test_create_edit_delete_fleet_and_fks(self):
        staff, _ = self.user(employee=True)
        ports = dict(port_name=f"QA Port {self.tag}", state_name="", country="USA", address="Test Dock",
                     airport_name="", parking_spots="0")
        port = self.created_id(self.post(staff, "/employee/ports/new", ports), "rsy_port", "port_id")
        self.expect(self.post(staff, f"/employee/ports/{port}/edit", ports | {"parking_spots": "12"}), 303)
        self.expect(staff.get(f"/employee/ports?q={self.tag}&sort=parking_spots&direction=desc"), 200, ports["port_name"])
        self.expect(staff.get("/employee/ports?sort=unknown"), 400)
        self.expect(staff.get("/employee/ports?from=invalid"), 200)
        self.expect(staff.get(f"/employee/ports/{port}/delete"), 200, "Delete port?")
        self.assertEqual(len(self.fetch("SELECT port_id FROM rsy_port WHERE port_id = %s", (port,))), 1)
        self.expect(self.post(staff, f"/employee/ports/{port}/delete"), 303)
        self.expect(staff.get(f"/employee/ports/{port}"), 404)
        self.expect(self.post(staff, "/employee/ports/1/delete"), 409, "still referenced")
        self.expect(self.post(staff, f"/employee/ships/{self.ship}/delete"), 409, "still referenced")
        self.expect(self.post(staff, "/employee/ports/new", ports | {"parking_spots": "-1"}), 400)
        self.expect(staff.post("/employee/ports/new", data=ports), 400)
        other_ship = self.created_id(self.post(staff, "/employee/ships/new", {"ship_name": f"Second {self.tag}", "capacity": "350"}),
                                     "rsy_ship", "ship_id")
        self.expect(self.post(staff, f"/employee/ships/{other_ship}/edit",
                              {"ship_name": f"O'Neal {self.tag}", "capacity": "375"}), 303)
        self.expect(staff.get("/employee/ships", query_string={"q": "O'Neal"}), 200, "O&#39;Neal")
        self.expect(staff.get("/employee/ships", query_string={"q": "%"}), 200, "0 records")
        self.expect(self.post(staff, f"/employee/ships/{other_ship}/delete"), 303)

    def test_trip_itinerary_rates_and_stateroom(self):
        staff, _ = self.user(employee=True)
        form = dict(trip_name=f"Secondary {self.tag}", ship_id=str(self.ship), start_port_id="1", end_port_id="2",
                    start_datetime=(self.start + timedelta(days=6)).isoformat(),
                    end_datetime=(self.end + timedelta(days=6)).isoformat())
        trip = self.created_id(self.post(staff, "/employee/trips/new", form), "rsy_trip", "trip_id")
        self.expect(staff.get(f"/employee/trips?ship_id={self.ship}"), 200, form["trip_name"])
        self.expect(self.post(staff, f"/employee/trips/{trip}/edit", form | {"trip_name": "Edited sailing"}), 303)
        self.expect(self.post(staff, "/employee/trips/new", form), 409, "already has a cruise")
        self.expect(self.post(staff, "/employee/trips/new", form | {"end_datetime": form["start_datetime"]}), 400)

        trip_path = f"/employee/trips/{self.trip}"
        stop = dict(port_id="2", stop_sequence="1", arrival_datetime=(self.start + timedelta(days=1)).isoformat(),
                    departure_datetime=(self.start + timedelta(days=1, hours=7)).isoformat())
        self.expect(self.post(staff, trip_path + "/stops/new", stop), 303)
        self.expect(self.post(staff, trip_path + "/stops/new", stop), 409)
        self.expect(self.post(staff, trip_path + "/stops/new", stop | {"stop_sequence": "2"}), 400, "previous stop")
        self.expect(self.post(staff, trip_path + "/stops/new",
                              stop | {"departure_datetime": stop["arrival_datetime"]}), 400)
        stop_id = self.fetch("SELECT stop_id FROM rsy_trip_stop WHERE trip_id = %s", (self.trip,))[0]["stop_id"]
        self.expect(self.post(staff, f"{trip_path}/stops/{stop_id}/edit", stop | {"port_id": "3"}), 303)
        self.expect(staff.get(f"/employee/trips/{trip}/stops/{stop_id}/edit"), 404)
        self.expect(self.post(staff, f"{trip_path}/stops/{stop_id}/delete"), 303)

        room_form = dict(room_number="QA503", floor_number="5", room_location="PORT", ship_id=str(self.ship), type_id="1")
        room = self.created_id(self.post(staff, "/employee/staterooms/new", room_form), "rsy_stateroom", "room_id")
        self.expect(self.post(staff, f"/employee/staterooms/{room}/edit", room_form | {"room_location": "STARBOARD"}), 303)
        self.expect(self.post(staff, "/employee/staterooms/new", room_form | {"room_location": "AFTER"}), 400)
        self.expect(self.post(staff, "/employee/staterooms/new", room_form), 409, "already exists")
        self.expect(staff.get(f"/employee/staterooms?ship_id={self.ship}&type_id=1"), 200, "QA503")
        rate_path = f"{trip_path}/rates"
        self.expect(self.post(staff, rate_path + "/new", dict(room_id="1", nightly_price="80.50")), 400, "assigned ship")
        self.expect(self.post(staff, rate_path + "/new", dict(room_id=str(room), nightly_price="0")), 400)
        self.expect(self.post(staff, rate_path + "/new", dict(room_id=str(room), nightly_price="80.50")), 400)
        self.expect(self.post(staff, rate_path + "/new", dict(room_id=str(room), nightly_price="140.50")), 303)
        rate = self.fetch("SELECT rate_id FROM rsy_trip_room_rate WHERE trip_id = %s AND room_id = %s",
                          (self.trip, room))[0]["rate_id"]
        self.expect(staff.get(f"/employee/staterooms/{room}"), 200, "$140.50")
        self.expect(self.post(staff, f"{rate_path}/{rate}/edit", dict(nightly_price="142")), 303)
        self.expect(self.post(staff, f"{rate_path}/{rate}/delete"), 303)
        self.expect(self.post(staff, f"/employee/staterooms/{room}/delete"), 303)
        self.expect(self.post(staff, f"/employee/trips/{trip}/delete"), 303)

    def test_restaurant_activity_package_and_passenger_changes(self):
        staff, _ = self.user(employee=True)
        restaurant = dict(restaurant_name=f"<Cafe {self.tag}>", restaurant_type="Restaurant", floor_number="3",
                          open_time="00:00", close_time="00:00", meal_type="OTHER", ship_id=str(self.ship))
        restaurant_path = "/employee/restaurants"
        self.expect(self.post(staff, restaurant_path + "/new", restaurant | {"close_time": "24:00"}), 400)
        self.expect(self.post(staff, restaurant_path + "/new", restaurant | {"open_time": "22:00", "close_time": "02:00"}), 400)
        restaurant_id = self.created_id(self.post(staff, restaurant_path + "/new", restaurant),
                                        "rsy_restaurant", "restaurant_id")
        self.expect(staff.get(f"{restaurant_path}?ship_id={self.ship}&meal_type=OTHER"), 200, "&lt;Cafe")
        self.expect(self.post(staff, f"{restaurant_path}/{restaurant_id}/edit",
                              restaurant | {"open_time": "10:00", "close_time": "22:00"}), 303)
        self.expect(self.post(staff, f"{restaurant_path}/{restaurant_id}/delete"), 303)

        activity = dict(activity_name=f"QA Gym {self.tag}", floor_number="4", age_limit="", ship_id=str(self.ship))
        activity_id = self.created_id(self.post(staff, "/employee/activities/new", activity), "rsy_activity", "activity_id")
        self.expect(self.post(staff, f"/employee/activities/{activity_id}/edit", activity | {"age_limit": "18"}), 303)
        self.expect(self.post(staff, f"/employee/activities/{activity_id}/delete"), 303)

        self.expect(staff.get("/employee/packages/new"), 404)
        self.expect(staff.get("/employee/room-types/1/edit"), 404)
        old_price = self.fetch("SELECT package_price FROM rsy_package WHERE package_id = 1")[0]["package_price"]
        self.addCleanup(self.sql, "UPDATE rsy_package SET package_price = %s WHERE package_id = 1", (old_price,))
        self.expect(self.post(staff, "/employee/packages/1/edit", dict(package_price="41.12", minimum_age="0")), 303)
        self.expect(staff.get("/employee/packages/1"), 200, "$41.12")
        self.assertEqual(self.fetch("SELECT minimum_age FROM rsy_package WHERE package_id = 1")[0]["minimum_age"], 5)
        self.expect(staff.get("/employee/payments/1/delete"), 404)

        buyer, user_id = self.user()
        base, group, guests, _ = self.reserve(buyer)
        guest = guests[0]["passenger_id"]
        passenger = dict(first_name="Test", last_name="Traveler", age="21", address="New York", nationality="USA",
                         gender="", email="qa@example.test", phone="+1 555 555 0123", group_id="1")
        self.expect(self.post(staff, f"/employee/passengers/{guest}/edit", passenger), 303)
        self.expect(self.post(staff, f"/employee/passengers/{guest}/edit", passenger | {"age": "20"}), 409)
        self.assertEqual(self.fetch("SELECT group_id, email FROM rsy_passenger WHERE passenger_id = %s", (guest,)),
                         [{"group_id": group, "email": "qa@example.test"}])
        self.assertEqual(self.fetch("SELECT user_id FROM rsy_travel_group WHERE group_id = %s", (group,))[0]["user_id"], user_id)
        for endpoint in (f"trips/{self.trip}", f"staterooms/{self.room}"):
            self.expect(staff.get(f"/employee/{endpoint}"), 200, "Stateroom reservations" if endpoint.startswith("staterooms") else "Bookings")
        rate = self.fetch("SELECT rate_id FROM rsy_trip_room_rate WHERE room_id = %s", (self.room,))[0]["rate_id"]
        rate_path = f"/employee/trips/{self.trip}/rates/{rate}"
        self.expect(self.post(staff, f"{rate_path}/edit", dict(nightly_price="999")), 303)
        self.expect(self.post(staff, f"{rate_path}/delete"), 409)
        self.assertEqual(self.fetch("SELECT confirmed_total_amount FROM rsy_booking WHERE group_id = %s", (group,)),
                         [{"confirmed_total_amount": Decimal("1878.75")}])
        room_form = dict(room_number="201", floor_number="2", room_location="AFT", ship_id=str(self.ship), type_id="2")
        self.expect(self.post(staff, f"/employee/staterooms/{self.room}/edit", room_form), 409)
        self.expect(self.post(staff, f"/employee/bookings/{base.rsplit('/', 1)[1]}/cancel"), 303)
        self.expect(buyer.get(base), 404)

    def test_database_rules_and_handled_database_error(self):
        staff, _ = self.user(employee=True)
        checks = self.fetch("""
            SELECT COUNT(*) AS count FROM information_schema.table_constraints
            WHERE constraint_schema = DATABASE() AND constraint_type = 'CHECK'
        """)[0]["count"]
        self.assertEqual(checks, 13)
        probes = (
            "UPDATE rsy_port SET parking_spots = -1 WHERE port_id = 1",
            "UPDATE rsy_payment SET payment_amount = 0 WHERE payment_id = 1",
            "UPDATE rsy_trip_room_rate SET nightly_price = 0 WHERE rate_id = 1",
            "UPDATE rsy_passenger SET age = 126 WHERE passenger_id = 1",
            "UPDATE rsy_stateroom SET room_location = 'Other' WHERE room_id = 1",
            "UPDATE rsy_package SET charge_type = 'OTHER' WHERE package_id = 1",
            "UPDATE rsy_restaurant SET meal_type = 'BB' WHERE restaurant_id = 1",
            "UPDATE rsy_trip SET end_datetime = start_datetime WHERE trip_id = 1",
            "UPDATE rsy_trip_stop SET departure_datetime = arrival_datetime WHERE stop_id = 1",
            "UPDATE rsy_restaurant SET open_time = '01:60' WHERE restaurant_id = 1",
            "UPDATE rsy_restaurant SET close_time = '24:00' WHERE restaurant_id = 1",
            "UPDATE rsy_package SET minimum_age = 20 WHERE package_id = 2",
            "UPDATE rsy_restaurant SET close_time = '06:00' WHERE restaurant_id = 1",
        )
        version = self.fetch("SELECT VERSION() AS version")[0]["version"]
        expected_error = 4025 if "MariaDB" in version else 3819
        for statement in probes:
            with self.subTest(query=statement):
                with self.assertRaises(Error) as caught:
                    self.sql(statement)
                self.assertEqual(caught.exception.errno, expected_error)
        with patch("employee.analytics.one", side_effect=Error(msg="Synthetic database error", errno=2013)):
            self.expect(staff.get("/employee/dashboard"), 503, "temporarily unavailable")

    def test_package_checkout_age_billing_ownership_and_duplicate(self):
        buyer, _ = self.user()
        stranger, _ = self.user()
        base, group, guests, _ = self.reserve(buyer)
        _, foreign = self.make_group(stranger, (32,))
        adult, underage, child, five = [item["passenger_id"] for item in guests]
        self.expect(buyer.get(base), 200, "Payments and balance")
        self.expect(buyer.get("/customer/bookings"), 200, base)
        self.expect(stranger.get(f"{base}/packages"), 404)
        self.expect(buyer.get(f"{base}/packages?passenger={foreign[0]['passenger_id']}&package=2"), 404)
        self.expect(buyer.get(f"{base}/packages?passenger={adult}&package=2147483647"), 404)
        self.expect(buyer.get(f"{base}/packages?passenger={underage}&package=2"), 400, "at least 21")
        self.expect(buyer.get(f"{base}/packages?passenger={child}&package=1"), 400, "at least 5")

        for traveler, package, amount in ((adult, 2, "400.00"), (five, 1, "200.00"), (underage, 3, "150.00")):
            form = self.package_form(buyer, base, traveler, package, amount)
            self.expect(buyer.post(f"{base}/packages", data=form | {"amount": "0.01"}), 400)
            self.expect(buyer.post(f"{base}/packages", data={"quote": form["quote"]}), 400)
            self.expect(buyer.post(f"{base}/packages", data=form), 303)
            self.expect(buyer.post(f"{base}/packages", data=form), 409, "already has")
            record = self.fetch("SELECT total_amount, trip_id FROM rsy_package_purchase WHERE passenger_id = %s AND package_id = %s",
                                (traveler, package))
            self.assertEqual(record, [{"total_amount": Decimal(amount), "trip_id": self.trip}])
        self.expect(buyer.get(f"{base}/packages"), 200, "$750.00")
        request_page = stranger.get("/customer/dashboard")
        replay = {"quote": form["quote"], "csrf_token": self.hidden(request_page)}
        self.expect(stranger.post(f"{base}/packages", data=replay), 404)
        self.assertEqual(len(self.fetch("SELECT group_id FROM rsy_travel_group WHERE group_id = %s", (group,))), 1)

    def test_package_concurrency_stale_price_and_rollback(self):
        buyer, _ = self.user()
        base, _, guests, _ = self.reserve(buyer)
        traveler = guests[0]["passenger_id"]
        form = self.package_form(buyer, base, traveler, 1)
        original = self.fetch("SELECT package_price FROM rsy_package WHERE package_id = 1")[0]["package_price"]
        self.addCleanup(self.sql, "UPDATE rsy_package SET package_price = %s WHERE package_id = 1", (original,))
        self.sql("UPDATE rsy_package SET package_price = %s WHERE package_id = 1", (original + Decimal("1.00"),))
        self.expect(buyer.post(f"{base}/packages", data=form), 409, "price changed")
        form = self.package_form(buyer, base, traveler, 1)
        with patch.object(MySQLConnection, "commit", side_effect=Error(msg="Simulated commit failure", errno=1644)):
            self.expect(buyer.post(f"{base}/packages", data=form), 503)
        self.assertEqual(self.fetch("SELECT purchase_id FROM rsy_package_purchase WHERE passenger_id = %s", (traveler,)), [])
        self.assertEqual(self.concurrent_posts(buyer, f"{base}/packages", form), [303, 409])
        self.assertEqual(len(self.fetch("SELECT purchase_id FROM rsy_package_purchase WHERE passenger_id = %s", (traveler,))), 1)

    def test_payment_breakdown_partial_full_and_employee_lookup(self):
        buyer, _ = self.user()
        staff, _ = self.user(employee=True)
        base, group, guests, quote = self.reserve(buyer)
        self.assertEqual(quote, Decimal("1878.75"))
        traveler = guests[0]["passenger_id"]
        self.expect(buyer.post(f"{base}/packages", data=self.package_form(buyer, base, traveler, 3)), 303)
        for value in ("1878.75", "2,028.75", "150.00"):
            self.expect(buyer.get(f"{base}/payment"), 200, f"${Decimal(value.replace(',', '')):,.2f}")
        prior = self.sql("""
            INSERT INTO rsy_payment (group_id, payment_date, payment_method, payment_amount)
            VALUES (%s, CURRENT_DATE, 'Bank Transfer', 28.75)
        """, (group,))
        self.expect(buyer.get(f"{base}/payment"), 200, "$2,000.00")
        partial = self.payment_form(buyer, base, amount="100.02", cost="$100.02")
        self.expect(buyer.post(f"{base}/payment", data=partial), 303)
        self.expect(buyer.post(f"{base}/payment", data=partial), 409, "balance changed")
        final = self.payment_form(buyer, base, cost="$1,899.98")
        self.expect(buyer.post(f"{base}/payment", data=final, follow_redirects=True), 200, "no balance due")
        payments = self.fetch("SELECT payment_amount FROM rsy_payment WHERE group_id = %s ORDER BY payment_id", (group,))
        self.assertEqual([item["payment_amount"] for item in payments],
                         [Decimal("28.75"), Decimal("100.02"), Decimal("1899.98")])
        self.expect(staff.get(f"/employee/payments/{prior}"), 200, "$2,028.75")
        self.expect(staff.get(f"/employee/payments?trip_id={self.trip}&payment_method=Credit+Card"), 200, "$1,899.98")
        booking_id = base.rsplit("/", 1)[1]
        self.expect(staff.get(f"/employee/bookings/{booking_id}"), 200, "payment on record")
        self.expect(staff.get(f"/employee/bookings/{booking_id}/cancel"), 409)
        self.expect(buyer.get(f"{base}/cancel"), 409)
        self.expect(staff.get(f"/employee/purchases?trip_id={self.trip}"), 200, "$150.00")

    def test_payment_validates_amount_and_confirmation_ownership(self):
        buyer, _ = self.user()
        stranger, _ = self.user()
        base, group, _, _ = self.reserve(buyer)
        self.expect(stranger.get(f"{base}/payment"), 404)
        for invalid in ("-1", "0", "NaN", "1.001", "5000", "1e2"):
            with self.subTest(amount=invalid):
                self.expect(self.post(buyer, f"{base}/payment/review",
                                      dict(method="Credit Card", amount=invalid), f"{base}/payment"), 400)
        self.expect(self.post(buyer, f"{base}/payment/review", dict(method="Other"), f"{base}/payment"), 400)
        form = self.payment_form(buyer, base, "99.10")
        self.expect(buyer.post(f"{base}/payment", data=form | {"amount": "0.01"}), 400)
        self.expect(buyer.post(f"{base}/payment", data=form | {"quote": "invalid-confirmation-token"}), 400)
        self.expect(buyer.post(f"{base}/payment", data={"quote": form["quote"]}), 400)
        self.expect(stranger.post(f"{base}/payment", data=form | {"csrf_token": self.hidden(stranger.get("/customer/dashboard"))}), 404)
        self.assertEqual(self.fetch("SELECT payment_id FROM rsy_payment WHERE group_id = %s", (group,)), [])

    def test_payment_concurrency_retry_and_rollback(self):
        buyer, _ = self.user()
        base, group, _, _ = self.reserve(buyer)
        form = self.payment_form(buyer, base, "100")
        with patch.object(MySQLConnection, "commit", side_effect=Error(msg="Simulated commit failure", errno=1644)):
            self.expect(buyer.post(f"{base}/payment", data=form), 503)
        self.assertEqual(self.fetch("SELECT payment_id FROM rsy_payment WHERE group_id = %s", (group,)), [])
        self.assertEqual(self.concurrent_posts(buyer, f"{base}/payment", form), [303, 409])
        form = self.payment_form(buyer, base)
        real = services.data.lock_portal_group
        attempts = 0

        def with_retry(cursor, group_id):
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise Error(msg="Simulated deadlock signal", errno=1213)
            return real(cursor, group_id)

        with patch.object(services.data, "lock_portal_group", with_retry):
            self.expect(buyer.post(f"{base}/payment", data=form), 303)
        self.assertEqual(attempts, 2)
        self.assertEqual(len(self.fetch("SELECT payment_id FROM rsy_payment WHERE group_id = %s", (group,))), 2)

    def race_with_lock_order(self, client, winning_path, winning_form, waiting_path, waiting_form):
        first, second = self.clone_client(client), self.clone_client(client)
        first_locked, second_started = Event(), Event()
        real = data.lock_portal_group

        def preferred_lock(cursor, group_id):
            if current_thread().name.startswith("m3-first"):
                real(cursor, group_id)
                first_locked.set()
                if not second_started.wait(5):
                    raise AssertionError("The competing request did not attempt the group lock.")
            else:
                second_started.set()
                real(cursor, group_id)

        with (patch.object(data, "lock_portal_group", preferred_lock),
              ThreadPoolExecutor(1, thread_name_prefix="m3-first") as winner,
              ThreadPoolExecutor(1, thread_name_prefix="m3-second") as waiter):
            one_result = winner.submit(first.post, winning_path, data=winning_form)
            self.assertTrue(first_locked.wait(5))
            two_result = waiter.submit(second.post, waiting_path, data=waiting_form)
            return one_result.result(timeout=12), two_result.result(timeout=12)

    def test_cancellation_commit_prevents_pending_payment(self):
        buyer, _ = self.user()
        base, group, _, _ = self.reserve(buyer)
        payment = self.payment_form(buyer, base)
        cancel = {"csrf_token": self.hidden(buyer.get(f"{base}/cancel"))}
        cancelled, rejected = self.race_with_lock_order(buyer, f"{base}/cancel", cancel, f"{base}/payment", payment)
        self.expect(cancelled, 303)
        self.expect(rejected, 404)
        self.assertEqual(self.fetch("SELECT payment_id FROM rsy_payment WHERE group_id = %s", (group,)), [])

    def test_cancellation_commit_prevents_pending_package(self):
        buyer, _ = self.user()
        base, _, guests, _ = self.reserve(buyer)
        traveler = guests[0]["passenger_id"]
        purchase = self.package_form(buyer, base, traveler, 1)
        cancel = {"csrf_token": self.hidden(buyer.get(f"{base}/cancel"))}
        cancelled, rejected = self.race_with_lock_order(buyer, f"{base}/cancel", cancel, f"{base}/packages", purchase)
        self.expect(cancelled, 303)
        self.expect(rejected, 404)
        self.assertEqual(self.fetch("SELECT purchase_id FROM rsy_package_purchase WHERE passenger_id = %s", (traveler,)), [])

    def test_payment_commit_prevents_pending_cancellation(self):
        buyer, _ = self.user()
        base, group, _, _ = self.reserve(buyer)
        payment = self.payment_form(buyer, base, "25.50")
        cancel = {"csrf_token": self.hidden(buyer.get(f"{base}/cancel"))}
        paid, rejected = self.race_with_lock_order(buyer, f"{base}/payment", payment, f"{base}/cancel", cancel)
        self.expect(paid, 303)
        self.expect(rejected, 409, "payment on record")
        self.assertEqual(len(self.fetch("SELECT booking_id FROM rsy_booking WHERE group_id = %s", (group,))), 1)

    def test_finance_requires_matching_sailing_and_package_sales_close(self):
        buyer, _ = self.user()
        base, group, guests, _ = self.reserve(buyer)
        traveler = guests[0]["passenger_id"]
        package = self.package_form(buyer, base, traveler, 3)
        payment = self.payment_form(buyer, base)
        booking_id = int(base.rsplit("/", 1)[1])
        self.sql("UPDATE rsy_booking SET trip_id = 1 WHERE booking_id = %s", (booking_id,))
        self.expect(buyer.post(f"{base}/payment", data=payment), 404)
        self.expect(buyer.post(f"{base}/packages", data=package), 404)
        self.sql("UPDATE rsy_booking SET trip_id = %s WHERE booking_id = %s", (self.trip, booking_id))
        self.sql("UPDATE rsy_trip SET start_datetime = CURRENT_TIMESTAMP - INTERVAL 1 MINUTE WHERE trip_id = %s",
                 (self.trip,))
        self.expect(buyer.post(f"{base}/packages", data=package), 409, "close at departure")
        self.assertEqual(self.fetch("SELECT payment_id FROM rsy_payment WHERE group_id = %s", (group,)), [])
        self.assertEqual(self.fetch("SELECT purchase_id FROM rsy_package_purchase WHERE passenger_id = %s", (traveler,)), [])

    def test_package_commit_prevents_pending_cancellation(self):
        buyer, _ = self.user()
        base, group, guests, _ = self.reserve(buyer)
        purchase = self.package_form(buyer, base, guests[0]["passenger_id"], 1)
        cancel = {"csrf_token": self.hidden(buyer.get(f"{base}/cancel"))}
        purchased, rejected = self.race_with_lock_order(buyer, f"{base}/packages", purchase, f"{base}/cancel", cancel)
        self.expect(purchased, 303)
        self.expect(rejected, 409, "package purchase on record")
        self.assertEqual(len(self.fetch("SELECT booking_id FROM rsy_booking WHERE group_id = %s", (group,))), 1)

    def test_stale_payment_after_package_and_legacy_multiroom(self):
        buyer, _ = self.user()
        base, group, guests, _ = self.reserve(buyer)
        payment = self.payment_form(buyer, base)
        purchase = self.package_form(buyer, base, guests[0]["passenger_id"], 3)
        purchased, rejected = self.race_with_lock_order(buyer, f"{base}/packages", purchase, f"{base}/payment", payment)
        self.expect(purchased, 303)
        self.expect(rejected, 409, "balance changed")
        other = self.room_for_trip("211", Decimal("80.00"))
        self.sql("INSERT INTO rsy_booking (booking_date, group_id, room_id, trip_id) VALUES (CURRENT_DATE, %s, %s, %s)",
                 (group, other, self.trip))
        self.expect(buyer.get(f"{base}/payment"), 200, "multiple staterooms")
        self.expect(self.post(buyer, f"{base}/payment/review", dict(method="Credit Card"), f"{base}/payment"), 409)

    def test_staff_rate_change_between_confirmation_and_lock_requires_requote(self):
        from customer.routes import create_booking as shared_booking

        buyer, _ = self.user()
        staff, _ = self.user(employee=True)
        group, _ = self.make_group(buyer, (25,))
        path = f"/customer/trips/{self.trip}/rooms/{self.room}/groups/{group}/review"
        proposal = self.expect(buyer.get(path), 200, "626.25")
        old_quote = {"estimate": self.hidden(proposal, "estimate"), "csrf_token": self.hidden(proposal)}
        rate = self.fetch("SELECT rate_id FROM rsy_trip_room_rate WHERE room_id = %s", (self.room,))[0]["rate_id"]
        edit_rate = f"/employee/trips/{self.trip}/rates/{rate}/edit"
        ready, changed = Event(), Event()

        def book_after_rate_change(*args, **kwargs):
            ready.set()
            self.assertTrue(changed.wait(5))
            return shared_booking(*args, **kwargs)

        with patch("customer.routes.create_booking", side_effect=book_after_rate_change), ThreadPoolExecutor(1) as pool:
            pending = pool.submit(buyer.post, path, data=old_quote)
            try:
                self.assertTrue(ready.wait(5))
                self.expect(self.post(staff, edit_rate, dict(nightly_price="150.25")), 303)
            finally:
                changed.set()
            requote = self.expect(pending.result(timeout=10), 409, "booking price has changed")
        self.assertEqual(self.hidden(requote, "estimate"), "751.25")
        self.assertEqual(self.fetch("SELECT booking_id FROM rsy_booking WHERE group_id = %s", (group,)), [])
        saved = self.expect(self.post(buyer, path, {"estimate": "751.25"}), 303)
        self.expect(self.post(staff, edit_rate, dict(nightly_price="175.25")), 303)
        self.expect(buyer.get(saved.location + "/payment"), 200, "$751.25")
        self.expect(buyer.get(saved.location), 200, "$751.25")
        self.expect(staff.get("/employee/bookings/" + saved.location.rsplit("/", 1)[-1]), 200, "$751.25")
        snapshot = self.fetch("""
            SELECT confirmed_nightly_price, confirmed_total_nights, confirmed_paying_passengers, confirmed_total_amount
            FROM rsy_booking WHERE group_id = %s
        """, (group,))[0]
        self.assertEqual(snapshot, dict(confirmed_nightly_price=Decimal("150.25"), confirmed_total_nights=5,
                                        confirmed_paying_passengers=1, confirmed_total_amount=Decimal("751.25")))

    def test_employee_booking_uses_actual_staff_identity_and_preserves_owner(self):
        from transactions import create_booking

        buyer, owner = self.user()
        stranger, stranger_id = self.user()
        staff, staff_id = self.user(employee=True)
        group, _ = self.make_group(buyer, (24, 4))
        path = "/employee/bookings/new"
        selection = {"group_id": group, "room_id": self.room}
        self.expect(buyer.get(path), 403)
        self.expect(self.post(stranger, path, selection | {"estimate": "626.25"}, "/customer/dashboard"), 403)
        denied = create_booking(group, self.trip, self.room, stranger_id, "626.25", actor_role="EMPLOYEE")
        self.assertFalse(denied["success"])
        self.assertIn("employee account", denied["message"])
        denied = create_booking(group, self.trip, self.room, stranger_id, "626.25")
        self.assertFalse(denied["success"])
        self.assertIn("access denied", denied["message"])
        self.expect(staff.post(path, data=selection | {"estimate": "626.25"}), 400)
        quote = self.expect(staff.get(path, query_string=selection), 200)
        supplied = {"estimate": self.hidden(quote, "estimate"), "csrf_token": self.hidden(quote)}
        self.assertEqual(supplied["estimate"], "626.25")
        response = self.expect(staff.post(path, data=selection | supplied | {"user_id": stranger_id}), 303)
        self.expect(staff.get(response.location), 200, "$626.25")
        self.expect(buyer.get(response.location.replace("/employee", "/customer")), 200, "$626.25")
        self.expect(stranger.get(response.location.replace("/employee", "/customer")), 404)
        booked = self.fetch("""
            SELECT g.user_id, b.confirmed_total_amount FROM rsy_booking b
            JOIN rsy_travel_group g ON g.group_id = b.group_id WHERE b.group_id = %s
        """, (group,))
        self.assertEqual(booked, [dict(user_id=owner, confirmed_total_amount=Decimal("626.25"))])
        self.assertNotEqual(owner, staff_id)

    def test_legacy_booking_keeps_null_fare_and_financial_history(self):
        from procedures import get_customer_bookings
        from member3_common import ChangeError

        buyer, owner = self.user()
        staff, _ = self.user(employee=True)
        group, guests = self.make_group(buyer, (25,))
        booking_id = self.sql("""
            INSERT INTO rsy_booking (booking_date, group_id, room_id, trip_id)
            VALUES (CURRENT_DATE, %s, %s, %s)
        """, (group, self.room, self.trip))
        payment_id = self.sql("""
            INSERT INTO rsy_payment (payment_date, payment_amount, payment_method, group_id)
            VALUES (CURRENT_DATE, 43.20, 'Bank Transfer', %s)
        """, (group,))
        self.sql("""
            INSERT INTO rsy_package_purchase (purchase_date, total_amount, package_id, passenger_id, trip_id)
            VALUES (CURRENT_DATE, 40.00, 1, %s, %s)
        """, (guests[0]["passenger_id"], self.trip))
        base = f"/customer/bookings/{booking_id}"
        result = next(row for row in get_customer_bookings(owner) if row["booking_id"] == booking_id)
        self.assertEqual(result["price_status"], "LEGACY")
        self.assertIsNone(result["total_price"])
        for path in ("/customer/bookings", base, base + "/payment"):
            self.expect(buyer.get(path), 200, "Manual Review Required")
        self.expect(buyer.get(base + "/payment"), 200, "$43.20")
        self.expect(buyer.get(base + "/packages"), 200, "$40.00")
        self.expect(staff.get(f"/employee/payments/{payment_id}"), 200, "Manual Review Required")
        self.expect(self.post(buyer, base + "/payment/review", {"method": "Credit Card", "amount": "1.00"},
                              token_path=base + "/payment"), 409, "Manual Review Required")
        with self.assertRaisesRegex(ChangeError, "Manual Review Required"):
            services.record_payment(booking_id, owner, "Credit Card", Decimal("1.00"), [])
        self.assertEqual(self.fetch("SELECT payment_amount FROM rsy_payment WHERE group_id = %s", (group,)),
                         [{"payment_amount": Decimal("43.20")}])

    def test_departed_sailing_allows_history_and_only_payments_before_the_end(self):
        from procedures import get_available_rooms

        buyer, _ = self.user()
        staff, _ = self.user(employee=True)
        base, group, guests, _ = self.reserve(buyer, (25,))
        next_group, _ = self.make_group(buyer, (27,))
        free_room = self.room_for_trip("210", Decimal("120.00"))
        pending_path = f"/customer/trips/{self.trip}/rooms/{free_room}/groups/{next_group}/review"
        quote = self.expect(buyer.get(pending_path), 200)
        booking_form = {"estimate": self.hidden(quote, "estimate"), "csrf_token": self.hidden(quote)}
        cancel_form = {"csrf_token": self.hidden(buyer.get(base + "/cancel"))}
        package_form = self.package_form(buyer, base, guests[0]["passenger_id"], 3)
        payment_form = self.payment_form(buyer, base, amount="10.00")

        self.sql("UPDATE rsy_trip SET start_datetime = CURRENT_TIMESTAMP - INTERVAL 2 MINUTE WHERE trip_id = %s",
                 (self.trip,))
        self.assertEqual(get_available_rooms(self.trip), [])
        self.expect(buyer.post(pending_path, data=booking_form), 409, "already departed")
        self.expect(self.post(staff, "/employee/bookings/new",
                              {"group_id": next_group, "room_id": free_room, "estimate": "600.00"}), 409, "already departed")
        self.expect(buyer.post(base + "/cancel", data=cancel_form), 409, "already departed")
        self.expect(staff.get(f"/employee/bookings/{base.rsplit('/', 1)[-1]}/cancel"), 409, "already departed")
        self.expect(buyer.post(base + "/packages", data=package_form), 409, "close at departure")
        self.expect(buyer.post(base + "/payment", data=payment_form), 303)

        pending_payment = self.payment_form(buyer, base, amount="20.00")
        self.sql("UPDATE rsy_trip SET end_datetime = CURRENT_TIMESTAMP - INTERVAL 1 SECOND WHERE trip_id = %s",
                 (self.trip,))
        self.expect(buyer.post(base + "/payment", data=pending_payment), 409, "Online payments are closed")
        page = self.expect(buyer.get(base + "/payment"), 200, "$10.00")
        self.assertNotIn("Review payment", page.get_data(as_text=True))
        self.expect(buyer.get(base), 200)
        self.expect(buyer.get("/customer/bookings"), 200, base)
        self.assertEqual(self.fetch("SELECT payment_amount FROM rsy_payment WHERE group_id = %s", (group,)),
                         [{"payment_amount": Decimal("10.00")}])
        self.assertEqual(self.fetch("SELECT booking_id FROM rsy_booking WHERE group_id = %s", (next_group,)), [])

    def test_dashboard_chart_data_matches_ledger(self):
        from employee.analytics import dashboard

        buyer, _ = self.user()
        base, _, guests, _ = self.reserve(buyer)
        purchase = self.package_form(buyer, base, guests[0]["passenger_id"], 1)
        self.expect(buyer.post(f"{base}/packages", data=purchase), 303)
        payment = self.payment_form(buyer, base, "55.55")
        self.expect(buyer.post(f"{base}/payment", data=payment), 303)

        ledger = self.fetch("SELECT payment_date, payment_method, payment_amount FROM rsy_payment")
        purchases = self.fetch("""
            SELECT k.package_name FROM rsy_package k JOIN rsy_package_purchase p ON p.package_id = k.package_id
        """)
        monthly = Counter()
        for row in ledger:
            monthly[row["payment_date"].strftime("%Y-%m")] += row["payment_amount"]
        context = dashboard()
        charts = context["charts"]
        self.assertEqual(context["totals"]["revenue"], sum(row["payment_amount"] for row in ledger))
        self.assertEqual({item["label"]: item["value"] for item in charts["methods"]},
                         Counter(row["payment_method"] for row in ledger))
        self.assertEqual({item["label"]: item["value"] for item in charts["packages"]},
                         Counter(row["package_name"] for row in purchases))
        self.assertEqual({item["label"]: item["value"] for item in charts["revenue"]},
                         dict(sorted(monthly.items())[-12:]))


if __name__ == "__main__":
    unittest.main()
