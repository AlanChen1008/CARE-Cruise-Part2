
-- =====================================================
-- RSY CARE Cruise Management System
-- Project Part II
-- Database Schema Extension
-- =====================================================

USE RSY_CARE;


-- =====================================================
-- 1. User Authentication and Authorization
-- =====================================================

CREATE TABLE IF NOT EXISTS rsy_user (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,

    role ENUM('CUSTOMER', 'EMPLOYEE')
        NOT NULL DEFAULT 'CUSTOMER',

    passenger_id INT UNIQUE,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ON UPDATE CURRENT_TIMESTAMP,

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    CONSTRAINT rsy_user_passenger_fk
        FOREIGN KEY (passenger_id)
        REFERENCES rsy_passenger(passenger_id)
        ON DELETE SET NULL
);


-- =====================================================
-- 2. Travel Group Ownership
-- Allow one customer to own multiple travel groups
-- and make reservations for multiple cruise trips.
-- =====================================================

ALTER TABLE rsy_travel_group
ADD COLUMN user_id INT NULL,
ADD CONSTRAINT rsy_group_user_fk
    FOREIGN KEY (user_id)
    REFERENCES rsy_user(user_id)
    ON DELETE RESTRICT
    ON UPDATE CASCADE;


-- =====================================================
-- 3. AUTO_INCREMENT Primary Keys
-- =====================================================

ALTER TABLE rsy_booking
MODIFY COLUMN booking_id INT NOT NULL AUTO_INCREMENT;

ALTER TABLE rsy_passenger
MODIFY COLUMN passenger_id INT NOT NULL AUTO_INCREMENT;

ALTER TABLE rsy_travel_group
MODIFY COLUMN group_id INT NOT NULL AUTO_INCREMENT;

ALTER TABLE rsy_payment
MODIFY COLUMN payment_id INT NOT NULL AUTO_INCREMENT;

ALTER TABLE rsy_package_purchase
MODIFY COLUMN purchase_id INT NOT NULL AUTO_INCREMENT;

ALTER TABLE rsy_trip_room_rate
MODIFY COLUMN rate_id INT NOT NULL AUTO_INCREMENT;


-- =====================================================
-- 4. Verify Updated Database Schema
-- =====================================================

SHOW TABLES;

DESCRIBE rsy_user;

DESCRIBE rsy_travel_group;

DESCRIBE rsy_booking;

DESCRIBE rsy_passenger;

DESCRIBE rsy_payment;

DESCRIBE rsy_package_purchase;

DESCRIBE rsy_trip_room_rate;

SHOW CREATE TABLE rsy_travel_group;


-- =====================================================
-- End of Database Schema Extension
-- =====================================================
