"""Customer HTTP and data checks for the isolated local fixture database."""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
import os
import re
from threading import Event
import unittest
from unittest.mock import patch
from uuid import uuid4

from dotenv import dotenv_values


CONFIG = dotenv_values(Path(__file__).resolve().parents[1] / ".env")


@unittest.skipUnless(os.environ.get("CARE_RUN_CUSTOMER_TESTS") == "1",
                     "Set CARE_RUN_CUSTOMER_TESTS=1 for the isolated local database.")
class CustomerPortalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        host = os.environ.get("DB_HOST", CONFIG.get("DB_HOST"))
        database = os.environ.get("DB_NAME", CONFIG.get("DB_NAME", ""))
        if host != "127.0.0.1" or not (database or "").endswith("_M3_TEST"):
            raise RuntimeError("Use a dedicated loopback schema ending in _M3_TEST.")
        from app import app
        from customer import data
        from procedures import get_available_rooms

        cls.app = app
        cls.data = data
        expected_path = Path(__file__).resolve().parents[1] / "instance" / "care-db-path"
        expected_root = Path(expected_path.read_text().strip()).resolve()
        server = data.fetch_all("SELECT @@datadir AS data_directory, DATABASE() AS schema_name")[0]
        if (Path(server["data_directory"]).resolve() != expected_root
                or server["schema_name"].casefold() != database.casefold()):
            raise RuntimeError("Fixture data directory does not match the running server.")
        cls.rooms = {trip: get_available_rooms(trip)[0]["room_id"] for trip in (4, 5)}

    def setUp(self):
        self.users = []
        self.addCleanup(self.clean_users)

    def clean_users(self):
        with self.data.db_cursor(write=True) as cursor:
            for user_id in self.users:
                cursor.execute("""
                    DELETE pp FROM rsy_package_purchase pp
                    JOIN rsy_passenger p ON p.passenger_id = pp.passenger_id
                    JOIN rsy_travel_group g ON g.group_id = p.group_id
                    WHERE g.user_id = %s
                """, (user_id,))
                for table in ("rsy_payment", "rsy_booking", "rsy_passenger"):
                    cursor.execute(f"""
                        DELETE item FROM {table} item
                        JOIN rsy_travel_group g ON g.group_id = item.group_id
                        WHERE g.user_id = %s
                    """, (user_id,))
                cursor.execute("DELETE FROM rsy_travel_group WHERE user_id = %s", (user_id,))
                cursor.execute("DELETE FROM rsy_user WHERE user_id = %s", (user_id,))

    def hidden(self, response, field="csrf_token"):
        match = re.search(rf'name="{field}"\s+value="([^"]+)"', response.get_data(as_text=True))
        self.assertIsNotNone(match, response.get_data(as_text=True)[:500])
        return match[1]

    def post(self, client, url, form=None, token_url=None):
        token = self.hidden(client.get(token_url or url))
        return client.post(url, data={**(form or {}), "csrf_token": token})

    def account(self, employee=False, active=True):
        client = self.app.test_client()
        username = f"qa-{uuid4().hex}"
        password = "Care" + uuid4().hex
        email = f"{username}@example.test"
        response = self.post(client, "/register", dict(username=username, email=email, password=password))
        self.assertEqual(response.status_code, 201)
        row = self.data.fetch_all("SELECT user_id, password_hash FROM rsy_user WHERE username = %s",
                                  (username,))[0]
        user_id = row["user_id"]
        self.users.append(user_id)
        self.assertNotEqual(row["password_hash"], password)
        if employee:
            with self.data.db_cursor(write=True) as cursor:
                cursor.execute("UPDATE rsy_user SET role = 'EMPLOYEE' WHERE user_id = %s", (user_id,))
        response = self.post(client, "/login", dict(username=username, password=password))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/employee/dashboard" if employee else "/customer/dashboard")
        if not active:
            with self.data.db_cursor(write=True) as cursor:
                cursor.execute("UPDATE rsy_user SET is_active = FALSE WHERE user_id = %s", (user_id,))
        return client, user_id, username

    def group(self, client, trip=4):
        response = self.post(client, f"/customer/trips/{trip}/groups?room_id={self.rooms[trip]}",
                             token_url="/customer/dashboard")
        self.assertEqual(response.status_code, 303)
        return response.location.split("?")[0]

    def guest_form(self, name="Avery", age="25", **changes):
        return dict(first_name=name, last_name="O'Neil", age=age, address="1 Harbor Road",
                    nationality="Canada", **changes)

    def add_guest(self, client, group, name="Avery", age="25", **changes):
        response = self.post(client, f"{group}/passengers/new", self.guest_form(name, age, **changes))
        self.assertEqual(response.status_code, 303)

    def review(self, group, trip=4):
        group_id = group.rsplit("/", 1)[1]
        return f"/customer/trips/{trip}/rooms/{self.rooms[trip]}/groups/{group_id}/review"

    def reserve(self, client, group, trip=4):
        review = self.review(group, trip)
        response = self.post(client, review, dict(estimate=self.hidden(client.get(review), "estimate")))
        self.assertEqual(response.status_code, 303)
        confirmation = client.get(response.location)
        self.assertEqual(confirmation.status_code, 200)
        self.assertIn(b"Stateroom reserved", confirmation.data)
        return response.location

    def test_auth_roles_inactive_session_and_csrf(self):
        anonymous = self.app.test_client()
        self.assertEqual(anonymous.get("/customer/profile").location, "/login")
        employee, _, _ = self.account(employee=True)
        self.assertEqual(employee.get("/employee/dashboard").status_code, 200)
        self.assertEqual(employee.get("/customer/dashboard").status_code, 403)
        self.assertEqual(self.post(employee, "/customer/trips/4/groups",
                                   token_url="/employee/dashboard").status_code, 403)
        current, _, _ = self.account()
        self.assertEqual(current.get("/employee/dashboard").status_code, 403)
        self.assertEqual(current.post("/customer/trips/4/groups").status_code, 400)
        self.assertEqual(current.get("/logout").status_code, 405)
        self.assertEqual(self.post(current, "/logout", token_url="/customer/dashboard").location, "/login")
        self.assertEqual(current.get("/customer/groups").location, "/login")
        inactive, _, _ = self.account(active=False)
        self.assertEqual(inactive.get("/customer/bookings").location, "/login")

    def test_catalog_filter_details_and_rooms(self):
        client, _, _ = self.account()
        self.assertIn(b"Cruises with availability", client.get("/customer/dashboard").data)
        response = client.get("/customer/trips?port=8&from=2027-02-01&to=2027-02-01&nights=5")
        self.assertIn(b"1 cruise found", response.data)
        self.assertIn(b"Voyage 4", response.data)
        self.assertNotIn(b"Voyage 5", response.data)
        self.assertIn(b"No cruises match", client.get("/customer/trips?nights=999").data)
        for query in ("port=0", "port=4%27s", "from=2027-02-30", "from=2027-03-01&to=2027-01-01", "nights=-5"):
            self.assertEqual(client.get(f"/customer/trips?{query}").status_code, 400)
        details = client.get("/customer/trips/4")
        for label in (b"Itinerary", b"Dining", b"Activities", b"Stateroom types"):
            self.assertIn(label, details.data)
        self.assertIn(b"sq ft", client.get("/customer/trips/4/rooms").data)
        self.assertEqual(client.get("/customer/trips/999999").status_code, 404)

    def test_quote_capacity_stale_submission_and_multiple_trips(self):
        client, _, _ = self.account()
        group = self.group(client)
        review = self.review(group)
        self.assertIn(b"Add at least one traveler", client.get(review).data)
        self.assertEqual(self.post(client, f"{group}/passengers/new",
                                   self.guest_form(age="126", email="bad")).status_code, 400)
        self.add_guest(client, group, "<b>Avery</b>", "4")
        self.add_guest(client, group, "Casey", "5")
        self.assertIn(b"&lt;b&gt;Avery&lt;/b&gt;", client.get(group).data)
        initial_estimate = self.hidden(client.get(review), "estimate")
        self.assertEqual(initial_estimate, "1000.00")
        group_id = int(group.rsplit("/", 1)[1])
        traveler = self.data.fetch_all("""
            SELECT passenger_id FROM rsy_passenger WHERE group_id = %s AND first_name = %s
        """, (group_id, "<b>Avery</b>"))[0]["passenger_id"]
        path = f"{group}/passengers/{traveler}"
        self.assertEqual(self.post(client, path, self.guest_form("<b>Avery</b>", "6")).status_code, 303)
        stale = self.post(client, review, dict(estimate=initial_estimate))
        self.assertEqual(stale.status_code, 409)
        self.assertIn(b"The booking price has changed", stale.data)
        self.assertEqual(self.hidden(stale, "estimate"), "2000.00")
        self.assertEqual(self.post(client, path, self.guest_form("<b>Avery</b>", "4")).status_code, 303)
        self.assertEqual(len(self.data.fetch_all("SELECT * FROM rsy_booking WHERE group_id = %s", (group_id,))), 0)
        self.reserve(client, group)
        self.assertEqual(self.post(client, review, dict(estimate=initial_estimate),
                                   token_url=group).status_code, 409)
        second = self.group(client, trip=5)
        self.add_guest(client, second)
        self.reserve(client, second, trip=5)
        bookings = client.get("/customer/bookings")
        self.assertIn(b"Voyage 4", bookings.data)
        self.assertIn(b"Voyage 5", bookings.data)
        self.assertIn("no-store", bookings.headers["Cache-Control"])

    def test_price_change_during_confirmation_requires_new_approval(self):
        from customer.routes import create_booking

        client, _, _ = self.account()
        employee, _, _ = self.account(employee=True)
        group = self.group(client)
        group_id = int(group.rsplit("/", 1)[1])
        self.add_guest(client, group, "Casey", "5")
        self.add_guest(client, group, "Riley", "4")
        review = self.review(group)
        original_estimate = self.hidden(client.get(review), "estimate")
        self.assertEqual(original_estimate, "1000.00")
        rate = self.data.fetch_all("""
            SELECT rate_id, nightly_price FROM rsy_trip_room_rate
            WHERE trip_id = 4 AND room_id = %s
        """, (self.rooms[4],))[0]

        def set_test_rate(amount):
            with self.data.db_cursor(write=True) as cursor:
                cursor.execute("UPDATE rsy_trip_room_rate SET nightly_price = %s WHERE rate_id = %s",
                               (amount, rate["rate_id"]))

        self.addCleanup(set_test_rate, rate["nightly_price"])
        for invalid in ("", "-1", "1e3", "NaN", "1000.001", "10000000000"):
            with self.subTest(estimate=invalid):
                rejected = self.post(client, review, dict(estimate=invalid))
                self.assertEqual(rejected.status_code, 400)

        def commit_after_employee_change(**kwargs):
            self.assertEqual(kwargs["expected_total_amount"], original_estimate)
            edit = f"/employee/trips/4/rates/{rate['rate_id']}/edit"
            with ThreadPoolExecutor(max_workers=1) as pool:
                changed = pool.submit(self.post, employee, edit, dict(nightly_price="225.25")).result(timeout=10)
            self.assertEqual(changed.status_code, 303)
            return create_booking(**kwargs)

        with patch("customer.routes.create_booking", side_effect=commit_after_employee_change) as call:
            response = self.post(client, review, dict(estimate=original_estimate))
            call.assert_called_once()
        self.assertEqual(response.status_code, 409)
        self.assertIn(b"The booking price has changed", response.data)
        self.assertIn(b"USD 1,126.25", response.data)
        self.assertEqual(self.hidden(response, "estimate"), "1126.25")
        snapshots = """
            SELECT confirmed_nightly_price, confirmed_total_nights, confirmed_paying_passengers, confirmed_total_amount
            FROM rsy_booking WHERE group_id = %s
        """
        self.assertEqual(self.data.fetch_all(snapshots, (group_id,)), [])
        resubmitted = client.post(review, data=dict(estimate=self.hidden(response, "estimate"),
                                                    csrf_token=self.hidden(response)))
        self.assertEqual(resubmitted.status_code, 303)
        confirmed = {
            "confirmed_nightly_price": Decimal("225.25"),
            "confirmed_total_nights": 5,
            "confirmed_paying_passengers": 1,
            "confirmed_total_amount": Decimal("1126.25"),
        }
        self.assertEqual(self.data.fetch_all(snapshots, (group_id,)), [confirmed])

        # Simulate a subsequent rate change outside the employee guard.
        set_test_rate(Decimal("250.00"))
        self.assertEqual(self.data.fetch_all(snapshots, (group_id,)), [confirmed])
        for page in ("/customer/bookings", resubmitted.location):
            history = client.get(page)
            self.assertIn(b"USD 1,126.25", history.data)
            self.assertNotIn(b"USD 1,250.00", history.data)

    def test_legacy_booking_displays_no_amount_and_confirmed_zero_is_distinct(self):
        client, _, _ = self.account()
        group_id = int(self.group(client).rsplit("/", 1)[1])
        with self.data.db_cursor(write=True) as cursor:
            cursor.execute("""
                INSERT INTO rsy_booking (booking_date, group_id, trip_id, room_id)
                VALUES (CURRENT_DATE, %s, 4, %s)
            """, (group_id, self.rooms[4]))
            booking_id = cursor.lastrowid
        for page in ("/customer/bookings", f"/customer/bookings/{booking_id}"):
            response = client.get(page)
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"Historical fare requires manual verification.", response.data)
            self.assertNotIn(b"USD 0.00", response.data)
            self.assertNotIn(b"USD 1,000.00", response.data)
        free_group = self.group(client, trip=5)
        self.add_guest(client, free_group, "Riley", "4")
        free_booking = self.reserve(client, free_group, trip=5)
        response = client.get(free_booking)
        self.assertIn(b"USD 0.00", response.data)
        self.assertNotIn(b"Historical fare requires manual verification.", response.data)

    def test_departure_blocks_writes_but_retains_booking_history(self):
        from procedures import get_available_rooms
        from transactions import create_booking

        client, user_id, _ = self.account()
        group = self.group(client)
        self.add_guest(client, group)
        booking = self.reserve(client, group)
        cancel = f"{booking}/cancel"
        token = self.hidden(client.get(cancel))
        original = self.data.fetch_all("""
            SELECT trip_id, start_datetime FROM rsy_trip WHERE trip_id IN (4, 5)
        """)

        def restore_dates():
            with self.data.db_cursor(write=True) as cursor:
                cursor.executemany("UPDATE rsy_trip SET start_datetime = %s WHERE trip_id = %s",
                                   [(trip["start_datetime"], trip["trip_id"]) for trip in original])

        self.addCleanup(restore_dates)
        other_group = self.group(client, trip=5)
        self.add_guest(client, other_group)
        other_review = self.review(other_group, trip=5)
        review_page = client.get(other_review)
        group_lock = self.data.lock_portal_group

        def depart_before_lock(cursor, group_id):
            with self.data.db_cursor(write=True) as update:
                update.execute("""
                    UPDATE rsy_trip SET start_datetime = CURRENT_TIMESTAMP - INTERVAL 1 DAY
                    WHERE trip_id IN (4, 5)
                """)
            return group_lock(cursor, group_id)

        with patch.object(self.data, "lock_portal_group", side_effect=depart_before_lock):
            rejected = client.post(cancel, data=dict(csrf_token=token))
        self.assertEqual(rejected.status_code, 409)
        self.assertIn(b"already departed", rejected.data)
        self.assertIn(b"already departed", client.get(booking).data)
        self.assertIn(b"Voyage 4", client.get("/customer/bookings").data)
        self.assertEqual(get_available_rooms(5), [])
        self.assertEqual(client.post(other_review, data=dict(csrf_token=self.hidden(review_page),
                                                           estimate=self.hidden(review_page, "estimate"))).status_code, 409)
        outcome = create_booking(int(other_group.rsplit("/", 1)[1]), 5, self.rooms[5], user_id,
                                 self.hidden(review_page, "estimate"))
        self.assertFalse(outcome["success"])
        self.assertIn("already departed", outcome["message"])

    def test_child_under_five_counts_toward_capacity(self):
        client, _, _ = self.account()
        group = self.group(client)
        self.add_guest(client, group, "Avery", "4")
        self.add_guest(client, group, "Casey", "5")
        review = self.review(group)
        estimate = self.hidden(client.get(review), "estimate")
        self.add_guest(client, group, "Riley", "3")
        page = client.get(review)
        self.assertIn(b"exceeds the stateroom capacity", page.data)
        self.assertIn(b"3 travelers \xc2\xb7 1 paying", page.data)
        self.assertNotIn(b"Confirm reservation", page.data)
        self.assertEqual(self.post(client, review, dict(estimate=estimate)).status_code, 409)
        group_id = int(group.rsplit("/", 1)[1])
        self.assertEqual(self.data.fetch_all("SELECT booking_id FROM rsy_booking WHERE group_id = %s",
                                            (group_id,)), [])

    def test_ownership_contact_update_profile_and_cancellation(self):
        client, user_id, _ = self.account()
        other, other_id, other_name = self.account()
        group = self.group(client)
        self.add_guest(client, group)
        group_id = int(group.rsplit("/", 1)[1])
        passenger_id = self.data.fetch_all("SELECT passenger_id FROM rsy_passenger WHERE group_id = %s",
                                           (group_id,))[0]["passenger_id"]
        person = f"{group}/passengers/{passenger_id}"
        review = self.review(group)
        self.assertEqual(self.post(other, review, dict(estimate="1000.00"),
                                   token_url="/customer/dashboard").status_code, 404)
        self.assertEqual(self.post(client, review.replace("/trips/4/", "/trips/5/"),
                                   token_url=group).status_code, 404)
        self.assertEqual(self.post(client, review.replace(f"/rooms/{self.rooms[4]}/", "/rooms/999999/"),
                                   token_url=group).status_code, 409)
        booking = self.reserve(client, group)
        for url in (group, person, booking, f"{booking}/cancel"):
            self.assertEqual(other.get(url).status_code, 404)
        for url in (person, f"{group}/passengers/new", f"{booking}/cancel"):
            self.assertEqual(self.post(other, url, self.guest_form(),
                                       token_url="/customer/dashboard").status_code, 404)
        self.assertEqual(self.post(client, person, self.guest_form(age="4")).status_code, 409)
        self.assertEqual(self.post(client, person, self.guest_form(email="traveler@example.test")).status_code, 303)
        self.assertIn(b"traveler@example.test", client.get(group).data)
        invalid_email = self.post(client, "/customer/profile",
                                  dict(username=other_name, email="bad\x00address@example.test"))
        self.assertEqual(invalid_email.status_code, 400)
        duplicate = self.post(client, "/customer/profile", dict(username=other_name, email="qa@example.test"))
        self.assertEqual(duplicate.status_code, 409)
        response = self.post(client, "/customer/profile",
                             dict(username=f"edited-{user_id}", email="edited@example.test",
                                  user_id=other_id, role="EMPLOYEE"))
        self.assertEqual(response.status_code, 303)
        self.assertIn(f"Welcome, edited-{user_id}".encode(), client.get("/customer/dashboard").data)
        self.assertIn(other_name.encode(), other.get("/customer/profile").data)
        cancel = f"{booking}/cancel"
        self.assertEqual(client.get(cancel).status_code, 200)
        self.assertEqual(client.get(booking).status_code, 200)
        self.assertEqual(self.post(client, cancel).status_code, 303)
        self.assertEqual(client.get(booking).status_code, 404)
        self.assertIn(b"traveler@example.test", client.get(group).data)
        self.assertIn(b"Choose stateroom", client.get("/customer/trips/4/rooms").data)

    def test_financial_records_block_cancellation(self):
        client, _, _ = self.account()
        group = self.group(client)
        self.add_guest(client, group)
        booking = self.reserve(client, group)
        self.assertEqual(client.get(f"{booking}/cancel").status_code, 200)
        group_id = int(group.rsplit("/", 1)[1])
        cases = (
            ("""
                INSERT INTO rsy_payment (payment_date, payment_amount, payment_method, group_id)
                VALUES (CURRENT_DATE, 10.00, 'SIMULATED', %s)
             """, b"payment on record"),
            ("""
                INSERT INTO rsy_package_purchase (purchase_date, total_amount, package_id, passenger_id, trip_id)
                SELECT CURRENT_DATE, 40.00, 1, passenger_id, 4
                FROM rsy_passenger WHERE group_id = %s
             """, b"package purchase on record"),
        )
        lock_group = self.data.lock_portal_group
        for insert_financial_record, message in cases:
            with self.subTest(record=message):
                cancel = f"{booking}/cancel"
                token = self.hidden(client.get(cancel))
                cancellation_started = Event()

                def mark_cancel_started(*args):
                    cancellation_started.set()
                    return lock_group(*args)

                # Commit after the cancellation has read the owned booking.
                with ThreadPoolExecutor(max_workers=1) as pool:
                    with patch.object(self.data, "lock_portal_group", side_effect=mark_cancel_started):
                        with self.data.db_cursor(write=True) as cursor:
                            cursor.execute(insert_financial_record, (group_id,))
                            future = pool.submit(client.post, cancel, data=dict(csrf_token=token))
                            self.assertTrue(cancellation_started.wait(timeout=5))
                        response = future.result(timeout=10)
                self.assertEqual(response.status_code, 409)
                self.assertIn(message, response.data)
                self.assertIn(message, client.get(booking).data)
                with self.data.db_cursor(write=True) as cursor:
                    cursor.execute("DELETE FROM rsy_payment WHERE group_id = %s", (group_id,))

    def test_same_group_cannot_book_two_different_rooms_concurrently(self):
        client, _, _ = self.account()
        trip = 14
        with self.data.db_cursor(write=True) as cursor:
            cursor.execute("""
                SELECT s.room_id
                FROM rsy_stateroom s JOIN rsy_trip t ON t.ship_id = s.ship_id
                WHERE t.trip_id = %s
                  AND NOT EXISTS (SELECT 1 FROM rsy_trip_room_rate r
                                  WHERE r.trip_id = t.trip_id AND r.room_id = s.room_id)
                  AND NOT EXISTS (SELECT 1 FROM rsy_booking b
                                  WHERE b.trip_id = t.trip_id AND b.room_id = s.room_id)
                ORDER BY s.room_id LIMIT 2
            """, (trip,))
            first_room, second_room = [row["room_id"] for row in cursor.fetchall()]
            rate_ids = []
            for room in (first_room, second_room):
                cursor.execute("""
                    INSERT INTO rsy_trip_room_rate (trip_id, room_id, nightly_price)
                    VALUES (%s, %s, 200.00)
                """, (trip, room))
                rate_ids.append(cursor.lastrowid)

        def clean_rates():
            with self.data.db_cursor(write=True) as cursor:
                cursor.execute("DELETE FROM rsy_trip_room_rate WHERE rate_id IN (%s, %s)", tuple(rate_ids))

        self.addCleanup(clean_rates)
        created = self.post(client, f"/customer/trips/{trip}/groups", token_url="/customer/dashboard")
        self.assertEqual(created.status_code, 303)
        group = created.location
        self.add_guest(client, group)
        group_id = int(group.rsplit("/", 1)[1])
        review = f"/customer/trips/{trip}/rooms/{first_room}/groups/{group_id}/review"
        first_page = client.get(review)
        other_client = self.app.test_client()
        cookie_name = self.app.config["SESSION_COOKIE_NAME"]
        other_client.set_cookie(cookie_name, client.get_cookie(cookie_name).value)
        other_review = f"/customer/trips/{trip}/rooms/{second_room}/groups/{group_id}/review"
        other_page = other_client.get(other_review)
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = [
                pool.submit(browser.post, url, data=dict(csrf_token=self.hidden(page),
                                                         estimate=self.hidden(page, "estimate")))
                for browser, url, page in ((client, review, first_page),
                                           (other_client, other_review, other_page))
            ]
            self.assertEqual(sorted(request.result().status_code for request in responses), [303, 409])
        bookings = self.data.fetch_all("SELECT room_id FROM rsy_booking WHERE group_id = %s", (group_id,))
        self.assertEqual(len(bookings), 1)

    def test_concurrent_group_allocation_and_room_contention(self):
        clients = [self.account()[0], self.account()[0]]
        with ThreadPoolExecutor(max_workers=2) as pool:
            groups = list(pool.map(self.group, clients))
        group_ids = [int(group.rsplit("/", 1)[1]) for group in groups]
        rows = self.data.fetch_all("""
            SELECT group_number FROM rsy_travel_group WHERE group_id IN (%s, %s)
        """, tuple(group_ids))
        self.assertEqual(len({row["group_number"] for row in rows}), 2)
        reviews = [self.review(group) for group in groups]
        forms = []
        for client, group, review in zip(clients, groups, reviews):
            self.add_guest(client, group)
            page = client.get(review)
            forms.append(dict(csrf_token=self.hidden(page), estimate=self.hidden(page, "estimate")))
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(lambda args: args[0].post(args[1], data=args[2]),
                                      zip(clients, reviews, forms)))
        self.assertEqual(sorted(response.status_code for response in responses), [303, 409])
        row = self.data.fetch_all("""
            SELECT COUNT(*) AS total FROM rsy_booking WHERE trip_id = 4 AND room_id = %s
        """, (self.rooms[4],))[0]
        self.assertEqual(row["total"], 1)

    def test_database_failure_response_omits_details(self):
        from mysql.connector import Error

        client, _, _ = self.account()
        with patch("customer.data.list_trips", side_effect=Error("private database detail", errno=2003)):
            response = client.get("/customer/dashboard")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"private database detail", response.data)
