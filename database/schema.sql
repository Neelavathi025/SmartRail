-- SmartRail - Railway Reservation and Management System
-- MySQL 8.0 Relational Database Schema
-- Demonstration academic project (not connected to official IRCTC)

CREATE DATABASE IF NOT EXISTS smartrail_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE smartrail_db;

-- 1. Users (Passengers & Administrators)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    phone VARCHAR(20) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('passenger', 'admin') NOT NULL DEFAULT 'passenger',
    age INT DEFAULT NULL,
    gender ENUM('Male', 'Female', 'Other') DEFAULT NULL,
    id_proof_type VARCHAR(50) DEFAULT 'Aadhaar',
    id_proof_number VARCHAR(50) DEFAULT NULL,
    is_active TINYINT(1) NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Stations
CREATE TABLE IF NOT EXISTS stations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(10) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    city VARCHAR(100) NOT NULL,
    state VARCHAR(100) NOT NULL,
    platforms INT NOT NULL DEFAULT 4,
    zone VARCHAR(20) NOT NULL DEFAULT 'NR',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 3. Trains
CREATE TABLE IF NOT EXISTS trains (
    id INT AUTO_INCREMENT PRIMARY KEY,
    train_number VARCHAR(10) NOT NULL UNIQUE,
    train_name VARCHAR(150) NOT NULL,
    train_type ENUM('Rajdhani', 'Shatabdi', 'Vande Bharat', 'Superfast', 'Express', 'Mail') NOT NULL DEFAULT 'Express',
    source_station_id INT NOT NULL,
    destination_station_id INT NOT NULL,
    total_distance_km INT NOT NULL DEFAULT 0,
    running_days VARCHAR(50) NOT NULL DEFAULT 'Daily',
    status ENUM('Active', 'Inactive', 'Maintenance') NOT NULL DEFAULT 'Active',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_train_source FOREIGN KEY (source_station_id) REFERENCES stations(id) ON DELETE RESTRICT,
    CONSTRAINT fk_train_dest FOREIGN KEY (destination_station_id) REFERENCES stations(id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 4. Routes (Ordered stops per train)
CREATE TABLE IF NOT EXISTS routes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    train_id INT NOT NULL,
    station_id INT NOT NULL,
    stop_order INT NOT NULL,
    arrival_time TIME DEFAULT NULL,
    departure_time TIME DEFAULT NULL,
    day_number INT NOT NULL DEFAULT 1,
    distance_from_source_km INT NOT NULL DEFAULT 0,
    halt_minutes INT NOT NULL DEFAULT 0,
    CONSTRAINT fk_route_train FOREIGN KEY (train_id) REFERENCES trains(id) ON DELETE CASCADE,
    CONSTRAINT fk_route_station FOREIGN KEY (station_id) REFERENCES stations(id) ON DELETE RESTRICT,
    CONSTRAINT uq_route_stop UNIQUE (train_id, stop_order),
    CONSTRAINT uq_route_station UNIQUE (train_id, station_id)
) ENGINE=InnoDB;

-- 5. Schedules (Train runs by journey date)
CREATE TABLE IF NOT EXISTS schedules (
    id INT AUTO_INCREMENT PRIMARY KEY,
    train_id INT NOT NULL,
    journey_date DATE NOT NULL,
    departure_datetime DATETIME NOT NULL,
    arrival_datetime DATETIME NOT NULL,
    status ENUM('Scheduled', 'Running', 'Delayed', 'Completed', 'Cancelled') NOT NULL DEFAULT 'Scheduled',
    delay_minutes INT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_schedule_train FOREIGN KEY (train_id) REFERENCES trains(id) ON DELETE CASCADE,
    CONSTRAINT uq_train_date UNIQUE (train_id, journey_date)
) ENGINE=InnoDB;

-- 6. Coaches
CREATE TABLE IF NOT EXISTS coaches (
    id INT AUTO_INCREMENT PRIMARY KEY,
    train_id INT NOT NULL,
    coach_code VARCHAR(10) NOT NULL,
    travel_class ENUM('1A', '2A', '3A', 'SL', 'CC', 'EC') NOT NULL,
    total_seats INT NOT NULL,
    fare_per_km DECIMAL(6, 2) NOT NULL DEFAULT 1.50,
    base_fare DECIMAL(8, 2) NOT NULL DEFAULT 250.00,
    CONSTRAINT fk_coach_train FOREIGN KEY (train_id) REFERENCES trains(id) ON DELETE CASCADE,
    CONSTRAINT uq_train_coach UNIQUE (train_id, coach_code)
) ENGINE=InnoDB;

-- 7. Seats
CREATE TABLE IF NOT EXISTS seats (
    id INT AUTO_INCREMENT PRIMARY KEY,
    coach_id INT NOT NULL,
    seat_number INT NOT NULL,
    berth_type ENUM('LB', 'MB', 'UB', 'SL', 'SU', 'WS', 'MS', 'AS') NOT NULL,
    CONSTRAINT fk_seat_coach FOREIGN KEY (coach_id) REFERENCES coaches(id) ON DELETE CASCADE,
    CONSTRAINT uq_coach_seat UNIQUE (coach_id, seat_number)
) ENGINE=InnoDB;

-- 8. Bookings
CREATE TABLE IF NOT EXISTS bookings (
    id INT AUTO_INCREMENT PRIMARY KEY,
    pnr_number VARCHAR(12) NOT NULL UNIQUE,
    user_id INT NOT NULL,
    schedule_id INT NOT NULL,
    source_station_id INT NOT NULL,
    destination_station_id INT NOT NULL,
    travel_class ENUM('1A', '2A', '3A', 'SL', 'CC', 'EC') NOT NULL,
    booking_status ENUM('Confirmed', 'Cancelled', 'Completed') NOT NULL DEFAULT 'Confirmed',
    total_fare DECIMAL(10, 2) NOT NULL,
    convenience_fee DECIMAL(8, 2) NOT NULL DEFAULT 20.00,
    final_amount DECIMAL(10, 2) NOT NULL,
    contact_email VARCHAR(150) NOT NULL,
    contact_phone VARCHAR(20) NOT NULL,
    booked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_booking_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT,
    CONSTRAINT fk_booking_schedule FOREIGN KEY (schedule_id) REFERENCES schedules(id) ON DELETE RESTRICT,
    CONSTRAINT fk_booking_src FOREIGN KEY (source_station_id) REFERENCES stations(id) ON DELETE RESTRICT,
    CONSTRAINT fk_booking_dest FOREIGN KEY (destination_station_id) REFERENCES stations(id) ON DELETE RESTRICT
) ENGINE=InnoDB;

-- 9. Passengers (Per-passenger ticket & seat allocation)
CREATE TABLE IF NOT EXISTS passengers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    full_name VARCHAR(120) NOT NULL,
    age INT NOT NULL,
    gender ENUM('Male', 'Female', 'Other') NOT NULL,
    berth_preference VARCHAR(20) NOT NULL DEFAULT 'No Preference',
    seat_id INT DEFAULT NULL,
    coach_code VARCHAR(10) DEFAULT NULL,
    seat_number INT DEFAULT NULL,
    berth_type VARCHAR(10) DEFAULT NULL,
    passenger_status ENUM('Confirmed', 'Cancelled') NOT NULL DEFAULT 'Confirmed',
    fare DECIMAL(10, 2) NOT NULL,
    CONSTRAINT fk_passenger_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
    CONSTRAINT fk_passenger_seat FOREIGN KEY (seat_id) REFERENCES seats(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 10. Payments (Simulated payment transactions)
CREATE TABLE IF NOT EXISTS payments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    transaction_ref VARCHAR(40) NOT NULL UNIQUE,
    payment_method ENUM('UPI', 'NetBanking', 'Debit Card (Demo)', 'Wallet') NOT NULL DEFAULT 'UPI',
    amount DECIMAL(10, 2) NOT NULL,
    payment_status ENUM('Success', 'Failed', 'Refunded') NOT NULL DEFAULT 'Success',
    paid_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payment_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 11. Cancellations
CREATE TABLE IF NOT EXISTS cancellations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL UNIQUE,
    cancelled_by_user_id INT NOT NULL,
    reason VARCHAR(255) NOT NULL DEFAULT 'Personal reasons',
    cancellation_charge DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    refund_amount DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    refund_status ENUM('Processed', 'Pending') NOT NULL DEFAULT 'Processed',
    refund_ref VARCHAR(40) NOT NULL UNIQUE,
    cancelled_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_cancel_booking FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
    CONSTRAINT fk_cancel_user FOREIGN KEY (cancelled_by_user_id) REFERENCES users(id) ON DELETE RESTRICT
) ENGINE=InnoDB;

CREATE INDEX idx_routes_station ON routes(station_id, train_id);
CREATE INDEX idx_schedules_date ON schedules(journey_date, status);
CREATE INDEX idx_bookings_user ON bookings(user_id, booked_at);
CREATE INDEX idx_bookings_schedule ON bookings(schedule_id, booking_status);
CREATE INDEX idx_passengers_seat ON passengers(seat_id, passenger_status);
