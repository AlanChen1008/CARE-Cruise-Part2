# CARE Cruise Part II — Customer Portal

## Source and plan

Member 1 developed on local branch `customer-portal`, starting from commit
`e07b74a3f4786d94c7e3496ff83fbb00799dcf0c` on GitHub's `database-security`.
At checkout, `main` and `employee` both pointed to the initial commit. Windows
Git rejected the trailing space in the tracked `auth/__init__.py ` path, so the
branch contains a filename-only rename to `auth/__init__.py`. The course
documents and fallback archive remain outside the repository.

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

The work directory is the `CARE-Cruise-Part2` child of the course workspace.
This checkout has a Python 3.14 virtual environment, the dependencies in
`requirements.txt` and a Git-ignored `.env` with generated secrets. The web
server uses `http://127.0.0.1:5001/login`. Register a fresh customer to try the
portal.

The private database uses the existing XAMPP MariaDB 10.11.16 binary, bound to
`127.0.0.1:33367` with its own data directory under `instance/`.
`@@lower_case_table_names` was `1`. The app account has SELECT, INSERT, UPDATE
and DELETE within `care_customer_dev` and EXECUTE on the four deployed routines.
The local admin client configuration is Git-ignored under `instance/`.

If the private database has stopped, start it in a separate PowerShell window
from the repository directory.

```powershell
$careDataDir = Get-Content -LiteralPath 'instance/care-db-path'
& 'D:/xampp/mysql/bin/mariadbd.exe' --no-defaults "--datadir=$careDataDir" --port=33367 --bind-address=127.0.0.1 --skip-name-resolve --character-set-server=utf8mb4 --collation-server=utf8mb4_unicode_ci
```

Run Flask from the repository directory.

```powershell
.\.venv\Scripts\python.exe app.py
```

For a fresh isolated setup, create a venv and install `requirements.txt`.
Configure the keys in `.env.example` for the verified private DB and generate
a new application secret. Run the upstream scripts in this order, using local
execution copies that target the chosen private schema.

1. `database/RSY_CARE_MySQL_Create_Tables.sql`
2. `database/RSY_CARE_PartC_Sample_Data.sql`
3. `database/schema_update.sql`
4. `database/part2_sample_data.sql`
5. `database/stored_procedures.sql`

The private baseline has 16 tables, seven AUTO_INCREMENT columns, a nullable
owner FK from `rsy_travel_group.user_id` and four `SQL SECURITY INVOKER`
routines. It has zero CHECK constraints. The archived Part I constraints were
reviewed as input for Member 2's migration. The unchanged samples contain ten
`Port Side` values and two `24:00` close times. Unlimited Bar already has age
21 and `PER_NIGHT` billing in this sample.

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
| GET | `/bookings` | Shared customer-bookings procedure |
| GET | `/bookings/<booking_id>` | Owned booking, traveler link and service status |
| GET, POST | `/bookings/<booking_id>/cancel` | Review and cancel an eligible owned booking |
| GET, POST | `/profile` | Update own username/email and synchronize the username in the session |

`customer/routes.py` handles validation and HTTP behavior. `customer/data.py`
uses the existing connection factory and parameter bindings. It queries the
trip, ship, ports, stops and facility tables for display. Booking and group
access are scoped by both the authenticated account and matching trip. Booking
insertion, room uniqueness and deadlock retry are handled by
`transactions.create_booking(group_id, trip_id, room_id, user_id)`.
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

## Transactions and operating decisions

- Group numbers are allocated while holding a lock on the trip parent row.
  The trip/group-number unique key protects against duplicate numbers.
- Customer confirmation, cancellation and traveler writes serialize per group
  via a DB connection-level lock. Confirmation rechecks the owner, trip,
  currently available room, party size and fare from the database before
  calling the shared transaction. The submitted estimate is used only to
  detect a changed quote. The shared transaction handles room races across
  groups. Its separate connection commits the booking independently of saved
  traveler and group records, which remain available after a failed attempt.
- The preview uses a Decimal estimate in USD. The procedure's quote for one
  guest covers one nightly rate multiplied by the trip length. The portal
  estimate multiplies this by the billable guest count. A booking row
  records the reservation without persisting an amount or collecting payment.
- An eligible cancellation removes the individual reservation and releases
  inventory. The group and travelers remain saved. The delete transaction
  rechecks ownership and locks the group and passenger FK rows before checking
  for group payments or same-trip package purchases. A group with either
  financial record requires assisted cancellation.
- The portal uses global Flask-WTF CSRF protection, POST for changes, bound
  SQL parameters, Jinja autoescaping, private-response cache control and
  field validation. Ownership failures return 404. Database failures return
  short messages. Registration and password hashing use the shared auth
  implementation.

## Pre-commit transaction review

| Boundary | Current behavior | Team follow-up |
| --- | --- | --- |
| Quote and shared booking insert | POST recomputes the fare and checks current group size and inventory. The group advisory lock serializes Customer Portal traveler changes, booking and cancellation. Member 2's separate transaction validates the active account and group, locks the trip-room rate and uses the unique trip-room constraint to prevent duplicate reservations. | A rate, trip duration or room capacity edit can commit between the portal's reads and the shared transaction's locks. The shared transaction has no expected quote or capacity input. Agree with Member 2 on validation in the booking transaction and with Member 3 on which fare to use for payment. |
| Cancellation and financial writes | The cancel POST verifies ownership and checks the group and same-trip passenger financial records with locking reads. Regression tests exercise payment and purchase commits after cancellation has already read the booking. | The booking can be deleted first. A financial writer that already read it may acquire a lock later and insert against the remaining group or passenger FK. Member 3 needs to use compatible parent locks and revalidate the active booking after acquiring them in the same transaction as the insert. |
| One stateroom per group | Concurrent portal requests for different rooms in one group serialize and only one succeeds. Member 2's public transaction retains its existing room uniqueness contract. | Any other caller that needs the same group rule must coordinate on enforcement with Member 2. |
| Authorization and compatibility | All portal endpoints retain Member 2's live CUSTOMER check. Customer reads use the signed session identity, and writes check the owned account or the group/trip relationship. Availability and booking history continue using the existing procedure wrappers. | Recheck the same paths on the team's MySQL instance after integration. |

## Verification on December 10, 2026

| Check | Actual result |
| --- | --- |
| Dependency, compile and Flask route enumeration | Passed. Customer dashboard has one route, and employee login reaches the existing employee dashboard. |
| DB startup and four stored procedure calls | Passed on MariaDB 10.11.16. Public wrapper emits a Connector/Python `stored_results()` deprecation warning. |
| Member 2 rollback, real DB deadlock, simulated retry | Passed. Rollback restored zero inserts, the database reported error 1213 to one transaction and the simulated retry committed on attempt two. |
| Member 2 booking, concurrency and ownership | Passed using temporary owners on sample groups 4, 5, 24 and 25. One of two concurrent requests reserved the room. Temporary users and bookings were removed and the original owner fields restored. |
| Customer HTTP and DB integration | **9 tests passed**. The regressions cover free children counting toward capacity, stale quotes after traveler edits, two customers contending for one room, one group contending for two rooms and cancellation observing financial records committed during the request. Other coverage includes account roles, CSRF, ownership, profile/traveler updates, cross-cruise bookings and input handling. |
| Chrome acceptance | Passed on desktop 1440 × 960 and mobile 390 × 844. Real registration, login, search, stateroom selection, traveler entry, reservation, traveler/profile edits, cancellation and logout succeeded. The browser also verified the capacity rejection. Ten screens were captured and visually reviewed. All assets loaded locally. |
| Fixture cleanup | Verified 0 users and 0 owned groups, with 30 groups, 40 passengers, 30 bookings, 30 payments and 30 package purchases remaining in the sample database. |
| Team integration | Payment and package navigation, the team's MySQL instance, and the final CHECK migration await integration. |

To rerun the application integration suite on this private fixture setup:

```powershell
$env:CARE_RUN_CUSTOMER_TESTS = '1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Remove-Item Env:CARE_RUN_CUSTOMER_TESTS
```

The test suite checks the loopback configuration and server data directory and cleans up
its own accounts and linked records. Local evidence is available in
`instance/customer-test-results.log`, `instance/baseline-test-results.log`, `instance/shared-module-results.log`,
`instance/customer-browser-results.log` and `instance/demo-screenshots/`.

## Team decisions

1. **Member 2** should coordinate sample fixes, deploy the archived CHECK
   rules in the final migration and rerun on the team's target MySQL server.
   Confirm how employee-side group creation should take the trip parent lock.
2. **Members 2 and 3** should confirm the capacity assumption and decide how the
   booking transaction validates pricing inputs and how payment obtains the
   agreed fare. The current self-service scope is one room per group.
3. **Member 3** should provide the Package Purchase, Simulated Payment and
   history endpoint names, parameter combinations and return paths. Booking
   details provide `booking_id`, `group_id` and `trip_id` after authorization.
   Each new endpoint must independently verify the matching owner and trip.
4. **Members 2 and 3** should define the cancellation/refund policy and agree on
   lock order for the transaction boundary above. Verify both commit orders
   with Member 3's actual endpoints after integration.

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
4. Confirm the reservation and open it under My bookings. Show the booking ID,
   traveler contact update and package/payment integration status.
5. Cancel the booking, verify that the group is still saved and check that
   stateroom 8043 is available again. Show My profile and sign out.
6. Use a separate group aged 37, 5 and 4 to show the same room rejecting three
   travelers, including one under five.
7. Explain route protection, owner filters, bound queries, named and row
   locks, the booking uniqueness constraint and the concurrency test results.

For Report screenshots, use the locally captured dashboard, filter results,
itinerary, inventory, traveler list, estimate, confirmation, mobile booking
list, profile and capacity rejection. The captures use synthetic customer data and a real
reservation in the isolated sample database.

Suggested commit message

```text
Implement customer cruise browsing and stateroom reservations
```
