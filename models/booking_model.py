import random
import uuid
from datetime import datetime

from models.db import (
    db_transaction,
    query_all,
    query_one,
    tx_execute,
    tx_query_all,
    tx_query_one,
)
from models.railway_model import (
    CLASS_LABELS,
    calculate_fare,
    compute_duration_text,
    to_date_str,
    to_time_str,
)


def _generate_pnr(conn, backend):
    """Generate a unique 10-digit PNR number."""
    for _ in range(20):
        prefix = random.choice(["8", "6", "4", "2"])
        pnr = prefix + "".join(str(random.randint(0, 9)) for _ in range(9))
        exists = tx_query_one(conn, backend, "SELECT id FROM bookings WHERE pnr_number = ?", (pnr,))
        if not exists:
            return pnr
    raise RuntimeError("Could not generate unique PNR number.")


def create_booking(
    user_id,
    schedule_id,
    source_station_id,
    destination_station_id,
    travel_class,
    passengers_data,
    contact_email,
    contact_phone,
    payment_method="UPI",
):
    """Atomically reserve seats, create booking, passenger records, and simulated payment."""
    if not passengers_data:
        raise ValueError("At least one passenger is required.")
    if len(passengers_data) > 6:
        raise ValueError("Maximum 6 passengers allowed per ticket.")

    with db_transaction() as (conn, backend):
        lock_suffix = " FOR UPDATE" if backend == "mysql" else ""
        schedule = tx_query_one(
            conn,
            backend,
            f"SELECT id, train_id, journey_date, status FROM schedules WHERE id = ?{lock_suffix}",
            (int(schedule_id),),
        )
        if not schedule:
            raise ValueError("Selected train schedule does not exist.")
        if schedule["status"] not in ("Scheduled", "Running", "Delayed"):
            raise ValueError(f"Bookings are closed for this schedule (Status: {schedule['status']}).")

        # Validate route segment & distance
        segment = tx_query_one(
            conn,
            backend,
            """
            SELECT r_src.distance_from_source_km AS src_km,
                   r_dest.distance_from_source_km AS dest_km
            FROM routes r_src
            JOIN routes r_dest ON r_dest.train_id = r_src.train_id
            WHERE r_src.train_id = ?
              AND r_src.station_id = ?
              AND r_dest.station_id = ?
              AND r_src.stop_order < r_dest.stop_order
            """,
            (schedule["train_id"], int(source_station_id), int(destination_station_id)),
        )
        if not segment:
            raise ValueError("Invalid source/destination station pair for this train.")

        distance_km = max(1, int(segment["dest_km"]) - int(segment["src_km"]))

        # Fetch coach pricing for class
        coach_pricing = tx_query_one(
            conn,
            backend,
            """
            SELECT MIN(fare_per_km) AS fare_per_km, MIN(base_fare) AS base_fare
            FROM coaches
            WHERE train_id = ? AND travel_class = ?
            """,
            (schedule["train_id"], travel_class),
        )
        if not coach_pricing or coach_pricing["fare_per_km"] is None:
            raise ValueError(f"Class {travel_class} is not available on this train.")

        # Prevent duplicate rapid submission for same user, schedule, class & primary passenger
        first_pax_name = passengers_data[0]["full_name"].strip()
        dup_check = tx_query_one(
            conn,
            backend,
            """
            SELECT b.pnr_number
            FROM bookings b
            JOIN passengers p ON p.booking_id = b.id
            WHERE b.user_id = ?
              AND b.schedule_id = ?
              AND b.travel_class = ?
              AND b.booking_status = 'Confirmed'
              AND LOWER(p.full_name) = LOWER(?)
            """,
            (int(user_id), int(schedule_id), travel_class, first_pax_name),
        )
        if dup_check:
            raise ValueError(
                f"Duplicate booking prevented: {first_pax_name} already has a confirmed ticket "
                f"(PNR {dup_check['pnr_number']}) on this train and date."
            )

        # Fetch all seats in this train & class that are NOT currently booked on this schedule
        available_seats = tx_query_all(
            conn,
            backend,
            """
            SELECT st.id AS seat_id, st.seat_number, st.berth_type, co.coach_code
            FROM seats st
            JOIN coaches co ON st.coach_id = co.id
            WHERE co.train_id = ?
              AND co.travel_class = ?
              AND st.id NOT IN (
                  SELECT p.seat_id
                  FROM passengers p
                  JOIN bookings b ON p.booking_id = b.id
                  WHERE b.schedule_id = ?
                    AND b.booking_status != 'Cancelled'
                    AND p.passenger_status != 'Cancelled'
                    AND p.seat_id IS NOT NULL
              )
            ORDER BY co.coach_code ASC, st.seat_number ASC
            """,
            (schedule["train_id"], travel_class, int(schedule_id)),
        )

        if len(available_seats) < len(passengers_data):
            raise ValueError(
                f"Insufficient seats: only {len(available_seats)} seat(s) available in {travel_class}."
            )

        # Allocate seats honoring berth preferences where possible
        remaining = list(available_seats)
        allocated = []
        for pax in passengers_data:
            pref = pax.get("berth_preference", "No Preference")
            chosen_idx = None
            if pref and pref != "No Preference":
                for idx, s in enumerate(remaining):
                    if s["berth_type"] == pref:
                        chosen_idx = idx
                        break
            if chosen_idx is None:
                chosen_idx = 0
            allocated.append(remaining.pop(chosen_idx))

        fare_info = calculate_fare(
            distance_km,
            travel_class,
            coach_pricing["fare_per_km"],
            coach_pricing["base_fare"],
            len(passengers_data),
        )

        pnr_number = _generate_pnr(conn, backend)
        booking_id = tx_execute(
            conn,
            backend,
            """
            INSERT INTO bookings (
                pnr_number, user_id, schedule_id, source_station_id, destination_station_id,
                travel_class, booking_status, total_fare, convenience_fee, final_amount,
                contact_email, contact_phone
            )
            VALUES (?, ?, ?, ?, ?, ?, 'Confirmed', ?, ?, ?, ?, ?)
            """,
            (
                pnr_number,
                int(user_id),
                int(schedule_id),
                int(source_station_id),
                int(destination_station_id),
                travel_class,
                fare_info["subtotal"],
                fare_info["convenience_fee"],
                fare_info["final_amount"],
                contact_email.strip(),
                contact_phone.strip(),
            ),
        )

        for pax, seat in zip(passengers_data, allocated):
            tx_execute(
                conn,
                backend,
                """
                INSERT INTO passengers (
                    booking_id, full_name, age, gender, berth_preference,
                    seat_id, coach_code, seat_number, berth_type, passenger_status, fare
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Confirmed', ?)
                """,
                (
                    booking_id,
                    pax["full_name"].strip(),
                    int(pax["age"]),
                    pax["gender"],
                    pax.get("berth_preference", "No Preference"),
                    seat["seat_id"],
                    seat["coach_code"],
                    seat["seat_number"],
                    seat["berth_type"],
                    fare_info["per_passenger_fare"],
                ),
            )

        txn_ref = f"TXN-SR-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        tx_execute(
            conn,
            backend,
            """
            INSERT INTO payments (booking_id, transaction_ref, payment_method, amount, payment_status)
            VALUES (?, ?, ?, ?, 'Success')
            """,
            (booking_id, txn_ref, payment_method, fare_info["final_amount"]),
        )

        return pnr_number


def _hydrate_booking(row):
    """Attach timing, passengers, payment, and cancellation details to a booking row."""
    if not row:
        return None
    journey_date_str = to_date_str(row["journey_date"])
    timing = compute_duration_text(
        journey_date_str,
        row["seg_departure_time"],
        row["seg_dep_day"],
        row["seg_arrival_time"],
        row["seg_arr_day"],
    )
    row["journey_date_str"] = journey_date_str
    row["departure_time"] = timing["dep_time"]
    row["arrival_time"] = timing["arr_time"]
    row["duration_label"] = timing["duration_label"]
    row["distance_km"] = max(1, int(row["dest_km"]) - int(row["src_km"]))
    row["class_label"] = CLASS_LABELS.get(row["travel_class"], row["travel_class"])
    row["booked_at_str"] = str(row["booked_at"])[:16]

    today_str = datetime.now().strftime("%Y-%m-%d")
    if row["booking_status"] == "Confirmed" and journey_date_str < today_str:
        row["effective_status"] = "Completed"
    else:
        row["effective_status"] = row["booking_status"]

    row["passengers"] = query_all(
        "SELECT * FROM passengers WHERE booking_id = ? ORDER BY id ASC",
        (row["id"],),
    )
    row["payment"] = query_one(
        "SELECT * FROM payments WHERE booking_id = ? ORDER BY id DESC LIMIT 1",
        (row["id"],),
    )
    row["cancellation"] = query_one(
        "SELECT * FROM cancellations WHERE booking_id = ?",
        (row["id"],),
    )
    return row


def get_booking_by_pnr(pnr_number):
    row = query_one(
        """
        SELECT b.*,
               u.full_name AS booked_by_name, u.email AS booked_by_email,
               sc.journey_date, sc.status AS schedule_status, sc.delay_minutes,
               t.train_number, t.train_name, t.train_type,
               s_src.code AS source_code, s_src.name AS source_name, s_src.city AS source_city,
               s_dest.code AS dest_code, s_dest.name AS dest_name, s_dest.city AS dest_city,
               r_src.departure_time AS seg_departure_time, r_src.day_number AS seg_dep_day, r_src.distance_from_source_km AS src_km,
               r_dest.arrival_time AS seg_arrival_time, r_dest.day_number AS seg_arr_day, r_dest.distance_from_source_km AS dest_km
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN schedules sc ON b.schedule_id = sc.id
        JOIN trains t ON sc.train_id = t.id
        JOIN stations s_src ON b.source_station_id = s_src.id
        JOIN stations s_dest ON b.destination_station_id = s_dest.id
        JOIN routes r_src ON r_src.train_id = t.id AND r_src.station_id = b.source_station_id
        JOIN routes r_dest ON r_dest.train_id = t.id AND r_dest.station_id = b.destination_station_id
        WHERE b.pnr_number = ?
        """,
        (pnr_number.strip(),),
    )
    return _hydrate_booking(row)


def get_user_bookings(user_id):
    rows = query_all(
        """
        SELECT b.*,
               sc.journey_date, sc.status AS schedule_status, sc.delay_minutes,
               t.train_number, t.train_name, t.train_type,
               s_src.code AS source_code, s_src.name AS source_name, s_src.city AS source_city,
               s_dest.code AS dest_code, s_dest.name AS dest_name, s_dest.city AS dest_city,
               r_src.departure_time AS seg_departure_time, r_src.day_number AS seg_dep_day, r_src.distance_from_source_km AS src_km,
               r_dest.arrival_time AS seg_arrival_time, r_dest.day_number AS seg_arr_day, r_dest.distance_from_source_km AS dest_km
        FROM bookings b
        JOIN schedules sc ON b.schedule_id = sc.id
        JOIN trains t ON sc.train_id = t.id
        JOIN stations s_src ON b.source_station_id = s_src.id
        JOIN stations s_dest ON b.destination_station_id = s_dest.id
        JOIN routes r_src ON r_src.train_id = t.id AND r_src.station_id = b.source_station_id
        JOIN routes r_dest ON r_dest.train_id = t.id AND r_dest.station_id = b.destination_station_id
        WHERE b.user_id = ?
        ORDER BY sc.journey_date DESC, b.booked_at DESC
        """,
        (int(user_id),),
    )
    hydrated = [_hydrate_booking(r) for r in rows]
    upcoming = [b for b in hydrated if b["effective_status"] == "Confirmed"]
    completed = [b for b in hydrated if b["effective_status"] == "Completed"]
    cancelled = [b for b in hydrated if b["effective_status"] == "Cancelled"]
    return {
        "all": hydrated,
        "upcoming": upcoming,
        "completed": completed,
        "cancelled": cancelled,
    }


def cancel_booking(pnr_number, acting_user_id, is_admin=False, reason="Travel plan changed"):
    """Cancel a confirmed booking, release allocated seats, and record simulated refund."""
    with db_transaction() as (conn, backend):
        booking = tx_query_one(
            conn,
            backend,
            """
            SELECT b.*, sc.journey_date
            FROM bookings b
            JOIN schedules sc ON b.schedule_id = sc.id
            WHERE b.pnr_number = ?
            """,
            (pnr_number.strip(),),
        )
        if not booking:
            raise ValueError("Booking not found.")
        if not is_admin and int(booking["user_id"]) != int(acting_user_id):
            raise ValueError("You are not authorized to cancel this ticket.")
        if booking["booking_status"] == "Cancelled":
            raise ValueError("This booking has already been cancelled.")
        if booking["booking_status"] == "Completed":
            raise ValueError("Completed journeys cannot be cancelled.")

        pax_count_row = tx_query_one(
            conn,
            backend,
            "SELECT COUNT(*) AS cnt FROM passengers WHERE booking_id = ?",
            (booking["id"],),
        )
        pax_count = int(pax_count_row["cnt"]) if pax_count_row else 1
        total_fare = float(booking["total_fare"])

        # Standard demonstration cancellation rule: 15% or Rs. 120/passenger (whichever is higher), capped at total_fare
        charge = min(total_fare, max(120.0 * pax_count, round(total_fare * 0.15, 2)))
        refund_amount = max(0.0, round(total_fare - charge, 2))
        refund_ref = f"REF-SR-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        tx_execute(
            conn,
            backend,
            "UPDATE bookings SET booking_status = 'Cancelled' WHERE id = ?",
            (booking["id"],),
        )
        tx_execute(
            conn,
            backend,
            "UPDATE passengers SET passenger_status = 'Cancelled' WHERE booking_id = ?",
            (booking["id"],),
        )
        tx_execute(
            conn,
            backend,
            "UPDATE payments SET payment_status = 'Refunded' WHERE booking_id = ?",
            (booking["id"],),
        )
        tx_execute(
            conn,
            backend,
            """
            INSERT INTO cancellations (
                booking_id, cancelled_by_user_id, reason,
                cancellation_charge, refund_amount, refund_status, refund_ref
            )
            VALUES (?, ?, ?, ?, ?, 'Processed', ?)
            """,
            (
                booking["id"],
                int(acting_user_id),
                (reason or "Personal reasons").strip()[:250],
                charge,
                refund_amount,
                refund_ref,
            ),
        )
        return {
            "pnr_number": booking["pnr_number"],
            "cancellation_charge": charge,
            "refund_amount": refund_amount,
            "refund_ref": refund_ref,
        }


def get_admin_dashboard_stats():
    """Aggregate live operational statistics from the database."""
    trains = query_one("SELECT COUNT(*) AS cnt FROM trains")["cnt"]
    stations = query_one("SELECT COUNT(*) AS cnt FROM stations")["cnt"]
    bookings = query_one("SELECT COUNT(*) AS cnt FROM bookings")["cnt"]
    confirmed = query_one("SELECT COUNT(*) AS cnt FROM bookings WHERE booking_status = 'Confirmed'")["cnt"]
    passengers = query_one("SELECT COUNT(*) AS cnt FROM users WHERE role = 'passenger'")["cnt"]
    cancellations = query_one("SELECT COUNT(*) AS cnt FROM cancellations")["cnt"]
    rev_row = query_one("SELECT COALESCE(SUM(amount), 0) AS total FROM payments WHERE payment_status = 'Success'")
    ref_row = query_one("SELECT COALESCE(SUM(refund_amount), 0) AS total FROM cancellations")

    recent_bookings = list_all_bookings(limit=8)
    return {
        "total_trains": trains,
        "total_stations": stations,
        "total_bookings": bookings,
        "confirmed_bookings": confirmed,
        "total_passengers": passengers,
        "total_cancellations": cancellations,
        "total_revenue": float(rev_row["total"] or 0),
        "total_refunded": float(ref_row["total"] or 0),
        "recent_bookings": recent_bookings,
    }


def list_all_bookings(search_term="", status_filter="", limit=None):
    sql = """
        SELECT b.*,
               u.full_name AS user_name, u.email AS user_email,
               sc.journey_date,
               t.train_number, t.train_name,
               s_src.code AS source_code, s_dest.code AS dest_code,
               (SELECT COUNT(*) FROM passengers p WHERE p.booking_id = b.id) AS pax_count
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN schedules sc ON b.schedule_id = sc.id
        JOIN trains t ON sc.train_id = t.id
        JOIN stations s_src ON b.source_station_id = s_src.id
        JOIN stations s_dest ON b.destination_station_id = s_dest.id
        WHERE 1=1
    """
    params = []
    if status_filter:
        sql += " AND b.booking_status = ?"
        params.append(status_filter)
    if search_term:
        like = f"%{search_term.strip()}%"
        sql += " AND (b.pnr_number LIKE ? OR u.full_name LIKE ? OR t.train_number LIKE ? OR t.train_name LIKE ?)"
        params.extend([like, like, like, like])
    sql += " ORDER BY b.booked_at DESC"
    if limit:
        sql += f" LIMIT {int(limit)}"
    rows = query_all(sql, tuple(params))
    for r in rows:
        r["journey_date_str"] = to_date_str(r["journey_date"])
        r["booked_at_str"] = str(r["booked_at"])[:16]
    return rows


def list_all_cancellations(search_term=""):
    sql = """
        SELECT c.*,
               b.pnr_number, b.travel_class, b.final_amount,
               u.full_name AS user_name, u.email AS user_email,
               t.train_number, t.train_name,
               sc.journey_date
        FROM cancellations c
        JOIN bookings b ON c.booking_id = b.id
        JOIN users u ON b.user_id = u.id
        JOIN schedules sc ON b.schedule_id = sc.id
        JOIN trains t ON sc.train_id = t.id
        WHERE 1=1
    """
    params = []
    if search_term:
        like = f"%{search_term.strip()}%"
        sql += " AND (b.pnr_number LIKE ? OR c.refund_ref LIKE ? OR u.full_name LIKE ?)"
        params.extend([like, like, like])
    sql += " ORDER BY c.cancelled_at DESC"
    rows = query_all(sql, tuple(params))
    for r in rows:
        r["journey_date_str"] = to_date_str(r["journey_date"])
        r["cancelled_at_str"] = str(r["cancelled_at"])[:16]
    return rows
