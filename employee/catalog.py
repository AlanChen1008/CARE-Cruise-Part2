"""Fixed schema, display and filter definitions for employee records."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Column:
    key: str
    label: str
    kind: str = "text"
    link: str = ""
    link_key: str = ""


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    kind: str = "text"
    limit: int = 100
    required: bool = True
    minimum: int = 1
    maximum: int = 2_147_483_647
    choices: tuple = ()
    source: str = ""


@dataclass(frozen=True)
class Filter:
    key: str
    label: str
    expression: str
    choices: tuple = ()
    source: str = ""


@dataclass(frozen=True)
class Resource:
    label: str
    singular: str
    table: str
    key: str
    columns: tuple
    search: tuple
    joins: str = ""
    extra: str = ""
    fields: tuple = ()
    detail: tuple = ()
    filters: tuple = ()
    date_field: str = ""
    default_order: str = ""
    create: bool = False
    delete: bool = False
    note: str = ""

    @property
    def source(self):
        return f"{self.table} e {self.joins}"

    @property
    def select(self):
        return f"SELECT e.*{self.extra} FROM {self.source}"


C = Column
F = Field
ROOM_LOCATIONS = ("FORWARD", "AFT", "PORT", "STARBOARD")
MEAL_TYPES = ("BLD", "LD", "D", "OTHER")
CHARGE_TYPES = ("PER_NIGHT", "PER_TRIP")

SHIP = F("ship_id", "Ship", "select", source="ships")
ROOM_TYPE = F("type_id", "Stateroom type", "select", source="room-types")
SHIP_FILTER = Filter("ship_id", "Ship", "e.ship_id", source="ships")
TRIP_FILTER = Filter("trip_id", "Cruise", "e.trip_id", source="trips")
SHIP_COLUMN = C("ship_name", "Ship", link="ships", link_key="ship_id")
TRIP_COLUMN = C("trip_name", "Cruise", link="trips", link_key="trip_id")
GROUP_COLUMN = C("group_id", "Travel group ID", link="travel-groups")
PACKAGE_COLUMN = C("package_name", "Package", link="packages", link_key="package_id")
PASSENGER_COLUMN = C("passenger_name", "Traveler", link="passengers", link_key="passenger_id")

RESOURCES = {
    "ships": Resource(
        "Ships", "ship", "rsy_ship", "ship_id",
        (C("ship_name", "Ship"), C("capacity", "Capacity", "number")),
        ("e.ship_name", "e.ship_id"), fields=(F("ship_name", "Ship name"), F("capacity", "Passenger capacity", "int")),
        create=True, delete=True,
    ),
    "ports": Resource(
        "Ports", "port", "rsy_port", "port_id",
        (C("port_name", "Port"), C("country", "Country"), C("state_name", "State / province"),
         C("parking_spots", "Parking spaces", "number")),
        ("e.port_name", "e.country", "e.state_name", "e.address", "e.airport_name"),
        fields=(F("port_name", "Port name"), F("state_name", "State / province", limit=50, required=False),
                F("country", "Country", limit=50), F("address", "Address", limit=200),
                F("airport_name", "Nearest airport", required=False), F("parking_spots", "Parking spaces", "int", minimum=0)),
        detail=(C("address", "Address"), C("airport_name", "Nearest airport")), create=True, delete=True,
    ),
    "trips": Resource(
        "Cruises", "cruise", "rsy_trip", "trip_id",
        (C("trip_name", "Cruise"), SHIP_COLUMN, C("start_port", "Departure port"), C("end_port", "Arrival port"),
         C("start_datetime", "Departs", "datetime"), C("total_nights", "Nights", "number")),
        ("e.trip_name", "sh.ship_name", "origin.port_name", "destination.port_name", "e.trip_id"),
        joins="""JOIN rsy_ship sh ON sh.ship_id = e.ship_id
                 JOIN rsy_port origin ON origin.port_id = e.start_port_id
                 JOIN rsy_port destination ON destination.port_id = e.end_port_id""",
        extra=", sh.ship_name, origin.port_name AS start_port, destination.port_name AS end_port",
        fields=(F("trip_name", "Cruise name"), SHIP, F("start_port_id", "Departure port", "select", source="ports"),
                F("end_port_id", "Arrival port", "select", source="ports"),
                F("start_datetime", "Departure date and time", "datetime"),
                F("end_datetime", "Arrival date and time", "datetime")),
        detail=(C("end_datetime", "Arrives", "datetime"),), filters=(SHIP_FILTER,),
        date_field="e.start_datetime", default_order="start_datetime", create=True, delete=True,
        note="Nights are calculated from the departure and arrival dates.",
    ),
    "staterooms": Resource(
        "Staterooms", "stateroom", "rsy_stateroom", "room_id",
        (C("room_number", "Stateroom"), SHIP_COLUMN,
         C("type_name", "Type", link="room-types", link_key="type_id"),
         C("floor_number", "Deck", "number"), C("room_location", "Location")),
        ("e.room_number", "sh.ship_name", "rt.type_name", "e.room_location"),
        joins="JOIN rsy_ship sh ON sh.ship_id = e.ship_id JOIN rsy_stateroom_type rt ON rt.type_id = e.type_id",
        extra=", sh.ship_name, rt.type_name, rt.bed_count",
        fields=(F("room_number", "Room number", limit=10), SHIP, ROOM_TYPE, F("floor_number", "Deck", "int", minimum=0),
                F("room_location", "Location", "select", choices=ROOM_LOCATIONS)),
        detail=(C("bed_count", "Beds", "number"),),
        filters=(SHIP_FILTER, Filter("type_id", "Type", "e.type_id", source="room-types"),
                 Filter("room_location", "Location", "e.room_location", choices=ROOM_LOCATIONS)), create=True, delete=True,
    ),
    "room-types": Resource(
        "Stateroom types", "stateroom type", "rsy_stateroom_type", "type_id",
        (C("type_name", "Type"), C("bed_count", "Beds", "number"), C("size_sqft", "Area (sq ft)", "number"),
         C("bathroom_count", "Bathrooms"), C("balcony_count", "Balconies", "number")),
        ("e.type_name",), note="The case study defines the stateroom categories.",
    ),
    "packages": Resource(
        "Packages", "package", "rsy_package", "package_id",
        (C("package_name", "Package"), C("package_price", "Unit price", "money"), C("charge_type", "Billing", "billing"),
         C("minimum_age", "Minimum age", "number")),
        ("e.package_name",), fields=(F("package_price", "Unit price (USD)", "money"),),
        filters=(Filter("charge_type", "Billing", "e.charge_type", choices=CHARGE_TYPES),),
        note="The five case-study packages use fixed names, billing units and eligibility. Price changes affect future purchases.",
    ),
    "restaurants": Resource(
        "Restaurants", "restaurant", "rsy_restaurant", "restaurant_id",
        (C("restaurant_name", "Restaurant or bar"), SHIP_COLUMN, C("restaurant_type", "Type"),
         C("floor_number", "Deck", "number"), C("open_time", "Opens"), C("close_time", "Closes"), C("meal_type", "Meals")),
        ("e.restaurant_name", "e.restaurant_type", "sh.ship_name"),
        joins="JOIN rsy_ship sh ON sh.ship_id = e.ship_id", extra=", sh.ship_name",
        fields=(F("restaurant_name", "Restaurant or bar name"), F("restaurant_type", "Type", limit=30), SHIP,
                F("floor_number", "Deck", "int", minimum=0), F("open_time", "Opens", "time"),
                F("close_time", "Closes", "time"), F("meal_type", "Meal service", "select", required=False, choices=MEAL_TYPES)),
        filters=(SHIP_FILTER, Filter("meal_type", "Meals", "e.meal_type", choices=MEAL_TYPES)), create=True, delete=True,
        note="Use 00:00 for both times for 24-hour service. Other hours must start and end on the same day.",
    ),
    "activities": Resource(
        "Activities", "activity", "rsy_activity", "activity_id",
        (C("activity_name", "Activity"), SHIP_COLUMN, C("floor_number", "Deck", "number"),
         C("age_limit", "Minimum age", "number")),
        ("e.activity_name", "sh.ship_name"),
        joins="JOIN rsy_ship sh ON sh.ship_id = e.ship_id", extra=", sh.ship_name",
        fields=(F("activity_name", "Activity name"), SHIP, F("floor_number", "Deck", "int", minimum=0),
                F("age_limit", "Minimum age", "int", required=False, minimum=0, maximum=125)),
        filters=(SHIP_FILTER,), create=True, delete=True,
    ),
    "passengers": Resource(
        "Passengers", "passenger", "rsy_passenger", "passenger_id",
        (PASSENGER_COLUMN, C("age", "Age", "number"), C("nationality", "Nationality"), TRIP_COLUMN, GROUP_COLUMN),
        ("e.first_name", "e.last_name", "CONCAT(e.first_name, ' ', e.last_name)", "e.email", "e.passenger_id", "e.group_id"),
        joins="JOIN rsy_travel_group g ON g.group_id = e.group_id JOIN rsy_trip t ON t.trip_id = g.trip_id",
        extra=", CONCAT(e.first_name, ' ', e.last_name) AS passenger_name, t.trip_name, g.trip_id",
        fields=(F("first_name", "First name", limit=50), F("last_name", "Last name", limit=50),
                F("age", "Age", "int", minimum=0, maximum=125), F("address", "Address", limit=200),
                F("nationality", "Nationality", limit=50), F("gender", "Gender", limit=20, required=False),
                F("email", "Email", "email", required=False), F("phone", "Phone", "phone", limit=20, required=False)),
        detail=(C("address", "Address"), C("gender", "Gender"), C("email", "Email"), C("phone", "Phone")),
        filters=(Filter("trip_id", "Cruise", "g.trip_id", source="trips"),),
        note="Traveler age is locked after a booking or financial record exists. Contact details can still be updated.",
    ),
    "travel-groups": Resource(
        "Travel groups", "travel group", "rsy_travel_group", "group_id",
        (C("group_id", "Group ID"), C("group_number", "Group number"), TRIP_COLUMN, C("username", "Customer account"),
         C("guest_count", "Travelers", "number")),
        ("e.group_id", "e.group_number", "t.trip_name", "u.username"),
        joins="JOIN rsy_trip t ON t.trip_id = e.trip_id LEFT JOIN rsy_user u ON u.user_id = e.user_id",
        extra=""", t.trip_name, u.username,
                  (SELECT COUNT(*) FROM rsy_passenger p WHERE p.group_id = e.group_id) AS guest_count""",
        filters=(TRIP_FILTER,), note="Account ownership is maintained in the customer portal.",
    ),
    "bookings": Resource(
        "Bookings", "booking", "rsy_booking", "booking_id",
        (C("booking_id", "Booking ID"), TRIP_COLUMN,
         C("room_number", "Stateroom", link="staterooms", link_key="room_id"), GROUP_COLUMN, C("username", "Customer account"),
         C("booking_date", "Reserved", "date")),
        ("e.booking_id", "e.group_id", "t.trip_name", "s.room_number", "u.username"),
        joins="""JOIN rsy_trip t ON t.trip_id = e.trip_id
                 JOIN rsy_stateroom s ON s.room_id = e.room_id
                 JOIN rsy_travel_group g ON g.group_id = e.group_id
                 LEFT JOIN rsy_user u ON u.user_id = g.user_id""",
        extra=""", t.trip_name, s.room_number, u.username, g.user_id, g.trip_id AS group_trip_id, t.start_datetime,
                  t.start_datetime > CURRENT_TIMESTAMP AS upcoming""",
        filters=(TRIP_FILTER,), detail=(C("start_datetime", "Departs", "datetime"),),
        date_field="e.booking_date", default_order="-booking_date",
    ),
    "payments": Resource(
        "Payments", "payment", "rsy_payment", "payment_id",
        (C("payment_id", "Payment ID"), C("payment_date", "Date", "date"), C("payment_method", "Method"),
         C("payment_amount", "Amount", "money"), GROUP_COLUMN, TRIP_COLUMN),
        ("e.payment_id", "e.group_id", "e.payment_method", "t.trip_name", "u.username"),
        joins="""JOIN rsy_travel_group g ON g.group_id = e.group_id
                 JOIN rsy_trip t ON t.trip_id = g.trip_id
                 LEFT JOIN rsy_user u ON u.user_id = g.user_id""",
        extra=", t.trip_name, g.trip_id, u.username",
        detail=(C("username", "Customer account"),),
        filters=(Filter("payment_method", "Method", "e.payment_method", source="payment-methods"),
                 Filter("trip_id", "Cruise", "g.trip_id", source="trips")),
        date_field="e.payment_date", default_order="-payment_date",
        note="Payment records are read-only.",
    ),
    "purchases": Resource(
        "Package purchases", "package purchase", "rsy_package_purchase", "purchase_id",
        (C("purchase_id", "Purchase ID"), PACKAGE_COLUMN, PASSENGER_COLUMN, TRIP_COLUMN,
         C("purchase_date", "Date", "date"), C("total_amount", "Amount", "money")),
        ("e.purchase_id", "k.package_name", "p.first_name", "p.last_name", "t.trip_name"),
        joins="""JOIN rsy_package k ON k.package_id = e.package_id
                 JOIN rsy_passenger p ON p.passenger_id = e.passenger_id
                 JOIN rsy_travel_group g ON g.group_id = p.group_id
                 JOIN rsy_trip t ON t.trip_id = e.trip_id""",
        extra=", k.package_name, CONCAT(p.first_name, ' ', p.last_name) AS passenger_name, t.trip_name, p.group_id, g.trip_id AS group_trip_id",
        detail=(GROUP_COLUMN,),
        filters=(Filter("package_id", "Package", "e.package_id", source="packages"), TRIP_FILTER),
        date_field="e.purchase_date", default_order="-purchase_date",
        note="Purchase history uses the amount recorded at checkout.",
    ),
}

NAVIGATION = (
    ("Fleet & itineraries", ("ships", "ports", "trips", "staterooms", "room-types", "restaurants", "activities")),
    ("Guests & finance", ("passengers", "travel-groups", "bookings", "packages", "purchases", "payments")),
)

STOP_FIELDS = (F("port_id", "Port", "select", source="ports"),
               F("stop_sequence", "Stop sequence", "int"),
               F("arrival_datetime", "Arrival date and time", "datetime"),
               F("departure_datetime", "Departure date and time", "datetime"))
RATE_FIELDS = (F("room_id", "Stateroom", "select", source="trip-rooms"),
               F("nightly_price", "Nightly price (USD)", "money"))
