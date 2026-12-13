# CARE Cruise Part II — Customer Portal

## Source and plan

Member 1 developed on local branch `customer-portal`, starting from commit
`e07b74a3f4786d94c7e3496ff83fbb00799dcf0c` on GitHub's `database-security`.
At checkout, `main` and `employee` both pointed to the initial commit. Windows
Git rejected the trailing space in the tracked `auth/__init__.py ` path, so the
branch contains a filename-only rename to `auth/__init__.py`. The course
documents and fallback archive remain outside the repository.

The final Member 1 review is in the separate `CARE-Cruise-Part2-PR2-Review`
checkout on local branch `review/pr-2-member1`. PR #2 head
`cdfe3c65edce5793c7b1be5652cefdae9abe17ce` targets `employee`. It and
Member 1's earlier integration commit `2d981b2fd1ad92b0a5d1d8a605ea0fcf79c41cac`
share the same parents, `employee` `cd8a019` and `database-security`
`7189b53`. PR #2 also contains checkout snapshot billing, payment cutoff
handling, employee-assisted reservations and a MySQL upgrade tool.

The local review changes preserve the PR's booking-detail data contract,
shared currency formatting, cancellation transaction and Member 3
checkout. Member 1 restores decimal input validation and a fresh read of
the owned group, travelers and room after `PRICE_CHANGED`, updates the
customer navigation copy, and restores three additional customer regressions.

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

In `CARE-Cruise-Part2-PR2-Review`, this Windows setup reuses the original
checkout's Python 3.14 virtual environment and pinned dependencies. The
integration checkout has its own Git-ignored `.env` and generated secrets.
The test DB is `CARE_PR2_M3_TEST` on `127.0.0.1:33420`, using a portable
**MySQL Community Server 8.4.13** process with a fresh temporary data directory.
The app account has SELECT, INSERT, UPDATE, DELETE and EXECUTE on this schema
only. [MySQL Windows ZIP distribution](https://dev.mysql.com/downloads/mysql/8.4.html?os=3)

If the private database has stopped, start it in a separate PowerShell window
from the repository directory.

```powershell
$careMySql = Get-Content -LiteralPath 'instance/mysql84-root'
$careDataDir = Get-Content -LiteralPath 'instance/care-db-path'
& (Join-Path $careMySql 'bin/mysqld.exe') --no-defaults "--basedir=$careMySql" "--datadir=$careDataDir" --lower-case-table-names=1 --port=33420 --bind-address=127.0.0.1 --mysqlx=OFF --skip-log-bin
```

Run Flask from the integration checkout on a separate loopback port.

```powershell
..\CARE-Cruise-Part2\.venv\Scripts\python.exe -m flask --app app run --host 127.0.0.1 --port 5043
```

For a fresh private schema, generate SQL with
`python scripts/prepare_member3_mysql.py --database CARE_PR2_M3_TEST`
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
bookings with NULL snapshots. This review uses a fresh Windows MySQL database.
The deployment team still needs to verify the structure and upgrade path
for its existing shared database.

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
- **Payment cutoff.** For this integration review, the customer can pay
  until the database clock reaches `end_datetime`. The checkout hides
  payment controls at the boundary and the write checks the cutoff again.
  The final policy remains a team decision.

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
| Quote and shared insert | An employee repricing between the portal check and the shared insert produces a 409 with the refreshed amount. The second confirmation creates a single snapshot booking. | Reproduce the two-request demo on the team's deployment fixture. |
| Checkout and stored price | Member 3's ledger now reads the stored snapshot after a live rate edit. A NULL snapshot displays `Manual Review Required` and the payment transaction refuses online settlement. Past payments and purchases remain readable. | Assisted settlement and refunds remain team policy. |
| Cancellation and financial writes | The common group lock serializes checkout and cancellation. The existing Member 3 transaction rechecks booking existence after acquiring the common lock, and cancellation rechecks committed financial records before deleting. | Keep any future settlement or refund flow on compatible transaction rules. |

## Verification on December 11, 2026

| Check | Actual result |
| --- | --- |
| Customer HTTP and DB regression | **12/12 passed** on independent Windows MySQL 8.4.13. The original nine cases were retained. The three restored cases exercise a stale quote during the transaction handoff and later rate change, NULL versus a confirmed zero fare, and departure gating at the cancellation write. |
| Employee and checkout suite | **24/24 passed** on the same independent MySQL fixture. The PR's tests were run unmodified and cover staff authorization, capacity, database constraints, refund-free cancellation guards and transaction ordering. |
| Previously blocked payment scenarios | **Both passed.** After an employee changed the live rate again, the customer payment page and booking history still showed the USD 751.25 snapshot. A legacy NULL booking kept its USD 43.20 payment and USD 40.00 package history, showed `Manual Review Required`, and rejected a new online payment before any insert. |
| Exact payment cutoff | A payment one second before `end_datetime` succeeded. Submission exactly at the cutoff was rejected. An additional attempt crossed the cutoff after the read-time validation and the conditional INSERT still rejected it. Only the eligible payment appeared in the ledger. |
| Chrome navigation | My bookings linked to Booking Details, packages and payments. The browser completed a package purchase and a partial payment, then returned from each checkout page to the same reservation. |
| Isolated upgrade rehearsal | A separate database from the old `employee` initializer passed read-only preflight. Applying the upgrade twice preserved the original columns and rows in all 16 tables and the 30 legacy NULL fares. This evidence uses the generated baseline and a lowercase schema name. |

To rerun the application integration suite on this private fixture setup:

```powershell
$env:CARE_RUN_CUSTOMER_TESTS = '1'
..\CARE-Cruise-Part2\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_customer_portal.py' -v
Remove-Item Env:CARE_RUN_CUSTOMER_TESTS
```

The test suite checks the loopback host, `_M3_TEST` schema and server data
directory in `instance/care-db-path` before creating fixtures. The local
evidence includes `mysql84-schema.log`, `test_customer_portal-mysql84.log`,
`test_member3-mysql84.log`, `pr2-checkout-probes.log`,
`pr2-upgrade-mysql84.log` and `pr2-upgrade-preflight.log` under `instance/`.

## Team decisions

1. **Upgrade preflight** now follows MySQL's `lower_case_table_names`
   setting (commit `fd48267`). On Windows MySQL 8.4.13 with mode 1, a
   mixed-case schema name passed preflight. Running the upgrade twice
   preserved the original data across all 16 tables and left the 30
   historical fares NULL. Verify the actual shared baseline on a backup
   before upgrading it.
2. **The team** should confirm the end-of-sailing payment cutoff, capacity
   assumption, treatment of legacy multi-room balances and any assisted
   cancellation or refund policy.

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
   and return to the same reservation. Show the preserved room charge after
   repricing, and a legacy booking whose existing ledger remains readable.
6. Show an already-departed booking in history and a legacy NULL snapshot
   with the manual-verification message. A separate fresh group can show
   the capacity rejection for three travelers in the same two-person cabin.
7. Explain the expected quote, snapshot write, departure check, shared
   group lock and concurrency test results.

Use synthetic travelers and the private review database for the walkthrough.
