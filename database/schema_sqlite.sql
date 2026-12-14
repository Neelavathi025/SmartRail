-- SmartRail - Railway Reservation and Management System
-- SQLite 3 Development Fallback Schema
-- Matches the MySQL schema structure for local development when MySQL is unavailable.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'passenger' CHECK (role IN ('passenger', 'admin')),
    age INTEGER DEFAULT NULL,
    gender TEXT DEFAULT NULL CHECK (gender IN ('Male', 'Female', 'Other') OR gender IS NULL),
    id_proof_type TEXT DEFAULT 'Aadhaar',
    id_proof_number TEXT DEFAULT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS stations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    platforms INTEGER NOT NULL DEFAULT 4,
    zone TEXT NOT NULL DEFAULT 'NR',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS trains (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    train_number TEXT NOT NULL UNIQUE,
    train_name TEXT NOT NULL,
    train_type TEXT NOT NULL DEFAULT 'Express' CHECK (train_type IN ('Rajdhani', 'Shatabdi', 'Vande Bharat', 'Superfast', 'Express', 'Mail')),
    source_station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE RESTRICT,
    destination_station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE RESTRICT,
    total_distance_km INTEGER NOT NULL DEFAULT 0,
    running_days TEXT NOT NULL DEFAULT 'Daily',
    status TEXT NOT NULL DEFAULT 'Active' CHECK (status IN ('Active', 'Inactive', 'Maintenance')),
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS routes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    train_id INTEGER NOT NULL REFERENCES trains(id) ON DELETE CASCADE,
    station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE RESTRICT,
    stop_order INTEGER NOT NULL,
    arrival_time TEXT DEFAULT NULL,
    departure_time TEXT DEFAULT NULL,
    day_number INTEGER NOT NULL DEFAULT 1,
    distance_from_source_km INTEGER NOT NULL DEFAULT 0,
    halt_minutes INTEGER NOT NULL DEFAULT 0,
    UNIQUE (train_id, stop_order),
    UNIQUE (train_id, station_id)
);

CREATE TABLE IF NOT EXISTS schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    train_id INTEGER NOT NULL REFERENCES trains(id) ON DELETE CASCADE,
    journey_date TEXT NOT NULL,
    departure_datetime TEXT NOT NULL,
    arrival_datetime TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'Scheduled' CHECK (status IN ('Scheduled', 'Running', 'Delayed', 'Completed', 'Cancelled')),
    delay_minutes INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (train_id, journey_date)
);

CREATE TABLE IF NOT EXISTS coaches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    train_id INTEGER NOT NULL REFERENCES trains(id) ON DELETE CASCADE,
    coach_code TEXT NOT NULL,
    travel_class TEXT NOT NULL CHECK (travel_class IN ('1A', '2A', '3A', 'SL', 'CC', 'EC')),
    total_seats INTEGER NOT NULL,
    fare_per_km REAL NOT NULL DEFAULT 1.50,
    base_fare REAL NOT NULL DEFAULT 250.00,
    UNIQUE (train_id, coach_code)
);

CREATE TABLE IF NOT EXISTS seats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    coach_id INTEGER NOT NULL REFERENCES coaches(id) ON DELETE CASCADE,
    seat_number INTEGER NOT NULL,
    berth_type TEXT NOT NULL CHECK (berth_type IN ('LB', 'MB', 'UB', 'SL', 'SU', 'WS', 'MS', 'AS')),
    UNIQUE (coach_id, seat_number)
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pnr_number TEXT NOT NULL UNIQUE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    schedule_id INTEGER NOT NULL REFERENCES schedules(id) ON DELETE RESTRICT,
    source_station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE RESTRICT,
    destination_station_id INTEGER NOT NULL REFERENCES stations(id) ON DELETE RESTRICT,
    travel_class TEXT NOT NULL CHECK (travel_class IN ('1A', '2A', '3A', 'SL', 'CC', 'EC')),
    booking_status TEXT NOT NULL DEFAULT 'Confirmed' CHECK (booking_status IN ('Confirmed', 'Cancelled', 'Completed')),
    total_fare REAL NOT NULL,
    convenience_fee REAL NOT NULL DEFAULT 20.00,
    final_amount REAL NOT NULL,
    contact_email TEXT NOT NULL,
    contact_phone TEXT NOT NULL,
    booked_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS passengers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    age INTEGER NOT NULL,
    gender TEXT NOT NULL CHECK (gender IN ('Male', 'Female', 'Other')),
    berth_preference TEXT NOT NULL DEFAULT 'No Preference',
    seat_id INTEGER DEFAULT NULL REFERENCES seats(id) ON DELETE SET NULL,
    coach_code TEXT DEFAULT NULL,
    seat_number INTEGER DEFAULT NULL,
    berth_type TEXT DEFAULT NULL,
    passenger_status TEXT NOT NULL DEFAULT 'Confirmed' CHECK (passenger_status IN ('Confirmed', 'Cancelled')),
    fare REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    transaction_ref TEXT NOT NULL UNIQUE,
    payment_method TEXT NOT NULL DEFAULT 'UPI' CHECK (payment_method IN ('UPI', 'NetBanking', 'Debit Card (Demo)', 'Wallet')),
    amount REAL NOT NULL,
    payment_status TEXT NOT NULL DEFAULT 'Success' CHECK (payment_status IN ('Success', 'Failed', 'Refunded')),
    paid_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS cancellations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id) ON DELETE CASCADE,
    cancelled_by_user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    reason TEXT NOT NULL DEFAULT 'Personal reasons',
    cancellation_charge REAL NOT NULL DEFAULT 0.00,
    refund_amount REAL NOT NULL DEFAULT 0.00,
    refund_status TEXT NOT NULL DEFAULT 'Processed' CHECK (refund_status IN ('Processed', 'Pending')),
    refund_ref TEXT NOT NULL UNIQUE,
    cancelled_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_routes_station ON routes(station_id, train_id);
CREATE INDEX IF NOT EXISTS idx_schedules_date ON schedules(journey_date, status);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings(user_id, booked_at);
CREATE INDEX IF NOT EXISTS idx_bookings_schedule ON bookings(schedule_id, booking_status);
CREATE INDEX IF NOT EXISTS idx_passengers_seat ON passengers(seat_id, passenger_status);
