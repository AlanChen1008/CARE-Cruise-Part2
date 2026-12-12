# CARE Cruise Part II — Customer Portal

## Source and plan

Member 1 developed on local branch `customer-portal`, starting from commit
`e07b74a3f4786d94c7e3496ff83fbb00799dcf0c` on GitHub's `database-security`.
At checkout, `main` and `employee` both pointed to the initial commit. Windows
Git rejected the trailing space in the tracked `auth/__init__.py ` path, so the
branch contains a filename-only rename to `auth/__init__.py`. The course
documents and fallback archive remain outside the repository.

The snapshot integration is in the separate `CARE-Cruise-Part2-Integration`
checkout on local branch `integration/booking-snapshot`. Its HEAD is
Member 3's `employee` commit `cd8a019291c4a5032a12527c87f5b67a64e09b5a`,
which contains Member 1's `c19cd2fa5d9e1784d3dd949bdaa3cf006f3c66f2`.
Member 2's `database-security` commit
`7189b53c48804a3856b1afbfe175e082eb13f150` is the pending local merge head.
Both tips descend from `e07b74a`. The only conflict was the initializer.
The integrated copy uses Member 2's initializer verbatim. The merge and
Member 1 adaptation are available for review before a commit.

The implementation follows the Part II browser, role separation, CRUD, security
and concurrency requirements. The Part I business case supplies the cruise,
stateroom, traveler and age rules.

| Phase | Implemented work |
| --- | --- |
| Baseline | Clone the GitHub branch, check schema and shared code, install pinned Python packages, import samples into a private database |
| Catalog | Build the dashboard, filters, cruise details and stateroom selection |
| Reservation | Save owned travel groups and travelers, validate capacity and estimate, call the shared booking transaction |
| Account and bookings | List and inspect owned bookings, edit traveler details, cancel eligible bookings, edit profile |
| Verification | Run public-module checks, customer HTTP and database tests, and Chrome desktop and mobile acceptance |

## Local setup and running

In `CARE-Cruise-Part2-Integration`, this Windows setup reuses the original
checkout's Python 3.14 virtual environment and pinned dependencies. The
integration checkout has its own Git-ignored `.env` and generated secrets.
The test DB is `CARE_SNAPSHOT_M3_TEST` on `127.0.0.1:33419`, using the
existing XAMPP **MariaDB 10.11.16** binary and a separate data directory under
`instance/snapshot-db`. The app account has SELECT, INSERT, UPDATE, DELETE
and EXECUTE on this schema only.

If the private database has stopped, start it in a separate PowerShell window
from the repository directory.

```powershell
$careDataDir = Get-Content -LiteralPath 'instance/care-db-path'
& 'D:/xampp/mysql/bin/mariadbd.exe' --no-defaults "--datadir=$careDataDir" --port=33419 --bind-address=127.0.0.1 --skip-name-resolve --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci
```

Run Flask from the integration checkout on a separate loopback port.

```powershell
..\CARE-Cruise-Part2\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 5042
```

For a fresh private schema, generate SQL with
`python scripts/prepare_member3_mysql.py --database CARE_SNAPSHOT_M3_TEST`
and import its UTF-8 output into the verified private server. Configure the
keys in `.env.example` with that server's restricted app user and generate a
new application secret. The unified initializer applies AUTO_INCREMENT
before the original foreign keys, loads and normalizes the samples, restores
the 13 CHECK constraints, and applies `booking_price_snapshot.sql` before
creating the updated stored procedures. It is a fresh-schema initializer.
The optional purchase uniqueness proposal is outside this setup.

The imported database was verified to have **16 tables, 22 foreign keys,
14 AUTO_INCREMENT columns, 13 CHECK constraints, four stored procedures and
four nullable booking snapshot columns**. The local fixtures preserve old
bookings with NULL snapshots. This run provides MariaDB evidence. The
target MySQL 8.4 environment and existing-database upgrade still need team verification.

## Routes and database dependencies

All paths below are relative to `/customer`. The customer Blueprint applies
Member 2's role decorator to every route and requires an active CUSTOMER.
Login, registration and logout use Member 2's existing endpoints. The
customer login redirects to the new dashboard at the existing URL.

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/dashboard` | First three cruises with available inventory |
| GET | `/trips` | Departure/arrival port, inclusive departure date range and exact night count |
| GET | `/trips/<trip_id>` | Cruise, ordered stops, dining, activities and stateroom types |
| GET | `/trips/<trip_id>/rooms` | Shared availability procedure with added deck location, bed count and area |
| GET | `/trips/<trip_id>/rooms/<room_id>` | Start reservation with a new or previously saved group |
| GET | `/groups` | Own travel groups across cruises |
| POST | `/trips/<trip_id>/groups` | Allocate trip-specific number and save new owned group |
| GET | `/trips/<trip_id>/groups/<group_id>` | View own group and travelers |
| GET, POST | `/trips/<trip_id>/groups/<group_id>/passengers/new` | Add a traveler to an unbooked group |
| GET, POST | `/trips/<trip_id>/groups/<group_id>/passengers/<passenger_id>` | Update an owned traveler, including contact details after reservation |
| GET, POST | `/trips/<trip_id>/rooms/<room_id>/groups/<group_id>/review` | Calculate estimate, validate and reserve |
| GET | `/bookings` | Shared customer-bookings procedure with confirmed or legacy price status |
| GET | `/bookings/<booking_id>` | Owned booking, stored fare and links to packages and payments |
| GET, POST | `/bookings/<booking_id>/cancel` | Review and cancel an eligible owned booking before departure |
| GET, POST | `/profile` | Update own username/email and synchronize the username in the session |

`customer/routes.py` handles validation and HTTP behavior. `customer/data.py`
uses the existing connection factory and parameter bindings. It queries the
trip, ship, ports, stops and facility tables for display. Booking and group
access are scoped by both the authenticated account and matching trip. Booking
insertion, room uniqueness and deadlock retry are handled by
`transactions.create_booking(group_id, trip_id, room_id, user_id, expected_total_amount)`.
`procedures.get_available_rooms()` supplies availability, and
`procedures.get_customer_bookings()` supplies the cross-cruise history.
The Bootstrap 5.3.3 CSS and MIT license are bundled locally for the demo.

## Assumptions

- **Fare and capacity.** Guests aged five or older pay the nightly rate.
  Children under five stay free. Every traveler counts toward stateroom
  capacity, using `rsy_stateroom_type.bed_count` as the limit. The capacity
  rule is pending team confirmation because the Part I case describes bed
  counts in terms of guests aged five and older.
- **One active stateroom per self-service group.** Each new self-service
  reservation uses an unbooked Travel Group. A customer can create multiple
  groups for one cruise and reuse a group after cancellation. Existing
  multi-room groups remain visible and require assisted cancellation.
- **Historical fares.** A reservation is CONFIRMED when its saved total
  exists. A genuine zero fare remains a confirmed USD 0.00. A LEGACY row
  with a NULL total requires manual verification. The customer history
  displays the saved amount for confirmed bookings and the verification
  message for legacy rows.
- **Departure time.** New reservations and customer self-service
  cancellation close when the database clock reaches the sailing's
  `start_datetime`. Existing past reservations remain available in
  history. An eligible cancellation releases its room and preserves the
  travel group and travelers.

## Transactions and operating decisions

- Group numbers are allocated while holding a lock on the trip parent row.
  The trip/group-number unique key protects against duplicate numbers.
- Customer confirmation, cancellation and traveler writes serialize per
  group. POST accepts a nonnegative decimal amount with at most ten whole
  digits and two fractional digits. The shared transaction takes row locks,
  validates ownership, departure, capacity and uniqueness, recomputes the
  authoritative fare, and stores nightly price, nights, paying traveler
  count and total on success.
- On `PRICE_CHANGED`, the portal reads the trip, available room, group and
  travelers again and shows the current estimate with HTTP 409. This
  response requires a second explicit confirm POST. The transaction rolls
  back the stale attempt and the saved travelers remain available.
- An eligible cancellation removes the individual reservation and releases
  inventory. The group and travelers remain saved. The delete transaction
  rechecks ownership and locks the trip, group and passenger FK rows before
  checking payments and same-trip package purchases. The DELETE also
  checks the departure time. A group with either financial record requires
  assisted cancellation. Customer and Employee Portal continue calling
  the same cancellation service.
- The portal uses global Flask-WTF CSRF protection, POST for changes, bound
  SQL parameters, Jinja autoescaping, private-response cache control and
  field validation. Ownership failures return 404. Database failures return
  short messages. Registration and password hashing use the shared auth
  implementation.

## Integration boundaries

| Boundary | Current behavior | Team follow-up |
| --- | --- | --- |
| Quote and shared insert | An employee repricing between the portal check and the shared insert produced a 409 with the refreshed amount. The second confirmation created a single snapshot booking. | Recheck on the team's MySQL target. |
| Checkout and stored price | Booking Details and My bookings keep the saved total after a later rate change. Package and payment pages and both return links are reachable. | **Payment snapshot acceptance is blocked.** Member 3's ledger still reads the live rate. In the browser fixture, history kept USD 1,126.25 while payment displayed USD 1,250.00 after repricing. For a NULL-snapshot historical reservation, payment still calculated USD 1,200.00. Member 3 owns both fixes. |
| Cancellation and financial writes | The common group lock serializes checkout and cancellation. The existing Member 3 transaction rechecks booking existence after acquiring the common lock, and cancellation rechecks committed financial records before deleting. | Keep any future settlement or refund flow on compatible transaction rules. |

## Verification on December 11, 2026

| Check | Actual result |
| --- | --- |
| Customer HTTP and DB regression | **12 passed**, including the employee repricing interleaving, explicit reconfirmation, persisted snapshot, NULL versus a confirmed zero fare, post-departure protection, RBAC, ownership, CSRF, capacity, contention and financial-record protection. |
| Shared tests | **Nine commands passed**, covering connection, all four procedures, booking and price-snapshot unit scenarios, retry, rollback, real deadlock, concurrent booking and ownership. One booking with the expected snapshot was written in the two-request contention fixture. |
| Employee and checkout suite | **19/20 unmodified tests passed** on MariaDB. The remaining test expects MySQL CHECK error 3819. An engine-specific follow-up executed its 13 negative CHECKs, all rejected as MariaDB error 4025, and verified the error handler. |
| Chrome walkthrough | Customer registration, live repricing, reconfirmation, history, both checkout links and their return links passed at desktop and mobile widths. Nine screenshots recorded. |
| End-to-end payment amount | **Blocked** on the confirmed-price and legacy scenarios in the boundary table above. Basic navigation and the Member 3 checkout regression do not assert snapshot acceptance. |

To rerun the application integration suite on this private fixture setup:

```powershell
$env:CARE_RUN_CUSTOMER_TESTS = '1'
..\CARE-Cruise-Part2\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_customer_portal.py' -v
Remove-Item Env:CARE_RUN_CUSTOMER_TESTS
```

The test suite checks the loopback host, `_M3_TEST` schema and server data
directory in `instance/care-db-path` before creating fixtures. The local
evidence includes `snapshot-schema.log`, `customer-portal-tests.log`,
`shared-transaction-tests.log`, `member3-integration-tests.log`,
`member3-engine-followup.log` and `snapshot-browser-tests.log` under
`instance/`. Updated screenshots are in `instance/snapshot-demo-screenshots/`.

## Team decisions

1. **Member 3** should adapt the payment ledger to use the confirmed
   stateroom total and route NULL snapshots to manual verification. Re-run
   both observed amount failures and normal split payment after the update.
2. **Member 2** should verify the integrated schema and booking transaction
   on the team's MySQL 8.4 target and approve the upgrade path for any
   existing shared database.
3. **The team** should finalize the capacity assumption, treatment of
   legacy multi-room balances and any assisted cancellation or refund policy.

## Report and demo material

**Report draft.** The Customer Portal connects cruise discovery and room
reservation with account-scoped travel groups and booking history. For each
sailing, the application obtains inventory through a stored procedure and
shows room attributes from the relational schema. The portal validates the
party size and recomputes an estimated fare on the server before invoking the
shared booking transaction. That transaction locks the trip-room rate and
prevents concurrent customers from reserving the same room. Booking details,
traveler updates and cancellations independently check the relationship
between the booking, travel group and authenticated account.

**Lessons learned draft.** The group owner foreign key provides consistent
authorization across voyages and makes the booking detail route safe to open
directly. Testing two simultaneous requests showed the distinction between
availability at the time of display and availability when the reservation
commits. Saving travel groups independently gives customers a way to retry
after a conflict. The database holds payments at the group level and
purchases at the passenger and trip level, so cancellation needs both checks
and a coordinated strategy for concurrent financial writes.

**Demo flow**

1. Register and sign in. Show the dashboard and filter for Los Angeles,
   February 1, 2027 and five nights. Open Voyage 4.
2. Show the itinerary, ship amenities and Oceanview stateroom 8043.
3. Create a travel group with travelers aged 37 and 4. Review USD 1,000.00
   for one billable guest at USD 200.00 × five nights. Both guests use capacity.
4. Change the test rate before confirmation to demonstrate the stale
   quote 409. Confirm the refreshed amount, then show the saved fare in
   Booking Details and My bookings.
5. Follow Cruise packages and Payments and balance from Booking Details
   and return to the same reservation. Present payment snapshot acceptance
   as pending until Member 3's fix is verified.
6. Show an already-departed booking in history and a legacy NULL snapshot
   with the manual-verification message. A separate fresh group can show
   the capacity rejection for three travelers in the same two-person cabin.
7. Explain the expected quote, snapshot write, departure check, shared
   group lock and concurrency test results.

The refreshed screenshots pair the original and updated quote with the
confirmed booking, two checkout pages, a departed booking, the mobile
booking list and the legacy booking detail. They use synthetic travelers
and the private integration database.
