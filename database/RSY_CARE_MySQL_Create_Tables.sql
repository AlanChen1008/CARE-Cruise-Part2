-- CARE Project Part C: MySQL-compatible version of the updated Oracle DDL.
-- Source: RSY_CARE_Project_Final(1).ddl (generated 2026-11-05).
-- Preserves 15 tables, primary keys, unique constraints, foreign keys, and column comments.
-- Designed for a new/empty RSY_CARE database; does not delete any existing tables.
-- No sample data are inserted by this script.

CREATE DATABASE IF NOT EXISTS RSY_CARE;
USE RSY_CARE;

CREATE TABLE rsy_activity (
    activity_id   INTEGER NOT NULL COMMENT 'Unique identifier for each activity or recreational facility.',
    activity_name VARCHAR(100) NOT NULL COMMENT 'Name of the activity or recreational facility.',
    floor_number  INTEGER NOT NULL COMMENT 'Floor number where the activity or facility is located.',
    age_limit     INTEGER COMMENT 'Minimum age required to participate in the activity, if applicable.',
    ship_id       INTEGER NOT NULL COMMENT 'Identifies the ship where this activity is offered.'
);

ALTER TABLE rsy_activity ADD CONSTRAINT rsy_activity_pk PRIMARY KEY ( activity_id );

CREATE TABLE rsy_booking (
    booking_id   INTEGER NOT NULL COMMENT 'Unique identifier for each stateroom booking.',
    booking_date DATE NOT NULL COMMENT 'Date when the stateroom booking was made.',
    group_id     INTEGER NOT NULL COMMENT 'Identifies the travel group that made this booking.',
    room_id      INTEGER NOT NULL COMMENT 'Identifies the stateroom reserved in this booking.',
    trip_id      INTEGER NOT NULL COMMENT 'Identifies the trip associated with this booking.'
);

ALTER TABLE rsy_booking ADD CONSTRAINT rsy_booking_pk PRIMARY KEY ( booking_id );

ALTER TABLE rsy_booking ADD CONSTRAINT rsy_booking_trip_room_uk UNIQUE ( trip_id,
                                                                         room_id );

CREATE TABLE rsy_package (
    package_id    INTEGER NOT NULL COMMENT 'Unique identifier for each cruise package.',
    package_name  VARCHAR(100) NOT NULL COMMENT 'Name of the cruise package.',
    package_price DECIMAL(10, 2) NOT NULL COMMENT 'Price of the package in US dollars.',
    charge_type   VARCHAR(30) NOT NULL COMMENT 'Billing method used for the package.',
    minimum_age   INTEGER COMMENT 'Minimum passenger age required to purchase the package, if applicable.'
);

ALTER TABLE rsy_package ADD CONSTRAINT rsy_package_pk PRIMARY KEY ( package_id );

CREATE TABLE rsy_package_purchase (
    purchase_id   INTEGER NOT NULL COMMENT 'Unique identifier for each package purchase.',
    purchase_date DATE NOT NULL COMMENT 'Date when the package was purchased.',
    total_amount  DECIMAL(10, 2) NOT NULL COMMENT 'Total amount charged for the package purchase in US dollars.',
    package_id    INTEGER NOT NULL COMMENT 'Identifies the package purchased by the passenger.',
    passenger_id  INTEGER NOT NULL COMMENT 'Identifies the passenger who purchased the package.',
    trip_id       INTEGER NOT NULL COMMENT 'Identifies the trip for which the package was purchased.'
);

ALTER TABLE rsy_package_purchase ADD CONSTRAINT rsy_package_purchase_pk PRIMARY KEY ( purchase_id );

CREATE TABLE rsy_passenger (
    passenger_id INTEGER NOT NULL COMMENT 'Unique identifier for each passenger.',
    first_name   VARCHAR(50) NOT NULL COMMENT 'Passenger''s first name.',
    last_name    VARCHAR(50) NOT NULL COMMENT 'Passenger''s last name.',
    age          INTEGER NOT NULL COMMENT 'Age of the passenger in years.',
    address      VARCHAR(200) NOT NULL COMMENT 'Residential address of the passenger.',
    gender       VARCHAR(20) COMMENT 'Gender of the passenger.',
    nationality  VARCHAR(50) NOT NULL COMMENT 'Nationality of the passenger.',
    email        VARCHAR(100) COMMENT 'Email address of the passenger.',
    phone        VARCHAR(20) COMMENT 'Contact phone number of the passenger.',
    group_id     INTEGER NOT NULL COMMENT 'Identifies the travel group to which the passenger belongs.'
);

ALTER TABLE rsy_passenger ADD CONSTRAINT rsy_passenger_pk PRIMARY KEY ( passenger_id );

CREATE TABLE rsy_payment (
    payment_id     INTEGER NOT NULL COMMENT 'Unique identifier for each payment transaction.',
    payment_date   DATE NOT NULL COMMENT 'Date when the payment was made.',
    payment_amount DECIMAL(10, 2) NOT NULL COMMENT 'Amount paid in US dollars for the transaction.',
    payment_method VARCHAR(30) NOT NULL COMMENT 'Method used to make the payment.',
    group_id       INTEGER NOT NULL COMMENT 'Identifies the travel group that made this payment.'
);

ALTER TABLE rsy_payment ADD CONSTRAINT rsy_payment_pk PRIMARY KEY ( payment_id );

CREATE TABLE rsy_port (
    port_id       INTEGER NOT NULL COMMENT 'Unique identifier for each port.',
    port_name     VARCHAR(100) NOT NULL COMMENT 'Name of the cruise port.',
    state_name    VARCHAR(50) COMMENT 'State or province where the port is located, if applicable.',
    country       VARCHAR(50) NOT NULL COMMENT 'Country where the port is located.',
    address       VARCHAR(200) NOT NULL COMMENT 'Physical address of the port.',
    airport_name  VARCHAR(100) COMMENT 'Name of the nearest airport to the port.',
    parking_spots INTEGER NOT NULL COMMENT 'Number of parking spaces available at the port.'
);

ALTER TABLE rsy_port ADD CONSTRAINT rsy_port_pk PRIMARY KEY ( port_id );

CREATE TABLE rsy_restaurant (
    restaurant_id   INTEGER NOT NULL COMMENT 'Unique identifier for each restaurant or bar.',
    restaurant_name VARCHAR(100) NOT NULL COMMENT 'Name of the restaurant or bar.',
    restaurant_type VARCHAR(30) NOT NULL COMMENT 'Type of dining establishment, such as restaurant or bar.',
    floor_number    INTEGER NOT NULL COMMENT 'Floor number where the restaurant or bar is located.',
    open_time       VARCHAR(10) NOT NULL COMMENT 'Daily opening time of the restaurant or bar.',
    close_time      VARCHAR(10) NOT NULL COMMENT 'Daily closing time of the restaurant or bar.',
    meal_type       VARCHAR(50) COMMENT 'Stores one predefined meal service category: BLD (breakfast, lunch, and dinner), LD (lunch and dinner), D (dinner only), or OTHER.',
    ship_id         INTEGER NOT NULL COMMENT 'Identifies the ship where this restaurant or bar is located.'
);

ALTER TABLE rsy_restaurant ADD CONSTRAINT rsy_restaurant_pk PRIMARY KEY ( restaurant_id );

CREATE TABLE rsy_ship (
    ship_id   INTEGER NOT NULL COMMENT 'Unique identifier for each cruise ship.',
    ship_name VARCHAR(100) NOT NULL COMMENT 'Name of the cruise ship.',
    capacity  INTEGER NOT NULL COMMENT 'Maximum number of passengers the ship can accommodate.'
);

ALTER TABLE rsy_ship ADD CONSTRAINT rsy_ship_pk PRIMARY KEY ( ship_id );

CREATE TABLE rsy_stateroom (
    room_id       INTEGER NOT NULL COMMENT 'Unique identifier for each stateroom.',
    room_number   VARCHAR(10) NOT NULL COMMENT 'Room number assigned to the stateroom on the ship.',
    floor_number  INTEGER NOT NULL COMMENT 'Floor number where the stateroom is located.',
    room_location VARCHAR(20) NOT NULL COMMENT 'Location of the stateroom on the ship.',
    ship_id       INTEGER NOT NULL COMMENT 'Identifies the ship where this stateroom is located.',
    type_id       INTEGER NOT NULL COMMENT 'Identifies the type of this stateroom.'
);

ALTER TABLE rsy_stateroom ADD CONSTRAINT rsy_stateroom_pk PRIMARY KEY ( room_id );

ALTER TABLE rsy_stateroom ADD CONSTRAINT rsy_stateroom_uk1 UNIQUE ( ship_id,
                                                                    room_number );

CREATE TABLE rsy_stateroom_type (
    type_id        INTEGER NOT NULL COMMENT 'Unique identifier for each stateroom type.',
    type_name      VARCHAR(100) NOT NULL COMMENT 'Name of the stateroom type.',
    size_sqft      INTEGER NOT NULL COMMENT 'Size of the stateroom in square feet.',
    bed_count      INTEGER NOT NULL COMMENT 'Number of beds available in the stateroom.',
    bathroom_count DECIMAL(3, 1) NOT NULL COMMENT 'Number of bathrooms in the stateroom.',
    balcony_count  INTEGER NOT NULL COMMENT 'Number of balconies in the stateroom.'
);

ALTER TABLE rsy_stateroom_type ADD CONSTRAINT rsy_stateroom_type_pk PRIMARY KEY ( type_id );

CREATE TABLE rsy_travel_group (
    group_id     INTEGER NOT NULL COMMENT 'Unique identifier for each travel group.',
    group_number INTEGER NOT NULL COMMENT 'Group number assigned within a cruise trip.',
    trip_id      INTEGER NOT NULL COMMENT 'Identifies the trip associated with this travel group.'
);

ALTER TABLE rsy_travel_group ADD CONSTRAINT rsy_travel_group_pk PRIMARY KEY ( group_id );

ALTER TABLE rsy_travel_group ADD CONSTRAINT rsy_travel_group_uk1 UNIQUE ( trip_id,
                                                                          group_number );

CREATE TABLE rsy_trip (
    trip_id        INTEGER NOT NULL COMMENT 'Unique identifier for each cruise trip.',
    trip_name      VARCHAR(100) NOT NULL COMMENT 'Name or description of the cruise trip.',
    start_datetime TIMESTAMP NOT NULL COMMENT 'Scheduled departure date and time of the trip.',
    end_datetime   TIMESTAMP NOT NULL COMMENT 'Scheduled completion date and time of the trip.',
    total_nights   INTEGER NOT NULL COMMENT 'Total number of nights for the cruise trip.',
    ship_id        INTEGER NOT NULL COMMENT 'Identifies the ship assigned to this trip.',
    start_port_id  INTEGER NOT NULL COMMENT 'Identifies the port where the trip begins.',
    end_port_id    INTEGER NOT NULL COMMENT 'Identifies the port where the trip ends.'
);

ALTER TABLE rsy_trip ADD CONSTRAINT rsy_trip_pk PRIMARY KEY ( trip_id );

CREATE TABLE rsy_trip_room_rate (
    rate_id       INTEGER NOT NULL COMMENT 'Unique identifier for each trip room rate.',
    nightly_price DECIMAL(10, 2) NOT NULL COMMENT 'Price per night for a stateroom on a specific cruise trip, in USD.',
    trip_id       INTEGER NOT NULL COMMENT 'Identifies the trip for which this room rate applies.',
    room_id       INTEGER NOT NULL COMMENT 'Identifies the stateroom associated with this rate.'
);

ALTER TABLE rsy_trip_room_rate ADD CONSTRAINT rsy_trip_room_rate_pk PRIMARY KEY ( rate_id );

ALTER TABLE rsy_trip_room_rate ADD CONSTRAINT rsy_trip_room_rate_uk1 UNIQUE ( trip_id,
                                                                              room_id );

CREATE TABLE rsy_trip_stop (
    stop_id            INTEGER NOT NULL COMMENT 'Unique identifier for each trip stop.',
    stop_sequence      INTEGER NOT NULL COMMENT 'Order of the port stop within the trip itinerary.',
    arrival_datetime   TIMESTAMP NOT NULL COMMENT 'Scheduled arrival date and time at the port.',
    departure_datetime TIMESTAMP NOT NULL COMMENT 'Scheduled departure date and time from the port.',
    trip_id            INTEGER NOT NULL COMMENT 'Identifies the trip associated with this scheduled stop.',
    port_id            INTEGER NOT NULL COMMENT 'Identifies the port visited during this stop.'
);

ALTER TABLE rsy_trip_stop ADD CONSTRAINT rsy_trip_stop_pk PRIMARY KEY ( stop_id );

ALTER TABLE rsy_trip_stop ADD CONSTRAINT rsy_trip_stop_uk1 UNIQUE ( trip_id,
                                                                    stop_sequence );

ALTER TABLE rsy_activity
    ADD CONSTRAINT rsy_activity_ship_fk FOREIGN KEY ( ship_id )
        REFERENCES rsy_ship ( ship_id );

ALTER TABLE rsy_booking
    ADD CONSTRAINT rsy_booking_group_fk FOREIGN KEY ( group_id )
        REFERENCES rsy_travel_group ( group_id );

ALTER TABLE rsy_booking
    ADD CONSTRAINT rsy_booking_room_fk FOREIGN KEY ( room_id )
        REFERENCES rsy_stateroom ( room_id );

ALTER TABLE rsy_booking
    ADD CONSTRAINT rsy_booking_trip_fk FOREIGN KEY ( trip_id )
        REFERENCES rsy_trip ( trip_id );

ALTER TABLE rsy_travel_group
    ADD CONSTRAINT rsy_group_trip_fk FOREIGN KEY ( trip_id )
        REFERENCES rsy_trip ( trip_id );

ALTER TABLE rsy_passenger
    ADD CONSTRAINT rsy_passenger_group_fk FOREIGN KEY ( group_id )
        REFERENCES rsy_travel_group ( group_id );

ALTER TABLE rsy_payment
    ADD CONSTRAINT rsy_payment_group_fk FOREIGN KEY ( group_id )
        REFERENCES rsy_travel_group ( group_id );

ALTER TABLE rsy_package_purchase
    ADD CONSTRAINT rsy_purchase_package_fk FOREIGN KEY ( package_id )
        REFERENCES rsy_package ( package_id );

ALTER TABLE rsy_package_purchase
    ADD CONSTRAINT rsy_purchase_passenger_fk FOREIGN KEY ( passenger_id )
        REFERENCES rsy_passenger ( passenger_id );

ALTER TABLE rsy_package_purchase
    ADD CONSTRAINT rsy_purchase_trip_fk FOREIGN KEY ( trip_id )
        REFERENCES rsy_trip ( trip_id );

ALTER TABLE rsy_trip_room_rate
    ADD CONSTRAINT rsy_rate_room_fk FOREIGN KEY ( room_id )
        REFERENCES rsy_stateroom ( room_id );

ALTER TABLE rsy_trip_room_rate
    ADD CONSTRAINT rsy_rate_trip_fk FOREIGN KEY ( trip_id )
        REFERENCES rsy_trip ( trip_id );

ALTER TABLE rsy_restaurant
    ADD CONSTRAINT rsy_restaurant_ship_fk FOREIGN KEY ( ship_id )
        REFERENCES rsy_ship ( ship_id );

ALTER TABLE rsy_stateroom
    ADD CONSTRAINT rsy_room_ship_fk FOREIGN KEY ( ship_id )
        REFERENCES rsy_ship ( ship_id );

ALTER TABLE rsy_stateroom
    ADD CONSTRAINT rsy_room_type_fk FOREIGN KEY ( type_id )
        REFERENCES rsy_stateroom_type ( type_id );

ALTER TABLE rsy_trip_stop
    ADD CONSTRAINT rsy_stop_port_fk FOREIGN KEY ( port_id )
        REFERENCES rsy_port ( port_id );

ALTER TABLE rsy_trip_stop
    ADD CONSTRAINT rsy_stop_trip_fk FOREIGN KEY ( trip_id )
        REFERENCES rsy_trip ( trip_id );

ALTER TABLE rsy_trip
    ADD CONSTRAINT rsy_trip_end_port_fk FOREIGN KEY ( end_port_id )
        REFERENCES rsy_port ( port_id );

ALTER TABLE rsy_trip
    ADD CONSTRAINT rsy_trip_ship_fk FOREIGN KEY ( ship_id )
        REFERENCES rsy_ship ( ship_id );

ALTER TABLE rsy_trip
    ADD CONSTRAINT rsy_trip_start_port_fk FOREIGN KEY ( start_port_id )
        REFERENCES rsy_port ( port_id );

-- Verify that all 15 tables exist:
SHOW TABLES;
SELECT COUNT(*) AS table_count
FROM information_schema.tables
WHERE table_schema = 'RSY_CARE' AND table_type = 'BASE TABLE';
