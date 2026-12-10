
-- RSY CARE Cruise Management System
-- Project Part II
-- Database Schema Extension
-- User Authentication and Authorization

USE RSY_CARE;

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

-- Verify the new table
DESCRIBE rsy_user;

SHOW TABLES;

USE RSY_CARE;

ALTER TABLE rsy_trip_room_rate
MODIFY COLUMN rate_id INT NOT NULL AUTO_INCREMENT;