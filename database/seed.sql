-- SmartRail - MySQL Sample Seed Data (Realistic Indian Railways Demo Data)
-- Note: Academic demonstration dataset. Not connected to official IRCTC.

USE smartrail_db;

-- 1. Demo Users (passwords upgraded to Werkzeug pbkdf2/scrypt hashes automatically on app startup)
-- Demo Passenger: passenger@smartrail.in / Pass@1234
-- Demo Passenger 2: aarav@smartrail.in / Pass@1234
-- Demo Admin: admin@smartrail.in / Admin@1234
INSERT IGNORE INTO users (full_name, email, phone, password_hash, role, age, gender, id_proof_type, id_proof_number) VALUES
('Priya Sharma', 'passenger@smartrail.in', '9876543210', 'SEED_HASH:Pass@1234', 'passenger', 27, 'Female', 'Aadhaar', 'XXXX-XXXX-4821'),
('Aarav Mehta', 'aarav@smartrail.in', '9820112233', 'SEED_HASH:Pass@1234', 'passenger', 31, 'Male', 'PAN', 'ABCDE1234F'),
('Rajesh Kumar (Admin)', 'admin@smartrail.in', '9900112233', 'SEED_HASH:Admin@1234', 'admin', 38, 'Male', 'Official ID', 'SR-ADM-001');

-- 2. Stations (14 Major Indian Railway Stations)
INSERT IGNORE INTO stations (code, name, city, state, platforms, zone) VALUES
('NDLS', 'New Delhi Railway Station', 'New Delhi', 'Delhi', 16, 'NR'),
('MMCT', 'Mumbai Central', 'Mumbai', 'Maharashtra', 9, 'WR'),
('CSMT', 'Chhatrapati Shivaji Maharaj Terminus', 'Mumbai', 'Maharashtra', 18, 'CR'),
('HWH', 'Howrah Junction', 'Kolkata', 'West Bengal', 23, 'ER'),
('SBC', 'KSR Bengaluru City Junction', 'Bengaluru', 'Karnataka', 10, 'SWR'),
('MAS', 'MGR Chennai Central', 'Chennai', 'Tamil Nadu', 12, 'SR'),
('PUNE', 'Pune Junction', 'Pune', 'Maharashtra', 6, 'CR'),
('ADI', 'Ahmedabad Junction', 'Ahmedabad', 'Gujarat', 12, 'WR'),
('JP', 'Jaipur Junction', 'Jaipur', 'Rajasthan', 7, 'NWR'),
('LKO', 'Lucknow Charbagh NR', 'Lucknow', 'Uttar Pradesh', 9, 'NR'),
('BPL', 'Bhopal Junction', 'Bhopal', 'Madhya Pradesh', 6, 'WCR'),
('CNB', 'Kanpur Central', 'Kanpur', 'Uttar Pradesh', 10, 'NCR'),
('KOTA', 'Kota Junction', 'Kota', 'Rajasthan', 4, 'WCR'),
('ST', 'Surat Railway Station', 'Surat', 'Gujarat', 4, 'WR');

-- 3. Trains (10 Iconic Indian Trains)
INSERT IGNORE INTO trains (train_number, train_name, train_type, source_station_id, destination_station_id, total_distance_km, running_days, status) VALUES
('12952', 'Mumbai Rajdhani Express', 'Rajdhani', (SELECT id FROM stations WHERE code='NDLS'), (SELECT id FROM stations WHERE code='MMCT'), 1386, 'Daily', 'Active'),
('12951', 'New Delhi Rajdhani Express', 'Rajdhani', (SELECT id FROM stations WHERE code='MMCT'), (SELECT id FROM stations WHERE code='NDLS'), 1386, 'Daily', 'Active'),
('12302', 'Howrah Rajdhani Express', 'Rajdhani', (SELECT id FROM stations WHERE code='NDLS'), (SELECT id FROM stations WHERE code='HWH'), 1450, 'Daily', 'Active'),
('12002', 'Bhopal Shatabdi Express', 'Shatabdi', (SELECT id FROM stations WHERE code='NDLS'), (SELECT id FROM stations WHERE code='BPL'), 701, 'Daily', 'Active'),
('12628', 'Karnataka Express', 'Superfast', (SELECT id FROM stations WHERE code='NDLS'), (SELECT id FROM stations WHERE code='SBC'), 2400, 'Daily', 'Active'),
('12124', 'Deccan Queen Express', 'Superfast', (SELECT id FROM stations WHERE code='PUNE'), (SELECT id FROM stations WHERE code='CSMT'), 192, 'Daily', 'Active'),
('12657', 'Bengaluru Mail', 'Mail', (SELECT id FROM stations WHERE code='MAS'), (SELECT id FROM stations WHERE code='SBC'), 362, 'Daily', 'Active'),
('20901', 'Mumbai - Ahmedabad Vande Bharat', 'Vande Bharat', (SELECT id FROM stations WHERE code='MMCT'), (SELECT id FROM stations WHERE code='ADI'), 492, 'Mon-Sat', 'Active'),
('12958', 'Swarna Jayanti Rajdhani Express', 'Rajdhani', (SELECT id FROM stations WHERE code='ADI'), (SELECT id FROM stations WHERE code='NDLS'), 934, 'Daily', 'Active'),
('12230', 'Lucknow Mail', 'Mail', (SELECT id FROM stations WHERE code='NDLS'), (SELECT id FROM stations WHERE code='LKO'), 512, 'Daily', 'Active');

-- 4. Routes (Intermediate Stops)
-- 12952: NDLS -> KOTA -> ST -> MMCT
INSERT IGNORE INTO routes (train_id, station_id, stop_order, arrival_time, departure_time, day_number, distance_from_source_km, halt_minutes) VALUES
((SELECT id FROM trains WHERE train_number='12952'), (SELECT id FROM stations WHERE code='NDLS'), 1, NULL, '16:55:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='12952'), (SELECT id FROM stations WHERE code='KOTA'), 2, '21:30:00', '21:35:00', 1, 465, 5),
((SELECT id FROM trains WHERE train_number='12952'), (SELECT id FROM stations WHERE code='ST'), 3, '05:00:00', '05:05:00', 2, 1123, 5),
((SELECT id FROM trains WHERE train_number='12952'), (SELECT id FROM stations WHERE code='MMCT'), 4, '08:35:00', NULL, 2, 1386, 0),

-- 12951: MMCT -> ST -> KOTA -> NDLS
((SELECT id FROM trains WHERE train_number='12951'), (SELECT id FROM stations WHERE code='MMCT'), 1, NULL, '17:00:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='12951'), (SELECT id FROM stations WHERE code='ST'), 2, '19:45:00', '19:50:00', 1, 263, 5),
((SELECT id FROM trains WHERE train_number='12951'), (SELECT id FROM stations WHERE code='KOTA'), 3, '03:20:00', '03:25:00', 2, 921, 5),
((SELECT id FROM trains WHERE train_number='12951'), (SELECT id FROM stations WHERE code='NDLS'), 4, '08:32:00', NULL, 2, 1386, 0),

-- 12302: NDLS -> CNB -> HWH
((SELECT id FROM trains WHERE train_number='12302'), (SELECT id FROM stations WHERE code='NDLS'), 1, NULL, '16:50:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='12302'), (SELECT id FROM stations WHERE code='CNB'), 2, '21:30:00', '21:35:00', 1, 440, 5),
((SELECT id FROM trains WHERE train_number='12302'), (SELECT id FROM stations WHERE code='HWH'), 3, '09:55:00', NULL, 2, 1450, 0),

-- 12002: NDLS -> BPL
((SELECT id FROM trains WHERE train_number='12002'), (SELECT id FROM stations WHERE code='NDLS'), 1, NULL, '06:00:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='12002'), (SELECT id FROM stations WHERE code='BPL'), 2, '14:25:00', NULL, 1, 701, 0),

-- 12628: NDLS -> BPL -> PUNE -> SBC
((SELECT id FROM trains WHERE train_number='12628'), (SELECT id FROM stations WHERE code='NDLS'), 1, NULL, '20:20:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='12628'), (SELECT id FROM stations WHERE code='BPL'), 2, '06:25:00', '06:35:00', 2, 701, 10),
((SELECT id FROM trains WHERE train_number='12628'), (SELECT id FROM stations WHERE code='PUNE'), 3, '19:50:00', '20:00:00', 2, 1600, 10),
((SELECT id FROM trains WHERE train_number='12628'), (SELECT id FROM stations WHERE code='SBC'), 4, '12:00:00', NULL, 3, 2400, 0),

-- 12124: PUNE -> CSMT
((SELECT id FROM trains WHERE train_number='12124'), (SELECT id FROM stations WHERE code='PUNE'), 1, NULL, '07:15:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='12124'), (SELECT id FROM stations WHERE code='CSMT'), 2, '10:25:00', NULL, 1, 192, 0),

-- 12657: MAS -> SBC
((SELECT id FROM trains WHERE train_number='12657'), (SELECT id FROM stations WHERE code='MAS'), 1, NULL, '22:50:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='12657'), (SELECT id FROM stations WHERE code='SBC'), 2, '04:35:00', NULL, 2, 362, 0),

-- 20901: MMCT -> ST -> ADI
((SELECT id FROM trains WHERE train_number='20901'), (SELECT id FROM stations WHERE code='MMCT'), 1, NULL, '06:00:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='20901'), (SELECT id FROM stations WHERE code='ST'), 2, '08:50:00', '08:55:00', 1, 263, 5),
((SELECT id FROM trains WHERE train_number='20901'), (SELECT id FROM stations WHERE code='ADI'), 3, '11:25:00', NULL, 1, 492, 0),

-- 12958: ADI -> JP -> NDLS
((SELECT id FROM trains WHERE train_number='12958'), (SELECT id FROM stations WHERE code='ADI'), 1, NULL, '17:45:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='12958'), (SELECT id FROM stations WHERE code='JP'), 2, '02:20:00', '02:30:00', 2, 615, 10),
((SELECT id FROM trains WHERE train_number='12958'), (SELECT id FROM stations WHERE code='NDLS'), 3, '07:30:00', NULL, 2, 934, 0),

-- 12230: NDLS -> CNB -> LKO
((SELECT id FROM trains WHERE train_number='12230'), (SELECT id FROM stations WHERE code='NDLS'), 1, NULL, '22:00:00', 1, 0, 0),
((SELECT id FROM trains WHERE train_number='12230'), (SELECT id FROM stations WHERE code='CNB'), 2, '04:15:00', '04:20:00', 2, 440, 5),
((SELECT id FROM trains WHERE train_number='12230'), (SELECT id FROM stations WHERE code='LKO'), 3, '06:45:00', NULL, 2, 512, 0);

-- 5. Coaches per Train
INSERT IGNORE INTO coaches (train_id, coach_code, travel_class, total_seats, fare_per_km, base_fare) VALUES
-- 12952 Mumbai Rajdhani
((SELECT id FROM trains WHERE train_number='12952'), 'H1', '1A', 18, 3.60, 1200.00),
((SELECT id FROM trains WHERE train_number='12952'), 'A1', '2A', 48, 2.35, 800.00),
((SELECT id FROM trains WHERE train_number='12952'), 'B1', '3A', 64, 1.65, 550.00),
((SELECT id FROM trains WHERE train_number='12952'), 'B2', '3A', 64, 1.65, 550.00),
-- 12951 New Delhi Rajdhani
((SELECT id FROM trains WHERE train_number='12951'), 'H1', '1A', 18, 3.60, 1200.00),
((SELECT id FROM trains WHERE train_number='12951'), 'A1', '2A', 48, 2.35, 800.00),
((SELECT id FROM trains WHERE train_number='12951'), 'B1', '3A', 64, 1.65, 550.00),
-- 12302 Howrah Rajdhani
((SELECT id FROM trains WHERE train_number='12302'), 'H1', '1A', 18, 3.55, 1200.00),
((SELECT id FROM trains WHERE train_number='12302'), 'A1', '2A', 48, 2.30, 780.00),
((SELECT id FROM trains WHERE train_number='12302'), 'B1', '3A', 64, 1.60, 520.00),
-- 12002 Bhopal Shatabdi
((SELECT id FROM trains WHERE train_number='12002'), 'E1', 'EC', 40, 2.95, 950.00),
((SELECT id FROM trains WHERE train_number='12002'), 'C1', 'CC', 72, 1.85, 520.00),
((SELECT id FROM trains WHERE train_number='12002'), 'C2', 'CC', 72, 1.85, 520.00),
-- 12628 Karnataka Express
((SELECT id FROM trains WHERE train_number='12628'), 'A1', '2A', 48, 1.90, 650.00),
((SELECT id FROM trains WHERE train_number='12628'), 'B1', '3A', 64, 1.35, 450.00),
((SELECT id FROM trains WHERE train_number='12628'), 'S1', 'SL', 72, 0.55, 180.00),
((SELECT id FROM trains WHERE train_number='12628'), 'S2', 'SL', 72, 0.55, 180.00),
-- 12124 Deccan Queen
((SELECT id FROM trains WHERE train_number='12124'), 'E1', 'EC', 40, 2.60, 450.00),
((SELECT id FROM trains WHERE train_number='12124'), 'C1', 'CC', 72, 1.50, 240.00),
-- 12657 Bengaluru Mail
((SELECT id FROM trains WHERE train_number='12657'), 'A1', '2A', 48, 1.95, 500.00),
((SELECT id FROM trains WHERE train_number='12657'), 'B1', '3A', 64, 1.40, 350.00),
((SELECT id FROM trains WHERE train_number='12657'), 'S1', 'SL', 72, 0.60, 160.00),
-- 20901 Vande Bharat
((SELECT id FROM trains WHERE train_number='20901'), 'E1', 'EC', 40, 3.10, 850.00),
((SELECT id FROM trains WHERE train_number='20901'), 'C1', 'CC', 72, 1.95, 480.00),
((SELECT id FROM trains WHERE train_number='20901'), 'C2', 'CC', 72, 1.95, 480.00),
-- 12958 Swarna Jayanti Rajdhani
((SELECT id FROM trains WHERE train_number='12958'), 'H1', '1A', 18, 3.50, 1100.00),
((SELECT id FROM trains WHERE train_number='12958'), 'A1', '2A', 48, 2.25, 720.00),
((SELECT id FROM trains WHERE train_number='12958'), 'B1', '3A', 64, 1.60, 500.00),
-- 12230 Lucknow Mail
((SELECT id FROM trains WHERE train_number='12230'), 'A1', '2A', 48, 1.95, 520.00),
((SELECT id FROM trains WHERE train_number='12230'), 'B1', '3A', 64, 1.40, 380.00),
((SELECT id FROM trains WHERE train_number='12230'), 'S1', 'SL', 72, 0.58, 175.00);

-- 6. Schedules (Past completed sample + Today through +7 days)
INSERT IGNORE INTO schedules (train_id, journey_date, departure_datetime, arrival_datetime, status, delay_minutes)
SELECT id, DATE_SUB(CURDATE(), INTERVAL 5 DAY),
       CONCAT(DATE_SUB(CURDATE(), INTERVAL 5 DAY), ' 16:55:00'),
       CONCAT(DATE_SUB(CURDATE(), INTERVAL 4 DAY), ' 08:35:00'),
       'Completed', 0
FROM trains WHERE train_number='12952';

INSERT IGNORE INTO schedules (train_id, journey_date, departure_datetime, arrival_datetime, status, delay_minutes)
SELECT t.id, DATE_ADD(CURDATE(), INTERVAL d.n DAY),
       CONCAT(DATE_ADD(CURDATE(), INTERVAL d.n DAY), ' ', r1.departure_time),
       CONCAT(DATE_ADD(CURDATE(), INTERVAL (d.n + r2.day_number - 1) DAY), ' ', r2.arrival_time),
       'Scheduled', 0
FROM trains t
JOIN routes r1 ON r1.train_id = t.id AND r1.stop_order = 1
JOIN routes r2 ON r2.train_id = t.id AND r2.station_id = t.destination_station_id
CROSS JOIN (SELECT 0 AS n UNION SELECT 1 UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5 UNION SELECT 6 UNION SELECT 7) d;

-- 7. Sample Bookings, Passengers, Payments, and Cancellation
-- Booking 1: Upcoming Confirmed (PNR 8429104512) for Priya Sharma on 12952 (+2 days)
INSERT IGNORE INTO bookings (pnr_number, user_id, schedule_id, source_station_id, destination_station_id, travel_class, booking_status, total_fare, convenience_fee, final_amount, contact_email, contact_phone)
SELECT '8429104512',
       (SELECT id FROM users WHERE email='passenger@smartrail.in'),
       (SELECT id FROM schedules WHERE train_id=(SELECT id FROM trains WHERE train_number='12952') AND journey_date=DATE_ADD(CURDATE(), INTERVAL 2 DAY)),
       (SELECT id FROM stations WHERE code='NDLS'),
       (SELECT id FROM stations WHERE code='MMCT'),
       '3A', 'Confirmed', 4574.00, 20.00, 4594.00, 'passenger@smartrail.in', '9876543210';

INSERT IGNORE INTO passengers (booking_id, full_name, age, gender, berth_preference, coach_code, seat_number, berth_type, passenger_status, fare)
SELECT (SELECT id FROM bookings WHERE pnr_number='8429104512'), 'Priya Sharma', 27, 'Female', 'LB', 'B1', 1, 'LB', 'Confirmed', 2287.00
UNION ALL
SELECT (SELECT id FROM bookings WHERE pnr_number='8429104512'), 'Rohan Sharma', 29, 'Male', 'UB', 'B1', 3, 'UB', 'Confirmed', 2287.00;

INSERT IGNORE INTO payments (booking_id, transaction_ref, payment_method, amount, payment_status)
SELECT (SELECT id FROM bookings WHERE pnr_number='8429104512'), 'TXN-SR-20260001', 'UPI', 4594.00, 'Success';

-- Booking 2: Completed Past Journey (PNR 6190347821) for Priya Sharma on 12952 (-5 days)
INSERT IGNORE INTO bookings (pnr_number, user_id, schedule_id, source_station_id, destination_station_id, travel_class, booking_status, total_fare, convenience_fee, final_amount, contact_email, contact_phone)
SELECT '6190347821',
       (SELECT id FROM users WHERE email='passenger@smartrail.in'),
       (SELECT id FROM schedules WHERE train_id=(SELECT id FROM trains WHERE train_number='12952') AND journey_date=DATE_SUB(CURDATE(), INTERVAL 5 DAY)),
       (SELECT id FROM stations WHERE code='NDLS'),
       (SELECT id FROM stations WHERE code='MMCT'),
       '2A', 'Completed', 3257.00, 20.00, 3277.00, 'passenger@smartrail.in', '9876543210';

INSERT IGNORE INTO passengers (booking_id, full_name, age, gender, berth_preference, coach_code, seat_number, berth_type, passenger_status, fare)
SELECT (SELECT id FROM bookings WHERE pnr_number='6190347821'), 'Priya Sharma', 27, 'Female', 'LB', 'A1', 1, 'LB', 'Confirmed', 3257.00;

INSERT IGNORE INTO payments (booking_id, transaction_ref, payment_method, amount, payment_status)
SELECT (SELECT id FROM bookings WHERE pnr_number='6190347821'), 'TXN-SR-20260002', 'NetBanking', 3277.00, 'Success';

-- Booking 3: Cancelled Booking with Refund (PNR 7351902844) for Aarav Mehta on 12002 (+3 days)
INSERT IGNORE INTO bookings (pnr_number, user_id, schedule_id, source_station_id, destination_station_id, travel_class, booking_status, total_fare, convenience_fee, final_amount, contact_email, contact_phone)
SELECT '7351902844',
       (SELECT id FROM users WHERE email='aarav@smartrail.in'),
       (SELECT id FROM schedules WHERE train_id=(SELECT id FROM trains WHERE train_number='12002') AND journey_date=DATE_ADD(CURDATE(), INTERVAL 3 DAY)),
       (SELECT id FROM stations WHERE code='NDLS'),
       (SELECT id FROM stations WHERE code='BPL'),
       'CC', 'Cancelled', 1362.00, 20.00, 1382.00, 'aarav@smartrail.in', '9820112233';

INSERT IGNORE INTO passengers (booking_id, full_name, age, gender, berth_preference, coach_code, seat_number, berth_type, passenger_status, fare)
SELECT (SELECT id FROM bookings WHERE pnr_number='7351902844'), 'Aarav Mehta', 31, 'Male', 'WS', 'C1', 1, 'WS', 'Cancelled', 1362.00;

INSERT IGNORE INTO payments (booking_id, transaction_ref, payment_method, amount, payment_status)
SELECT (SELECT id FROM bookings WHERE pnr_number='7351902844'), 'TXN-SR-20260003', 'Debit Card (Demo)', 1382.00, 'Refunded';

INSERT IGNORE INTO cancellations (booking_id, cancelled_by_user_id, reason, cancellation_charge, refund_amount, refund_status, refund_ref)
SELECT (SELECT id FROM bookings WHERE pnr_number='7351902844'),
       (SELECT id FROM users WHERE email='aarav@smartrail.in'),
       'Travel plan rescheduled', 180.00, 1182.00, 'Processed', 'REF-SR-20260001';
