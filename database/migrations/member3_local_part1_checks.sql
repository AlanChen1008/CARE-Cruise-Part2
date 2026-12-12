-- Local clean-fixture setup only. The shared CHECK deployment belongs to Member 2.
-- Normalize the sample representations before restoring the 13 submitted CHECKs.
START TRANSACTION;
UPDATE rsy_stateroom SET room_location = 'PORT' WHERE UPPER(TRIM(room_location)) = 'PORT SIDE';
UPDATE rsy_restaurant SET close_time = '00:00' WHERE open_time = '00:00' AND close_time = '24:00';
COMMIT;

-- Type 1: Numeric non-negative / positive value comparisons.
-- Parking spots cannot be negative (zero is possible).
ALTER TABLE rsy_port
  ADD CONSTRAINT RSY_PORT_PARKING_CK
  CHECK (PARKING_SPOTS >= 0);

-- A recorded payment transaction must have a positive amount.
ALTER TABLE rsy_payment
  ADD CONSTRAINT RSY_PAYMENT_AMOUNT_CK
  CHECK (PAYMENT_AMOUNT > 0);

-- Nightly room prices must be positive.
ALTER TABLE rsy_trip_room_rate
  ADD CONSTRAINT RSY_RATE_PRICE_CK
  CHECK (NIGHTLY_PRICE > 0);

-- Type 2: Bounded numerical interval (assumed plausible human age range).
ALTER TABLE rsy_passenger
  ADD CONSTRAINT RSY_PASSENGER_AGE_CK
  CHECK (AGE BETWEEN 0 AND 125);

-- Type 3: Enumeration / allowed categorical values.
-- Four ship locations defined by the business case / team assumptions.
ALTER TABLE rsy_stateroom
  ADD CONSTRAINT RSY_ROOM_LOCATION_CK
  CHECK (ROOM_LOCATION IN ('FORWARD', 'AFT', 'PORT', 'STARBOARD'));

-- Packages are billed either per passenger per night or per passenger per trip.
ALTER TABLE rsy_package
  ADD CONSTRAINT RSY_PACKAGE_CHARGE_CK
  CHECK (CHARGE_TYPE IN ('PER_NIGHT', 'PER_TRIP'));

-- Single, predefined meal-service category; NULL remains permitted by the model.
ALTER TABLE rsy_restaurant
  ADD CONSTRAINT RSY_RESTAURANT_MEAL_CK
  CHECK (MEAL_TYPE IS NULL OR MEAL_TYPE IN ('BLD', 'LD', 'D', 'OTHER'));

-- Type 4: Comparison between date/time columns on the same row.
ALTER TABLE rsy_trip
  ADD CONSTRAINT RSY_TRIP_DATES_CK
  CHECK (END_DATETIME > START_DATETIME);

ALTER TABLE rsy_trip_stop
  ADD CONSTRAINT RSY_STOP_DATES_CK
  CHECK (DEPARTURE_DATETIME > ARRIVAL_DATETIME);

-- Type 5: Regular-expression validation of 24-hour HH:MM text fields.
-- 24-hour facilities can use OPEN_TIME = '00:00', CLOSE_TIME = '00:00'.
ALTER TABLE rsy_restaurant
  ADD CONSTRAINT RSY_RESTAURANT_OPEN_CK
  CHECK (OPEN_TIME REGEXP '^(0[0-9]|1[0-9]|2[0-3]):[0-5][0-9]$');

ALTER TABLE rsy_restaurant
  ADD CONSTRAINT RSY_RESTAURANT_CLOSE_CK
  CHECK (CLOSE_TIME REGEXP '^(0[0-9]|1[0-9]|2[0-3]):[0-5][0-9]$');

-- Type 6: Conditional business rule, implemented with OR / AND.
-- The 'Unlimited Bar' package requires MINIMUM_AGE >= 21 and PER_NIGHT billing.
-- The precise package name must be used consistently by the sample-data team.
ALTER TABLE rsy_package
  ADD CONSTRAINT RSY_PACKAGE_BAR_AGE_CK
  CHECK (
    UPPER(TRIM(PACKAGE_NAME)) <> 'UNLIMITED BAR'
    OR (
      MINIMUM_AGE IS NOT NULL
      AND MINIMUM_AGE >= 21
      AND CHARGE_TYPE = 'PER_NIGHT'
    )
  );

-- Additional cross-column business rule: restaurant operating hours.
-- The listed restaurants and bars have same-day opening/closing hours.
-- A 24-hour facility is represented by OPEN_TIME = CLOSE_TIME = '00:00'.
-- Since the existing REGEXP checks require HH:MM, text comparisons follow clock order.
ALTER TABLE rsy_restaurant
  ADD CONSTRAINT RSY_RESTAURANT_HOURS_CK
  CHECK (
    (OPEN_TIME = '00:00' AND CLOSE_TIME = '00:00')
    OR OPEN_TIME < CLOSE_TIME
  );
