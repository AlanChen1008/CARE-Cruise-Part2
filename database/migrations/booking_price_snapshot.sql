-- =====================================================
-- CARE Cruise Management System
-- Booking Price Snapshot Migration
-- =====================================================

USE RSY_CARE;

ALTER TABLE rsy_booking
ADD COLUMN confirmed_nightly_price DECIMAL(10,2) NULL,
ADD COLUMN confirmed_total_nights INT NULL,
ADD COLUMN confirmed_paying_passengers INT NULL,
ADD COLUMN confirmed_total_amount DECIMAL(12,2) NULL;

-- Legacy bookings retain NULL price snapshots because
-- their original confirmed prices are unavailable.
-- All new bookings must save confirmed price snapshots.
-- Existing payment and package records remain unchanged.

DESCRIBE rsy_booking;
