-- CARE Part C sample records. Execute ONCE after creating all 15 tables.

-- Based on RSY_CARE_MySQL_Create_Tables.sql.

-- Uses the seven stateroom types and five package types explicitly defined by case study.

-- NOTE: assignment parent minimum 10 conflicts with the limited predefined types; clarify with instructor.

USE RSY_CARE;

START TRANSACTION;

-- rsy_ship: 10 rows

INSERT INTO rsy_ship (ship_id, ship_name, capacity) VALUES

(1, 'CARE Explorer', 1950),
(2, 'CARE Horizon', 2100),
(3, 'CARE Odyssey', 2250),
(4, 'CARE Discovery', 2400),
(5, 'CARE Voyager', 2550),
(6, 'CARE Serenity', 2700),
(7, 'CARE Adventure', 2850),
(8, 'CARE Majesty', 3000),
(9, 'CARE Sunrise', 3150),
(10, 'CARE Oceanic', 3300);

-- rsy_port: 35 rows

INSERT INTO rsy_port (port_id, port_name, state_name, country, address, airport_name, parking_spots) VALUES

(1, 'Miami', 'Florida', 'USA', 'Cruise terminal area, Miami', 'Nearest airport to Miami', 420),
(2, 'Port Canaveral', 'Florida', 'USA', 'Cruise terminal area, Port Canaveral', 'Nearest airport to Port Canaveral', 440),
(3, 'Fort Lauderdale', 'Florida', 'USA', 'Cruise terminal area, Fort Lauderdale', 'Nearest airport to Fort Lauderdale', 460),
(4, 'Tampa', 'Florida', 'USA', 'Cruise terminal area, Tampa', 'Nearest airport to Tampa', 480),
(5, 'Jacksonville', 'Florida', 'USA', 'Cruise terminal area, Jacksonville', 'Nearest airport to Jacksonville', 500),
(6, 'New Orleans', 'Louisiana', 'USA', 'Cruise terminal area, New Orleans', 'Nearest airport to New Orleans', 520),
(7, 'Galveston', 'Texas', 'USA', 'Cruise terminal area, Galveston', 'Nearest airport to Galveston', 540),
(8, 'Los Angeles', 'California', 'USA', 'Cruise terminal area, Los Angeles', 'Nearest airport to Los Angeles', 560),
(9, 'Long Beach', 'California', 'USA', 'Cruise terminal area, Long Beach', 'Nearest airport to Long Beach', 580),
(10, 'San Diego', 'California', 'USA', 'Cruise terminal area, San Diego', 'Nearest airport to San Diego', 600),
(11, 'San Francisco', 'California', 'USA', 'Cruise terminal area, San Francisco', 'Nearest airport to San Francisco', 620),
(12, 'Seattle', 'Washington', 'USA', 'Cruise terminal area, Seattle', 'Nearest airport to Seattle', 640),
(13, 'New York', 'New York', 'USA', 'Cruise terminal area, New York', 'Nearest airport to New York', 660),
(14, 'Boston', 'Massachusetts', 'USA', 'Cruise terminal area, Boston', 'Nearest airport to Boston', 680),
(15, 'Baltimore', 'Maryland', 'USA', 'Cruise terminal area, Baltimore', 'Nearest airport to Baltimore', 700),
(16, 'Norfolk', 'Virginia', 'USA', 'Cruise terminal area, Norfolk', 'Nearest airport to Norfolk', 720),
(17, 'Charleston', 'South Carolina', 'USA', 'Cruise terminal area, Charleston', 'Nearest airport to Charleston', 740),
(18, 'Honolulu', 'Hawaii', 'USA', 'Cruise terminal area, Honolulu', 'Nearest airport to Honolulu', 760),
(19, 'Juneau', 'Alaska', 'USA', 'Cruise terminal area, Juneau', 'Nearest airport to Juneau', 780),
(20, 'Ketchikan', 'Alaska', 'USA', 'Cruise terminal area, Ketchikan', 'Nearest airport to Ketchikan', 800),
(21, 'Vancouver', 'British Columbia', 'Canada', 'Cruise terminal area, Vancouver', 'Nearest airport to Vancouver', 820),
(22, 'Victoria', 'British Columbia', 'Canada', 'Cruise terminal area, Victoria', 'Nearest airport to Victoria', 840),
(23, 'Halifax', 'Nova Scotia', 'Canada', 'Cruise terminal area, Halifax', 'Nearest airport to Halifax', 860),
(24, 'Quebec City', 'Quebec', 'Canada', 'Cruise terminal area, Quebec City', 'Nearest airport to Quebec City', 880),
(25, 'Montreal', 'Quebec', 'Canada', 'Cruise terminal area, Montreal', 'Nearest airport to Montreal', 900),
(26, 'Cozumel', 'Quintana Roo', 'Mexico', 'Cruise terminal area, Cozumel', 'Nearest airport to Cozumel', 920),
(27, 'Costa Maya', 'Quintana Roo', 'Mexico', 'Cruise terminal area, Costa Maya', 'Nearest airport to Costa Maya', 940),
(28, 'Ensenada', 'Baja California', 'Mexico', 'Cruise terminal area, Ensenada', 'Nearest airport to Ensenada', 960),
(29, 'Cabo San Lucas', 'Baja California Sur', 'Mexico', 'Cruise terminal area, Cabo San Lucas', 'Nearest airport to Cabo San Lucas', 980),
(30, 'Puerto Vallarta', 'Jalisco', 'Mexico', 'Cruise terminal area, Puerto Vallarta', 'Nearest airport to Puerto Vallarta', 1000),
(31, 'Nassau', NULL, 'Bahamas', 'Cruise terminal area, Nassau', 'Nearest airport to Nassau', 1020),
(32, 'Freeport', NULL, 'Bahamas', 'Cruise terminal area, Freeport', 'Nearest airport to Freeport', 1040),
(33, 'Ocho Rios', NULL, 'Jamaica', 'Cruise terminal area, Ocho Rios', 'Nearest airport to Ocho Rios', 1060),
(34, 'George Town', NULL, 'Cayman Islands', 'Cruise terminal area, George Town', 'Nearest airport to George Town', 1080),
(35, 'Philipsburg', NULL, 'Sint Maarten', 'Cruise terminal area, Philipsburg', 'Nearest airport to Philipsburg', 1100);

-- rsy_stateroom_type: 7 rows

INSERT INTO rsy_stateroom_type (type_id, type_name, size_sqft, bed_count, bathroom_count, balcony_count) VALUES

(1, 'The Haven Suite', 1000, 6, 3, 2),
(2, 'Club Balcony Suite', 800, 4, 2, 2),
(3, 'Family Large Balcony', 600, 4, 2, 1),
(4, 'Family Balcony', 400, 4, 1.5, 1),
(5, 'Oceanview window', 300, 2, 1, 0),
(6, 'Inside stateroom', 200, 2, 1, 0),
(7, 'Studio stateroom', 150, 1, 1, 0);

-- rsy_package: 5 rows

INSERT INTO rsy_package (package_id, package_name, package_price, charge_type, minimum_age) VALUES

(1, 'Water and Non-Alcoholic', 40, 'PER_NIGHT', 5),
(2, 'Unlimited Bar', 80, 'PER_NIGHT', 21),
(3, 'Internet 200 minutes, 100 GB', 150, 'PER_TRIP', 5),
(4, 'Unlimited internet', 250, 'PER_TRIP', 5),
(5, 'Specialty dining', 60, 'PER_NIGHT', 5);

-- rsy_stateroom: 30 rows

INSERT INTO rsy_stateroom (room_id, room_number, floor_number, room_location, ship_id, type_id) VALUES

(1, '6011', 6, 'Forward', 1, 1),
(2, '7012', 7, 'Aft', 1, 2),
(3, '8013', 8, 'Port Side', 1, 3),
(4, '6021', 6, 'Forward', 2, 4),
(5, '7022', 7, 'Aft', 2, 5),
(6, '8023', 8, 'Port Side', 2, 6),
(7, '6031', 6, 'Forward', 3, 7),
(8, '7032', 7, 'Aft', 3, 1),
(9, '8033', 8, 'Port Side', 3, 2),
(10, '6041', 6, 'Forward', 4, 3),
(11, '7042', 7, 'Aft', 4, 4),
(12, '8043', 8, 'Port Side', 4, 5),
(13, '6051', 6, 'Forward', 5, 6),
(14, '7052', 7, 'Aft', 5, 7),
(15, '8053', 8, 'Port Side', 5, 1),
(16, '6061', 6, 'Forward', 6, 2),
(17, '7062', 7, 'Aft', 6, 3),
(18, '8063', 8, 'Port Side', 6, 4),
(19, '6071', 6, 'Forward', 7, 5),
(20, '7072', 7, 'Aft', 7, 6),
(21, '8073', 8, 'Port Side', 7, 7),
(22, '6081', 6, 'Forward', 8, 1),
(23, '7082', 7, 'Aft', 8, 2),
(24, '8083', 8, 'Port Side', 8, 3),
(25, '6091', 6, 'Forward', 9, 4),
(26, '7092', 7, 'Aft', 9, 5),
(27, '8093', 8, 'Port Side', 9, 6),
(28, '6101', 6, 'Forward', 10, 7),
(29, '7102', 7, 'Aft', 10, 1),
(30, '8103', 8, 'Port Side', 10, 2);

-- rsy_restaurant: 20 rows

INSERT INTO rsy_restaurant (restaurant_id, restaurant_name, restaurant_type, floor_number, open_time, close_time, meal_type, ship_id) VALUES

(1, 'Common Buffet', 'Restaurant', 6, '07:00', '21:00', 'BLD', 1),
(2, 'Italian Specialty', 'Restaurant', 8, '18:00', '22:00', 'D', 1),
(3, 'Mexican Specialty', 'Restaurant', 7, '18:00', '22:00', 'D', 2),
(4, 'La-carte Continental', 'Restaurant', 6, '12:00', '20:00', 'LD', 2),
(5, 'Tokyo Ramen Japanese', 'Restaurant', 5, '12:00', '20:00', 'LD', 3),
(6, 'Ming Wok Chinese', 'Restaurant', 5, '12:00', '20:00', 'LD', 3),
(7, 'Round Clock Cafe', 'Restaurant', 10, '00:00', '24:00', 'OTHER', 4),
(8, 'Pool Bar', 'Bar', 10, '10:00', '22:00', 'OTHER', 4),
(9, 'Stout Bar', 'Bar', 7, '10:00', '22:00', 'OTHER', 5),
(10, 'Common Buffet', 'Restaurant', 6, '07:00', '21:00', 'BLD', 5),
(11, 'Italian Specialty', 'Restaurant', 8, '18:00', '22:00', 'D', 6),
(12, 'Mexican Specialty', 'Restaurant', 7, '18:00', '22:00', 'D', 6),
(13, 'La-carte Continental', 'Restaurant', 6, '12:00', '20:00', 'LD', 7),
(14, 'Tokyo Ramen Japanese', 'Restaurant', 5, '12:00', '20:00', 'LD', 7),
(15, 'Ming Wok Chinese', 'Restaurant', 5, '12:00', '20:00', 'LD', 8),
(16, 'Round Clock Cafe', 'Restaurant', 10, '00:00', '24:00', 'OTHER', 8),
(17, 'Pool Bar', 'Bar', 10, '10:00', '22:00', 'OTHER', 9),
(18, 'Stout Bar', 'Bar', 7, '10:00', '22:00', 'OTHER', 9),
(19, 'Common Buffet', 'Restaurant', 6, '07:00', '21:00', 'BLD', 10),
(20, 'Italian Specialty', 'Restaurant', 8, '18:00', '22:00', 'D', 10);

-- rsy_activity: 20 rows

INSERT INTO rsy_activity (activity_id, activity_name, floor_number, age_limit, ship_id) VALUES

(1, 'Theater', 8, NULL, 1),
(2, 'Casino', 7, 21, 1),
(3, 'Library', 3, NULL, 2),
(4, 'Children Play Area', 3, NULL, 2),
(5, 'Gym', 5, NULL, 3),
(6, 'Outdoor Pool', 11, NULL, 3),
(7, 'Indoor Pool', 9, NULL, 4),
(8, 'Whirlpool', 11, NULL, 4),
(9, 'Steam Room', 9, NULL, 5),
(10, 'Sauna', 9, NULL, 5),
(11, 'Yoga Room', 5, NULL, 6),
(12, 'Night Club', 8, 21, 6),
(13, 'Tennis Court', 11, NULL, 7),
(14, 'Theater', 8, NULL, 7),
(15, 'Casino', 7, 21, 8),
(16, 'Library', 3, NULL, 8),
(17, 'Children Play Area', 3, NULL, 9),
(18, 'Gym', 5, NULL, 9),
(19, 'Outdoor Pool', 11, NULL, 10),
(20, 'Indoor Pool', 9, NULL, 10);

-- rsy_trip: 20 rows

INSERT INTO rsy_trip (trip_id, trip_name, start_datetime, end_datetime, total_nights, ship_id, start_port_id, end_port_id) VALUES

(1, 'CARE Caribbean & Coastal Voyage 1', '2027-01-05 00:00:00', '2027-01-11 00:00:00', 6, 1, 2, 8),
(2, 'CARE Caribbean & Coastal Voyage 2', '2027-01-14 00:00:00', '2027-01-21 00:00:00', 7, 2, 4, 10),
(3, 'CARE Caribbean & Coastal Voyage 3', '2027-01-23 00:00:00', '2027-01-31 00:00:00', 8, 3, 6, 12),
(4, 'CARE Caribbean & Coastal Voyage 4', '2027-02-01 00:00:00', '2027-02-06 00:00:00', 5, 4, 8, 14),
(5, 'CARE Caribbean & Coastal Voyage 5', '2027-02-10 00:00:00', '2027-02-16 00:00:00', 6, 5, 10, 16),
(6, 'CARE Caribbean & Coastal Voyage 6', '2027-02-19 00:00:00', '2027-02-26 00:00:00', 7, 6, 12, 18),
(7, 'CARE Caribbean & Coastal Voyage 7', '2027-02-28 00:00:00', '2027-03-08 00:00:00', 8, 7, 14, 20),
(8, 'CARE Caribbean & Coastal Voyage 8', '2027-03-09 00:00:00', '2027-03-14 00:00:00', 5, 8, 16, 22),
(9, 'CARE Caribbean & Coastal Voyage 9', '2027-03-18 00:00:00', '2027-03-24 00:00:00', 6, 9, 18, 24),
(10, 'CARE Caribbean & Coastal Voyage 10', '2027-03-27 00:00:00', '2027-04-03 00:00:00', 7, 10, 20, 26),
(11, 'CARE Caribbean & Coastal Voyage 11', '2027-04-05 00:00:00', '2027-04-13 00:00:00', 8, 1, 22, 28),
(12, 'CARE Caribbean & Coastal Voyage 12', '2027-04-14 00:00:00', '2027-04-19 00:00:00', 5, 2, 24, 30),
(13, 'CARE Caribbean & Coastal Voyage 13', '2027-04-23 00:00:00', '2027-04-29 00:00:00', 6, 3, 26, 32),
(14, 'CARE Caribbean & Coastal Voyage 14', '2027-05-02 00:00:00', '2027-05-09 00:00:00', 7, 4, 28, 34),
(15, 'CARE Caribbean & Coastal Voyage 15', '2027-05-11 00:00:00', '2027-05-19 00:00:00', 8, 5, 30, 1),
(16, 'CARE Caribbean & Coastal Voyage 16', '2027-05-20 00:00:00', '2027-05-25 00:00:00', 5, 6, 32, 3),
(17, 'CARE Caribbean & Coastal Voyage 17', '2027-05-29 00:00:00', '2027-06-04 00:00:00', 6, 7, 34, 5),
(18, 'CARE Caribbean & Coastal Voyage 18', '2027-06-07 00:00:00', '2027-06-14 00:00:00', 7, 8, 1, 7),
(19, 'CARE Caribbean & Coastal Voyage 19', '2027-06-16 00:00:00', '2027-06-24 00:00:00', 8, 9, 3, 9),
(20, 'CARE Caribbean & Coastal Voyage 20', '2027-06-25 00:00:00', '2027-06-30 00:00:00', 5, 10, 5, 11);

-- rsy_travel_group: 30 rows

INSERT INTO rsy_travel_group (group_id, group_number, trip_id) VALUES

(1, 1, 1),
(2, 1, 2),
(3, 1, 3),
(4, 1, 4),
(5, 1, 5),
(6, 1, 6),
(7, 1, 7),
(8, 1, 8),
(9, 1, 9),
(10, 1, 10),
(11, 1, 11),
(12, 1, 12),
(13, 1, 13),
(14, 1, 14),
(15, 1, 15),
(16, 1, 16),
(17, 1, 17),
(18, 1, 18),
(19, 1, 19),
(20, 1, 20),
(21, 2, 1),
(22, 2, 2),
(23, 2, 3),
(24, 2, 4),
(25, 2, 5),
(26, 2, 6),
(27, 2, 7),
(28, 2, 8),
(29, 2, 9),
(30, 2, 10);

-- rsy_passenger: 40 rows

INSERT INTO rsy_passenger (passenger_id, first_name, last_name, age, address, gender, nationality, email, phone, group_id) VALUES

(1, 'Alex', 'Lee', 23, '101 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest001@example.com', '555-010-0001', 1),
(2, 'Jordan', 'Garcia', 24, '102 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest002@example.com', '555-010-0002', 2),
(3, 'Taylor', 'Kim', 25, '103 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest003@example.com', '555-010-0003', 3),
(4, 'Morgan', 'Wilson', 26, '104 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest004@example.com', '555-010-0004', 4),
(5, 'Casey', 'Martinez', 27, '105 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest005@example.com', '555-010-0005', 5),
(6, 'Riley', 'Davis', 28, '106 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest006@example.com', '555-010-0006', 6),
(7, 'Avery', 'Hall', 29, '107 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest007@example.com', '555-010-0007', 7),
(8, 'Jamie', 'Patel', 30, '108 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest008@example.com', '555-010-0008', 8),
(9, 'Drew', 'Smith', 31, '109 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest009@example.com', '555-010-0009', 9),
(10, 'Sam', 'Lopez', 32, '110 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest010@example.com', '555-010-0010', 10),
(11, 'Robin', 'Wang', 33, '111 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest011@example.com', '555-010-0011', 11),
(12, 'Cameron', 'Singh', 34, '112 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest012@example.com', '555-010-0012', 12),
(13, 'Sydney', 'White', 35, '113 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest013@example.com', '555-010-0013', 13),
(14, 'Charlie', 'Young', 36, '114 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest014@example.com', '555-010-0014', 14),
(15, 'Parker', 'Chen', 37, '115 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest015@example.com', '555-010-0015', 15),
(16, 'Skyler', 'Brown', 38, '116 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest016@example.com', '555-010-0016', 16),
(17, 'Noah', 'Nguyen', 39, '117 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest017@example.com', '555-010-0017', 17),
(18, 'Mia', 'Clark', 40, '118 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest018@example.com', '555-010-0018', 18),
(19, 'Liam', 'Johnson', 41, '119 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest019@example.com', '555-010-0019', 19),
(20, 'Emma', 'Moore', 42, '120 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest020@example.com', '555-010-0020', 20),
(21, 'Alex', 'Lee', 43, '121 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest021@example.com', '555-010-0021', 21),
(22, 'Jordan', 'Garcia', 44, '122 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest022@example.com', '555-010-0022', 22),
(23, 'Taylor', 'Kim', 45, '123 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest023@example.com', '555-010-0023', 23),
(24, 'Morgan', 'Wilson', 46, '124 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest024@example.com', '555-010-0024', 24),
(25, 'Casey', 'Martinez', 47, '125 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest025@example.com', '555-010-0025', 25),
(26, 'Riley', 'Davis', 48, '126 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest026@example.com', '555-010-0026', 26),
(27, 'Avery', 'Hall', 49, '127 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest027@example.com', '555-010-0027', 27),
(28, 'Jamie', 'Patel', 50, '128 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest028@example.com', '555-010-0028', 28),
(29, 'Drew', 'Smith', 51, '129 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest029@example.com', '555-010-0029', 29),
(30, 'Sam', 'Lopez', 52, '130 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest030@example.com', '555-010-0030', 30),
(31, 'Robin', 'Wang', 53, '131 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest031@example.com', '555-010-0031', 1),
(32, 'Cameron', 'Singh', 54, '132 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest032@example.com', '555-010-0032', 2),
(33, 'Sydney', 'White', 55, '133 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest033@example.com', '555-010-0033', 3),
(34, 'Charlie', 'Young', 56, '134 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest034@example.com', '555-010-0034', 4),
(35, 'Parker', 'Chen', 57, '135 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest035@example.com', '555-010-0035', 5),
(36, 'Skyler', 'Brown', 22, '136 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest036@example.com', '555-010-0036', 6),
(37, 'Noah', 'Nguyen', 23, '137 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest037@example.com', '555-010-0037', 7),
(38, 'Mia', 'Clark', 24, '138 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest038@example.com', '555-010-0038', 8),
(39, 'Liam', 'Johnson', 25, '139 Harbor Street, Miami, FL', 'Female', 'USA', 'care.guest039@example.com', '555-010-0039', 9),
(40, 'Emma', 'Moore', 26, '140 Harbor Street, Miami, FL', 'Male', 'USA', 'care.guest040@example.com', '555-010-0040', 10);

-- rsy_booking: 30 rows

INSERT INTO rsy_booking (booking_id, booking_date, group_id, room_id, trip_id) VALUES

(1, '2026-12-02', 1, 1, 1),
(2, '2026-12-03', 2, 4, 2),
(3, '2026-12-04', 3, 7, 3),
(4, '2026-12-05', 4, 10, 4),
(5, '2026-12-06', 5, 13, 5),
(6, '2026-12-07', 6, 16, 6),
(7, '2026-12-08', 7, 19, 7),
(8, '2026-12-09', 8, 22, 8),
(9, '2026-12-10', 9, 25, 9),
(10, '2026-12-11', 10, 28, 10),
(11, '2026-12-12', 11, 1, 11),
(12, '2026-12-13', 12, 4, 12),
(13, '2026-12-14', 13, 7, 13),
(14, '2026-12-15', 14, 10, 14),
(15, '2026-12-16', 15, 13, 15),
(16, '2026-12-17', 16, 16, 16),
(17, '2026-12-18', 17, 19, 17),
(18, '2026-12-19', 18, 22, 18),
(19, '2026-12-20', 19, 25, 19),
(20, '2026-12-21', 20, 28, 20),
(21, '2026-12-22', 21, 2, 1),
(22, '2026-12-23', 22, 5, 2),
(23, '2026-12-24', 23, 8, 3),
(24, '2026-12-25', 24, 11, 4),
(25, '2026-12-26', 25, 14, 5),
(26, '2026-12-27', 26, 17, 6),
(27, '2026-12-28', 27, 20, 7),
(28, '2026-12-29', 28, 23, 8),
(29, '2026-12-30', 29, 26, 9),
(30, '2026-12-31', 30, 29, 10);

-- rsy_payment: 30 rows

INSERT INTO rsy_payment (payment_id, payment_date, payment_amount, payment_method, group_id) VALUES

(1, '2026-12-03', 535, 'Debit Card', 1),
(2, '2026-12-04', 570, 'Bank Transfer', 2),
(3, '2026-12-05', 605, 'Credit Card', 3),
(4, '2026-12-06', 640, 'Debit Card', 4),
(5, '2026-12-07', 675, 'Bank Transfer', 5),
(6, '2026-12-08', 710, 'Credit Card', 6),
(7, '2026-12-09', 745, 'Debit Card', 7),
(8, '2026-12-10', 780, 'Bank Transfer', 8),
(9, '2026-12-11', 815, 'Credit Card', 9),
(10, '2026-12-12', 850, 'Debit Card', 10),
(11, '2026-12-13', 885, 'Bank Transfer', 11),
(12, '2026-12-14', 920, 'Credit Card', 12),
(13, '2026-12-15', 955, 'Debit Card', 13),
(14, '2026-12-16', 990, 'Bank Transfer', 14),
(15, '2026-12-17', 1025, 'Credit Card', 15),
(16, '2026-12-18', 1060, 'Debit Card', 16),
(17, '2026-12-19', 1095, 'Bank Transfer', 17),
(18, '2026-12-20', 1130, 'Credit Card', 18),
(19, '2026-12-21', 1165, 'Debit Card', 19),
(20, '2026-12-22', 1200, 'Bank Transfer', 20),
(21, '2026-12-23', 1235, 'Credit Card', 21),
(22, '2026-12-24', 1270, 'Debit Card', 22),
(23, '2026-12-25', 1305, 'Bank Transfer', 23),
(24, '2026-12-26', 1340, 'Credit Card', 24),
(25, '2026-12-27', 1375, 'Debit Card', 25),
(26, '2026-12-28', 1410, 'Bank Transfer', 26),
(27, '2026-12-29', 1445, 'Credit Card', 27),
(28, '2026-12-30', 1480, 'Debit Card', 28),
(29, '2026-12-31', 1515, 'Bank Transfer', 29),
(30, '2027-01-01', 1550, 'Credit Card', 30);

-- rsy_package_purchase: 30 rows

INSERT INTO rsy_package_purchase (purchase_id, purchase_date, total_amount, package_id, passenger_id, trip_id) VALUES

(1, '2026-12-03', 240, 1, 1, 1),
(2, '2026-12-04', 560, 2, 2, 2),
(3, '2026-12-05', 150, 3, 3, 3),
(4, '2026-12-06', 250, 4, 4, 4),
(5, '2026-12-07', 360, 5, 5, 5),
(6, '2026-12-08', 280, 1, 6, 6),
(7, '2026-12-09', 640, 2, 7, 7),
(8, '2026-12-10', 150, 3, 8, 8),
(9, '2026-12-11', 250, 4, 9, 9),
(10, '2026-12-12', 420, 5, 10, 10),
(11, '2026-12-13', 320, 1, 11, 11),
(12, '2026-12-14', 400, 2, 12, 12),
(13, '2026-12-15', 150, 3, 13, 13),
(14, '2026-12-16', 250, 4, 14, 14),
(15, '2026-12-17', 480, 5, 15, 15),
(16, '2026-12-18', 200, 1, 16, 16),
(17, '2026-12-19', 480, 2, 17, 17),
(18, '2026-12-20', 150, 3, 18, 18),
(19, '2026-12-21', 250, 4, 19, 19),
(20, '2026-12-22', 300, 5, 20, 20),
(21, '2026-12-23', 240, 1, 21, 1),
(22, '2026-12-24', 560, 2, 22, 2),
(23, '2026-12-25', 150, 3, 23, 3),
(24, '2026-12-26', 250, 4, 24, 4),
(25, '2026-12-27', 360, 5, 25, 5),
(26, '2026-12-28', 280, 1, 26, 6),
(27, '2026-12-29', 640, 2, 27, 7),
(28, '2026-12-30', 150, 3, 28, 8),
(29, '2026-12-31', 250, 4, 29, 9),
(30, '2027-01-01', 420, 5, 30, 10);

-- rsy_trip_room_rate: 30 rows

INSERT INTO rsy_trip_room_rate (rate_id, nightly_price, trip_id, room_id) VALUES

(1, 150, 1, 1),
(2, 175, 2, 4),
(3, 200, 3, 7),
(4, 225, 4, 10),
(5, 250, 5, 13),
(6, 275, 6, 16),
(7, 125, 7, 19),
(8, 150, 8, 22),
(9, 175, 9, 25),
(10, 200, 10, 28),
(11, 225, 11, 1),
(12, 250, 12, 4),
(13, 275, 13, 7),
(14, 125, 14, 10),
(15, 150, 15, 13),
(16, 175, 16, 16),
(17, 200, 17, 19),
(18, 225, 18, 22),
(19, 250, 19, 25),
(20, 275, 20, 28),
(21, 125, 1, 2),
(22, 150, 2, 5),
(23, 175, 3, 8),
(24, 200, 4, 11),
(25, 225, 5, 14),
(26, 250, 6, 17),
(27, 275, 7, 20),
(28, 125, 8, 23),
(29, 150, 9, 26),
(30, 175, 10, 29);

-- rsy_trip_stop: 30 rows

INSERT INTO rsy_trip_stop (stop_id, stop_sequence, arrival_datetime, departure_datetime, trip_id, port_id) VALUES

(1, 1, '2027-01-06 03:00:00', '2027-01-06 11:00:00', 1, 6),
(2, 1, '2027-01-15 03:00:00', '2027-01-15 11:00:00', 2, 7),
(3, 1, '2027-01-24 03:00:00', '2027-01-24 11:00:00', 3, 8),
(4, 1, '2027-02-02 03:00:00', '2027-02-02 11:00:00', 4, 9),
(5, 1, '2027-02-11 03:00:00', '2027-02-11 11:00:00', 5, 10),
(6, 1, '2027-02-20 03:00:00', '2027-02-20 11:00:00', 6, 11),
(7, 1, '2027-03-01 03:00:00', '2027-03-01 11:00:00', 7, 12),
(8, 1, '2027-03-10 03:00:00', '2027-03-10 11:00:00', 8, 13),
(9, 1, '2027-03-19 03:00:00', '2027-03-19 11:00:00', 9, 14),
(10, 1, '2027-03-28 03:00:00', '2027-03-28 11:00:00', 10, 15),
(11, 1, '2027-04-06 03:00:00', '2027-04-06 11:00:00', 11, 16),
(12, 1, '2027-04-15 03:00:00', '2027-04-15 11:00:00', 12, 17),
(13, 1, '2027-04-24 03:00:00', '2027-04-24 11:00:00', 13, 18),
(14, 1, '2027-05-03 03:00:00', '2027-05-03 11:00:00', 14, 19),
(15, 1, '2027-05-12 03:00:00', '2027-05-12 11:00:00', 15, 20),
(16, 1, '2027-05-21 03:00:00', '2027-05-21 11:00:00', 16, 21),
(17, 1, '2027-05-30 03:00:00', '2027-05-30 11:00:00', 17, 22),
(18, 1, '2027-06-08 03:00:00', '2027-06-08 11:00:00', 18, 23),
(19, 1, '2027-06-17 03:00:00', '2027-06-17 11:00:00', 19, 24),
(20, 1, '2027-06-26 03:00:00', '2027-06-26 11:00:00', 20, 25),
(21, 2, '2027-01-07 03:00:00', '2027-01-07 11:00:00', 1, 10),
(22, 2, '2027-01-16 03:00:00', '2027-01-16 11:00:00', 2, 11),
(23, 2, '2027-01-25 03:00:00', '2027-01-25 11:00:00', 3, 12),
(24, 2, '2027-02-03 03:00:00', '2027-02-03 11:00:00', 4, 13),
(25, 2, '2027-02-12 03:00:00', '2027-02-12 11:00:00', 5, 14),
(26, 2, '2027-02-21 03:00:00', '2027-02-21 11:00:00', 6, 15),
(27, 2, '2027-03-02 03:00:00', '2027-03-02 11:00:00', 7, 16),
(28, 2, '2027-03-11 03:00:00', '2027-03-11 11:00:00', 8, 17),
(29, 2, '2027-03-20 03:00:00', '2027-03-20 11:00:00', 9, 18),
(30, 2, '2027-03-29 03:00:00', '2027-03-29 11:00:00', 10, 19);

COMMIT;

-- Part C record-count report:

SELECT table_name, table_rows FROM information_schema.tables WHERE table_schema='RSY_CARE';

-- Exact counts (run each statement for screenshots):

SELECT 'rsy_ship' AS table_name, COUNT(*) AS record_count FROM rsy_ship;

SELECT 'rsy_port' AS table_name, COUNT(*) AS record_count FROM rsy_port;

SELECT 'rsy_stateroom_type' AS table_name, COUNT(*) AS record_count FROM rsy_stateroom_type;

SELECT 'rsy_package' AS table_name, COUNT(*) AS record_count FROM rsy_package;

SELECT 'rsy_stateroom' AS table_name, COUNT(*) AS record_count FROM rsy_stateroom;

SELECT 'rsy_restaurant' AS table_name, COUNT(*) AS record_count FROM rsy_restaurant;

SELECT 'rsy_activity' AS table_name, COUNT(*) AS record_count FROM rsy_activity;

SELECT 'rsy_trip' AS table_name, COUNT(*) AS record_count FROM rsy_trip;

SELECT 'rsy_travel_group' AS table_name, COUNT(*) AS record_count FROM rsy_travel_group;

SELECT 'rsy_passenger' AS table_name, COUNT(*) AS record_count FROM rsy_passenger;

SELECT 'rsy_booking' AS table_name, COUNT(*) AS record_count FROM rsy_booking;

SELECT 'rsy_payment' AS table_name, COUNT(*) AS record_count FROM rsy_payment;

SELECT 'rsy_package_purchase' AS table_name, COUNT(*) AS record_count FROM rsy_package_purchase;

SELECT 'rsy_trip_room_rate' AS table_name, COUNT(*) AS record_count FROM rsy_trip_room_rate;

SELECT 'rsy_trip_stop' AS table_name, COUNT(*) AS record_count FROM rsy_trip_stop;
