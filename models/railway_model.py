from datetime import date, datetime, time, timedelta

from config import Config
from models.db import execute_query, get_berth_type, populate_coach_seats, query_all, query_one

CLASS_LABELS = {
    "1A": "AC First Class (1A)",
    "2A": "AC 2 Tier (2A)",
    "3A": "AC 3 Tier (3A)",
    "SL": "Sleeper (SL)",
    "CC": "AC Chair Car (CC)",
    "EC": "Exec. Chair Car (EC)",
}

AC_CLASSES = {"1A", "2A", "3A", "CC", "EC"}


def to_time_str(val):
    """Normalize TIME / timedelta / string into HH:MM string."""
    if val is None:
        return ""
    if isinstance(val, timedelta):
        total_seconds = int(val.total_seconds())
        hours = (total_seconds // 3600) % 24
        minutes = (total_seconds % 3600) // 60
        return f"{hours:02d}:{minutes:02d}"
    if isinstance(val, time):
        return val.strftime("%H:%M")
    s = str(val).strip()
    return s[:5] if len(s) >= 5 else s


def to_date_str(val):
    """Normalize DATE / datetime / string into YYYY-MM-DD string."""
    if val is None:
        return ""
    if isinstance(val, datetime):
        return val.strftime("%Y-%m-%d")
    if isinstance(val, date):
        return val.strftime("%Y-%m-%d")
    s = str(val).strip()
    return s[:10] if len(s) >= 10 else s


def compute_duration_text(journey_date_str, dep_time_str, dep_day, arr_time_str, arr_day):
    """Compute realistic departure datetime, arrival datetime, and duration string."""
    base_date = datetime.strptime(to_date_str(journey_date_str), "%Y-%m-%d")
    dep_hhmm = to_time_str(dep_time_str) or "00:00"
    arr_hhmm = to_time_str(arr_time_str) or "00:00"

    dep_h, dep_m = map(int, dep_hhmm.split(":")[:2])
    arr_h, arr_m = map(int, arr_hhmm.split(":")[:2])

    dep_dt = base_date + timedelta(days=int(dep_day) - 1, hours=dep_h, minutes=dep_m)
    arr_dt = base_date + timedelta(days=int(arr_day) - 1, hours=arr_h, minutes=arr_m)
    diff_mins = max(0, int((arr_dt - dep_dt).total_seconds() // 60))
    hours, mins = divmod(diff_mins, 60)
    return {
        "dep_dt": dep_dt,
        "arr_dt": arr_dt,
        "dep_time": dep_hhmm,
        "arr_time": arr_hhmm,
        "duration_minutes": diff_mins,
        "duration_label": f"{hours}h {mins:02d}m",
    }


def calculate_fare(distance_km, travel_class, fare_per_km, base_fare, num_passengers=1):
    """Calculate transparent Indian Railways style fare breakdown."""
    dist = max(1, int(distance_km))
    unit_base = max(float(base_fare), round(dist * float(fare_per_km), 0))
    gst_per_pax = round(unit_base * Config.AC_GST_RATE, 2) if travel_class in AC_CLASSES else 0.0
    per_passenger_fare = round(unit_base + gst_per_pax, 2)
    subtotal = round(per_passenger_fare * int(num_passengers), 2)
    convenience_fee = round(Config.CONVENIENCE_FEE, 2)
    final_amount = round(subtotal + convenience_fee, 2)
    return {
        "base_per_passenger": round(unit_base, 2),
        "gst_per_passenger": gst_per_pax,
        "per_passenger_fare": per_passenger_fare,
        "subtotal": subtotal,
        "convenience_fee": convenience_fee,
        "final_amount": final_amount,
    }


def get_all_stations(search_term=""):
    if search_term:
        like = f"%{search_term.strip()}%"
        return query_all(
            """
            SELECT * FROM stations
            WHERE code LIKE ? OR name LIKE ? OR city LIKE ? OR state LIKE ?
            ORDER BY code ASC
            """,
            (like, like, like, like),
        )
    return query_all("SELECT * FROM stations ORDER BY city ASC, code ASC")


def get_station_by_id(station_id):
    return query_one("SELECT * FROM stations WHERE id = ?", (station_id,))


def get_station_by_code(code):
    return query_one("SELECT * FROM stations WHERE UPPER(code) = UPPER(?)", (code.strip(),))


def add_station(code, name, city, state, platforms, zone):
    code = code.strip().upper()
    if get_station_by_code(code):
        return None, f"Station code '{code}' already exists."
    sid = execute_query(
        "INSERT INTO stations (code, name, city, state, platforms, zone) VALUES (?, ?, ?, ?, ?, ?)",
        (code, name.strip(), city.strip(), state.strip(), int(platforms), zone.strip().upper()),
    )
    return get_station_by_id(sid), None


def update_station(station_id, code, name, city, state, platforms, zone):
    code = code.strip().upper()
    existing = get_station_by_code(code)
    if existing and existing["id"] != int(station_id):
        return False, f"Station code '{code}' is already assigned to another station."
    execute_query(
        "UPDATE stations SET code = ?, name = ?, city = ?, state = ?, platforms = ?, zone = ? WHERE id = ?",
        (code, name.strip(), city.strip(), state.strip(), int(platforms), zone.strip().upper(), station_id),
    )
    return True, None


def delete_station(station_id):
    in_use = query_one(
        """
        SELECT COUNT(*) AS cnt FROM trains
        WHERE source_station_id = ? OR destination_station_id = ?
        """,
        (station_id, station_id),
    )
    if in_use and in_use["cnt"] > 0:
        return False, "Cannot delete station: one or more trains originate or terminate here."
    route_use = query_one("SELECT COUNT(*) AS cnt FROM routes WHERE station_id = ?", (station_id,))
    if route_use and route_use["cnt"] > 0:
        return False, "Cannot delete station: it is part of an active train route."
    execute_query("DELETE FROM stations WHERE id = ?", (station_id,))
    return True, None


def get_all_trains(search_term=""):
    base_sql = """
        SELECT t.*,
               s1.code AS source_code, s1.name AS source_name, s1.city AS source_city,
               s2.code AS dest_code, s2.name AS dest_name, s2.city AS dest_city,
               (SELECT COUNT(*) FROM coaches c WHERE c.train_id = t.id) AS coach_count,
               (SELECT COALESCE(SUM(c.total_seats), 0) FROM coaches c WHERE c.train_id = t.id) AS total_capacity
        FROM trains t
        JOIN stations s1 ON t.source_station_id = s1.id
        JOIN stations s2 ON t.destination_station_id = s2.id
    """
    if search_term:
        like = f"%{search_term.strip()}%"
        return query_all(
            base_sql
            + " WHERE t.train_number LIKE ? OR t.train_name LIKE ? OR s1.city LIKE ? OR s2.city LIKE ? ORDER BY t.train_number ASC",
            (like, like, like, like),
        )
    return query_all(base_sql + " ORDER BY t.train_number ASC")


def get_train_by_id(train_id):
    return query_one(
        """
        SELECT t.*,
               s1.code AS source_code, s1.name AS source_name, s1.city AS source_city,
               s2.code AS dest_code, s2.name AS dest_name, s2.city AS dest_city
        FROM trains t
        JOIN stations s1 ON t.source_station_id = s1.id
        JOIN stations s2 ON t.destination_station_id = s2.id
        WHERE t.id = ?
        """,
        (train_id,),
    )


def add_train(train_number, train_name, train_type, source_station_id, destination_station_id, total_distance_km, running_days, status):
    train_number = train_number.strip()
    if int(source_station_id) == int(destination_station_id):
        return None, "Source and destination stations cannot be the same."
    if query_one("SELECT id FROM trains WHERE train_number = ?", (train_number,)):
        return None, f"Train number {train_number} already exists."
    tid = execute_query(
        """
        INSERT INTO trains (train_number, train_name, train_type, source_station_id, destination_station_id, total_distance_km, running_days, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            train_number,
            train_name.strip(),
            train_type,
            int(source_station_id),
            int(destination_station_id),
            int(total_distance_km),
            running_days.strip() or "Daily",
            status or "Active",
        ),
    )
    # Create default origin and destination route stops so the train is immediately searchable
    execute_query(
        """
        INSERT INTO routes (train_id, station_id, stop_order, arrival_time, departure_time, day_number, distance_from_source_km, halt_minutes)
        VALUES (?, ?, 1, NULL, '08:00:00', 1, 0, 0)
        """,
        (tid, int(source_station_id)),
    )
    execute_query(
        """
        INSERT INTO routes (train_id, station_id, stop_order, arrival_time, departure_time, day_number, distance_from_source_km, halt_minutes)
        VALUES (?, ?, 2, '18:00:00', NULL, 1, ?, 0)
        """,
        (tid, int(destination_station_id), int(total_distance_km)),
    )
    return get_train_by_id(tid), None


def update_train(train_id, train_number, train_name, train_type, source_station_id, destination_station_id, total_distance_km, running_days, status):
    if int(source_station_id) == int(destination_station_id):
        return False, "Source and destination stations cannot be the same."
    existing = query_one("SELECT id FROM trains WHERE train_number = ?", (train_number.strip(),))
    if existing and existing["id"] != int(train_id):
        return False, f"Train number {train_number} is already used by another train."
    execute_query(
        """
        UPDATE trains
        SET train_number = ?, train_name = ?, train_type = ?, source_station_id = ?,
            destination_station_id = ?, total_distance_km = ?, running_days = ?, status = ?
        WHERE id = ?
        """,
        (
            train_number.strip(),
            train_name.strip(),
            train_type,
            int(source_station_id),
            int(destination_station_id),
            int(total_distance_km),
            running_days.strip() or "Daily",
            status,
            train_id,
        ),
    )
    return True, None


def delete_train(train_id):
    booked = query_one(
        """
        SELECT COUNT(*) AS cnt
        FROM bookings b
        JOIN schedules s ON b.schedule_id = s.id
        WHERE s.train_id = ?
        """,
        (train_id,),
    )
    if booked and booked["cnt"] > 0:
        return False, "Cannot delete train with existing booking records. Set its status to Inactive instead."
    execute_query("DELETE FROM trains WHERE id = ?", (train_id,))
    return True, None


def get_routes_for_train(train_id=None):
    sql = """
        SELECT r.*, t.train_number, t.train_name, s.code AS station_code, s.name AS station_name, s.city
        FROM routes r
        JOIN trains t ON r.train_id = t.id
        JOIN stations s ON r.station_id = s.id
    """
    if train_id:
        rows = query_all(sql + " WHERE r.train_id = ? ORDER BY r.stop_order ASC", (train_id,))
    else:
        rows = query_all(sql + " ORDER BY t.train_number ASC, r.stop_order ASC")
    for row in rows:
        row["arrival_fmt"] = to_time_str(row["arrival_time"])
        row["departure_fmt"] = to_time_str(row["departure_time"])
    return rows


def add_route_stop(train_id, station_id, stop_order, arrival_time, departure_time, day_number, distance_km, halt_minutes):
    dup_stop = query_one(
        "SELECT id FROM routes WHERE train_id = ? AND (stop_order = ? OR station_id = ?)",
        (int(train_id), int(stop_order), int(station_id)),
    )
    if dup_stop:
        return False, "A stop with this order or station already exists on this train's route."
    arr_val = f"{arrival_time.strip()}:00" if arrival_time and len(arrival_time.strip()) == 5 else (arrival_time.strip() or None)
    dep_val = f"{departure_time.strip()}:00" if departure_time and len(departure_time.strip()) == 5 else (departure_time.strip() or None)
    execute_query(
        """
        INSERT INTO routes (train_id, station_id, stop_order, arrival_time, departure_time, day_number, distance_from_source_km, halt_minutes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (int(train_id), int(station_id), int(stop_order), arr_val, dep_val, int(day_number), int(distance_km), int(halt_minutes or 0)),
    )
    return True, None


def delete_route_stop(route_id):
    execute_query("DELETE FROM routes WHERE id = ?", (route_id,))
    return True


def get_schedules(search_term="", train_id=None):
    sql = """
        SELECT sc.*, t.train_number, t.train_name, t.train_type,
               s1.code AS source_code, s2.code AS dest_code,
               (SELECT COUNT(*) FROM bookings b WHERE b.schedule_id = sc.id AND b.booking_status != 'Cancelled') AS active_bookings
        FROM schedules sc
        JOIN trains t ON sc.train_id = t.id
        JOIN stations s1 ON t.source_station_id = s1.id
        JOIN stations s2 ON t.destination_station_id = s2.id
        WHERE 1=1
    """
    params = []
    if train_id:
        sql += " AND sc.train_id = ?"
        params.append(int(train_id))
    if search_term:
        like = f"%{search_term.strip()}%"
        sql += " AND (t.train_number LIKE ? OR t.train_name LIKE ? OR CAST(sc.journey_date AS CHAR) LIKE ?)"
        params.extend([like, like, like])
    sql += " ORDER BY sc.journey_date ASC, t.train_number ASC"
    rows = query_all(sql, tuple(params))
    for r in rows:
        r["journey_date_str"] = to_date_str(r["journey_date"])
    return rows


def add_schedule(train_id, journey_date, status="Scheduled", delay_minutes=0):
    existing = query_one(
        "SELECT id FROM schedules WHERE train_id = ? AND journey_date = ?",
        (int(train_id), journey_date),
    )
    if existing:
        return False, "A schedule for this train on the selected date already exists."

    stops = get_routes_for_train(train_id)
    dep_time = stops[0]["departure_fmt"] if stops and stops[0]["departure_fmt"] else "08:00"
    arr_time = stops[-1]["arrival_fmt"] if stops and stops[-1]["arrival_fmt"] else "18:00"
    arr_day = stops[-1]["day_number"] if stops else 1

    dur = compute_duration_text(journey_date, dep_time, 1, arr_time, arr_day)
    execute_query(
        """
        INSERT INTO schedules (train_id, journey_date, departure_datetime, arrival_datetime, status, delay_minutes)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            int(train_id),
            journey_date,
            dur["dep_dt"].strftime("%Y-%m-%d %H:%M:%S"),
            dur["arr_dt"].strftime("%Y-%m-%d %H:%M:%S"),
            status,
            int(delay_minutes or 0),
        ),
    )
    return True, None


def update_schedule_status(schedule_id, status, delay_minutes=0):
    execute_query(
        "UPDATE schedules SET status = ?, delay_minutes = ? WHERE id = ?",
        (status, int(delay_minutes or 0), int(schedule_id)),
    )
    return True


def delete_schedule(schedule_id):
    booked = query_one("SELECT COUNT(*) AS cnt FROM bookings WHERE schedule_id = ?", (int(schedule_id),))
    if booked and booked["cnt"] > 0:
        return False, "Cannot delete schedule with existing bookings. Mark it Cancelled instead."
    execute_query("DELETE FROM schedules WHERE id = ?", (int(schedule_id),))
    return True, None


def get_coaches_with_seats(train_id=None):
    sql = """
        SELECT c.*, t.train_number, t.train_name,
               (SELECT COUNT(*) FROM seats st WHERE st.coach_id = c.id) AS seat_rows_count
        FROM coaches c
        JOIN trains t ON c.train_id = t.id
    """
    if train_id:
        return query_all(sql + " WHERE c.train_id = ? ORDER BY c.travel_class, c.coach_code", (int(train_id),))
    return query_all(sql + " ORDER BY t.train_number, c.travel_class, c.coach_code")


def add_coach(train_id, coach_code, travel_class, total_seats, fare_per_km, base_fare):
    coach_code = coach_code.strip().upper()
    dup = query_one(
        "SELECT id FROM coaches WHERE train_id = ? AND coach_code = ?",
        (int(train_id), coach_code),
    )
    if dup:
        return False, f"Coach {coach_code} already exists on this train."
    cid = execute_query(
        """
        INSERT INTO coaches (train_id, coach_code, travel_class, total_seats, fare_per_km, base_fare)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (int(train_id), coach_code, travel_class, int(total_seats), float(fare_per_km), float(base_fare)),
    )
    populate_coach_seats(cid, travel_class, int(total_seats))
    return True, None


def delete_coach(coach_id):
    in_use = query_one(
        """
        SELECT COUNT(*) AS cnt
        FROM passengers p
        JOIN seats s ON p.seat_id = s.id
        WHERE s.coach_id = ? AND p.passenger_status = 'Confirmed'
        """,
        (int(coach_id),),
    )
    if in_use and in_use["cnt"] > 0:
        return False, "Cannot delete coach with confirmed passenger seat allocations."
    execute_query("DELETE FROM coaches WHERE id = ?", (int(coach_id),))
    return True, None


def get_class_availability_for_schedule(train_id, schedule_id, distance_km):
    """Return available classes, total seats, available seats, and fare for a schedule."""
    coaches = query_all(
        """
        SELECT travel_class,
               SUM(total_seats) AS total_seats,
               MIN(fare_per_km) AS fare_per_km,
               MIN(base_fare) AS base_fare,
               COUNT(*) AS coach_count
        FROM coaches
        WHERE train_id = ?
        GROUP BY travel_class
        ORDER BY FIELD_ORDER
        """.replace(
            "ORDER BY FIELD_ORDER",
            "ORDER BY CASE travel_class WHEN '1A' THEN 1 WHEN 'EC' THEN 2 WHEN '2A' THEN 3 WHEN '3A' THEN 4 WHEN 'CC' THEN 5 ELSE 6 END",
        ),
        (int(train_id),),
    )
    results = []
    for c in coaches:
        tc = c["travel_class"]
        seat_total_row = query_one(
            """
            SELECT COUNT(*) AS cnt
            FROM seats st
            JOIN coaches co ON st.coach_id = co.id
            WHERE co.train_id = ? AND co.travel_class = ?
            """,
            (int(train_id), tc),
        )
        booked_row = query_one(
            """
            SELECT COUNT(*) AS cnt
            FROM passengers p
            JOIN bookings b ON p.booking_id = b.id
            WHERE b.schedule_id = ?
              AND b.travel_class = ?
              AND b.booking_status != 'Cancelled'
              AND p.passenger_status != 'Cancelled'
            """,
            (int(schedule_id), tc),
        )
        total_seats = int(seat_total_row["cnt"]) if seat_total_row else int(c["total_seats"])
        booked_seats = int(booked_row["cnt"]) if booked_row else 0
        available_seats = max(0, total_seats - booked_seats)
        fare_info = calculate_fare(distance_km, tc, c["fare_per_km"], c["base_fare"], 1)
        results.append(
            {
                "travel_class": tc,
                "class_label": CLASS_LABELS.get(tc, tc),
                "total_seats": total_seats,
                "booked_seats": booked_seats,
                "available_seats": available_seats,
                "per_passenger_fare": fare_info["per_passenger_fare"],
                "base_per_passenger": fare_info["base_per_passenger"],
                "gst_per_passenger": fare_info["gst_per_passenger"],
                "fare_per_km": float(c["fare_per_km"]),
                "base_fare": float(c["base_fare"]),
                "coach_count": int(c["coach_count"]),
            }
        )
    return results


def search_trains(source_code, dest_code, journey_date, travel_class="", sort_by="departure", train_type=""):
    """Search trains serving source -> destination on a given journey_date."""
    if not source_code or not dest_code or not journey_date:
        return []

    rows = query_all(
        """
        SELECT sc.id AS schedule_id,
               sc.journey_date,
               sc.status AS schedule_status,
               sc.delay_minutes,
               t.id AS train_id,
               t.train_number,
               t.train_name,
               t.train_type,
               t.running_days,
               s_src.id AS source_station_id,
               s_src.code AS source_code,
               s_src.name AS source_name,
               s_src.city AS source_city,
               s_dest.id AS dest_station_id,
               s_dest.code AS dest_code,
               s_dest.name AS dest_name,
               s_dest.city AS dest_city,
               r_src.departure_time AS seg_departure_time,
               r_src.day_number AS seg_dep_day,
               r_src.distance_from_source_km AS src_km,
               r_dest.arrival_time AS seg_arrival_time,
               r_dest.day_number AS seg_arr_day,
               r_dest.distance_from_source_km AS dest_km
        FROM schedules sc
        JOIN trains t ON sc.train_id = t.id
        JOIN routes r_src ON r_src.train_id = t.id
        JOIN stations s_src ON r_src.station_id = s_src.id
        JOIN routes r_dest ON r_dest.train_id = t.id
        JOIN stations s_dest ON r_dest.station_id = s_dest.id
        WHERE UPPER(s_src.code) = UPPER(?)
          AND UPPER(s_dest.code) = UPPER(?)
          AND r_src.stop_order < r_dest.stop_order
          AND sc.journey_date = ?
          AND t.status = 'Active'
          AND sc.status IN ('Scheduled', 'Running', 'Delayed')
        """,
        (source_code.strip(), dest_code.strip(), journey_date.strip()),
    )

    results = []
    for row in rows:
        if train_type and row["train_type"] != train_type:
            continue

        distance_km = max(1, int(row["dest_km"]) - int(row["src_km"]))
        timing = compute_duration_text(
            row["journey_date"],
            row["seg_departure_time"],
            row["seg_dep_day"],
            row["seg_arrival_time"],
            row["seg_arr_day"],
        )
        classes = get_class_availability_for_schedule(row["train_id"], row["schedule_id"], distance_km)
        if travel_class:
            classes = [c for c in classes if c["travel_class"] == travel_class]
        if not classes:
            continue

        min_fare = min(c["per_passenger_fare"] for c in classes)
        total_avail = sum(c["available_seats"] for c in classes)
        route_stops = get_routes_for_train(row["train_id"])

        results.append(
            {
                "schedule_id": row["schedule_id"],
                "journey_date": to_date_str(row["journey_date"]),
                "schedule_status": row["schedule_status"],
                "delay_minutes": row["delay_minutes"],
                "train_id": row["train_id"],
                "train_number": row["train_number"],
                "train_name": row["train_name"],
                "train_type": row["train_type"],
                "running_days": row["running_days"],
                "source_station_id": row["source_station_id"],
                "source_code": row["source_code"],
                "source_name": row["source_name"],
                "source_city": row["source_city"],
                "dest_station_id": row["dest_station_id"],
                "dest_code": row["dest_code"],
                "dest_name": row["dest_name"],
                "dest_city": row["dest_city"],
                "departure_time": timing["dep_time"],
                "arrival_time": timing["arr_time"],
                "duration_label": timing["duration_label"],
                "duration_minutes": timing["duration_minutes"],
                "distance_km": distance_km,
                "classes": classes,
                "min_fare": min_fare,
                "total_available": total_avail,
                "stops": route_stops,
            }
        )

    if sort_by == "duration":
        results.sort(key=lambda x: x["duration_minutes"])
    elif sort_by == "fare":
        results.sort(key=lambda x: x["min_fare"])
    elif sort_by == "availability":
        results.sort(key=lambda x: -x["total_available"])
    else:
        results.sort(key=lambda x: x["departure_time"])

    return results


def get_journey_segment_details(schedule_id, source_station_id, dest_station_id, travel_class):
    """Fetch exact train, schedule, route segment, and class pricing for booking workflow."""
    row = query_one(
        """
        SELECT sc.id AS schedule_id, sc.journey_date, sc.status AS schedule_status, sc.delay_minutes,
               t.id AS train_id, t.train_number, t.train_name, t.train_type,
               s_src.id AS source_station_id, s_src.code AS source_code, s_src.name AS source_name, s_src.city AS source_city,
               s_dest.id AS dest_station_id, s_dest.code AS dest_code, s_dest.name AS dest_name, s_dest.city AS dest_city,
               r_src.departure_time AS seg_departure_time, r_src.day_number AS seg_dep_day, r_src.distance_from_source_km AS src_km,
               r_dest.arrival_time AS seg_arrival_time, r_dest.day_number AS seg_arr_day, r_dest.distance_from_source_km AS dest_km
        FROM schedules sc
        JOIN trains t ON sc.train_id = t.id
        JOIN routes r_src ON r_src.train_id = t.id AND r_src.station_id = ?
        JOIN stations s_src ON r_src.station_id = s_src.id
        JOIN routes r_dest ON r_dest.train_id = t.id AND r_dest.station_id = ?
        JOIN stations s_dest ON r_dest.station_id = s_dest.id
        WHERE sc.id = ? AND r_src.stop_order < r_dest.stop_order AND t.status = 'Active'
        """,
        (int(source_station_id), int(dest_station_id), int(schedule_id)),
    )
    if not row:
        return None
    distance_km = max(1, int(row["dest_km"]) - int(row["src_km"]))
    timing = compute_duration_text(
        row["journey_date"],
        row["seg_departure_time"],
        row["seg_dep_day"],
        row["seg_arrival_time"],
        row["seg_arr_day"],
    )
    classes = get_class_availability_for_schedule(row["train_id"], row["schedule_id"], distance_km)
    selected_class = next((c for c in classes if c["travel_class"] == travel_class), None)
    if not selected_class:
        return None
    return {
        "schedule_id": row["schedule_id"],
        "journey_date": to_date_str(row["journey_date"]),
        "schedule_status": row["schedule_status"],
        "delay_minutes": row["delay_minutes"],
        "train_id": row["train_id"],
        "train_number": row["train_number"],
        "train_name": row["train_name"],
        "train_type": row["train_type"],
        "source_station_id": row["source_station_id"],
        "source_code": row["source_code"],
        "source_name": row["source_name"],
        "source_city": row["source_city"],
        "dest_station_id": row["dest_station_id"],
        "dest_code": row["dest_code"],
        "dest_name": row["dest_name"],
        "dest_city": row["dest_city"],
        "departure_time": timing["dep_time"],
        "arrival_time": timing["arr_time"],
        "duration_label": timing["duration_label"],
        "distance_km": distance_km,
        "class_info": selected_class,
        "all_classes": classes,
    }


def get_popular_routes():
    """Return curated popular Indian railway corridors with lowest available fare."""
    pairs = [
        ("NDLS", "MMCT", "New Delhi", "Mumbai", "16h+", "12952"),
        ("NDLS", "HWH", "New Delhi", "Kolkata", "17h+", "12302"),
        ("NDLS", "BPL", "New Delhi", "Bhopal", "8h 25m", "12002"),
        ("MMCT", "ADI", "Mumbai", "Ahmedabad", "5h 25m", "20901"),
        ("PUNE", "CSMT", "Pune", "Mumbai", "3h 10m", "12124"),
        ("MAS", "SBC", "Chennai", "Bengaluru", "5h 45m", "12657"),
    ]
    popular = []
    for src, dst, src_city, dst_city, dur, tnum in pairs:
        row = query_one(
            """
            SELECT t.train_number, t.train_name, t.train_type,
                   MIN(c.base_fare) AS min_base
            FROM trains t
            LEFT JOIN coaches c ON c.train_id = t.id
            WHERE t.train_number = ?
            GROUP BY t.id
            """,
            (tnum,),
        )
        if row:
            popular.append(
                {
                    "source_code": src,
                    "dest_code": dst,
                    "source_city": src_city,
                    "dest_city": dst_city,
                    "duration": dur,
                    "train_number": row["train_number"],
                    "train_name": row["train_name"],
                    "train_type": row["train_type"],
                }
            )
    return popular
