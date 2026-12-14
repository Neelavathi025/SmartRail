from datetime import date, timedelta
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models.booking_model import (
    cancel_booking,
    get_admin_dashboard_stats,
    list_all_bookings,
    list_all_cancellations,
)
from models.db import get_backend_info
from models.railway_model import (
    CLASS_LABELS,
    add_coach,
    add_route_stop,
    add_schedule,
    add_station,
    add_train,
    delete_coach,
    delete_route_stop,
    delete_schedule,
    delete_station,
    delete_train,
    get_all_stations,
    get_all_trains,
    get_coaches_with_seats,
    get_routes_for_train,
    get_schedules,
    update_schedule_status,
    update_station,
    update_train,
)
from models.user_model import list_all_passengers, toggle_user_status
from routes import admin_required, verify_csrf

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    stats = get_admin_dashboard_stats()
    db_info = get_backend_info()
    return render_template("admin/dashboard.html", stats=stats, db_info=db_info)


@admin_bp.route("/trains", methods=["GET", "POST"])
@admin_required
def trains():
    if request.method == "POST":
        verify_csrf()
        action = request.form.get("action", "")
        if action == "add":
            _, err = add_train(
                request.form.get("train_number", ""),
                request.form.get("train_name", ""),
                request.form.get("train_type", "Express"),
                request.form.get("source_station_id", 0),
                request.form.get("destination_station_id", 0),
                request.form.get("total_distance_km", 0),
                request.form.get("running_days", "Daily"),
                request.form.get("status", "Active"),
            )
            flash(err or "Train added successfully with default origin/destination stops.", "danger" if err else "success")
        elif action == "edit":
            ok, err = update_train(
                request.form.get("train_id", 0),
                request.form.get("train_number", ""),
                request.form.get("train_name", ""),
                request.form.get("train_type", "Express"),
                request.form.get("source_station_id", 0),
                request.form.get("destination_station_id", 0),
                request.form.get("total_distance_km", 0),
                request.form.get("running_days", "Daily"),
                request.form.get("status", "Active"),
            )
            flash(err or "Train updated successfully.", "success" if ok else "danger")
        elif action == "delete":
            ok, err = delete_train(request.form.get("train_id", 0))
            flash(err or "Train deleted successfully.", "success" if ok else "danger")
        return redirect(url_for("admin.trains"))

    q = request.args.get("q", "")
    all_trains = get_all_trains(q)
    stations = get_all_stations()
    return render_template("admin/trains.html", trains=all_trains, stations=stations, q=q)


@admin_bp.route("/stations", methods=["GET", "POST"])
@admin_required
def stations():
    if request.method == "POST":
        verify_csrf()
        action = request.form.get("action", "")
        if action == "add":
            _, err = add_station(
                request.form.get("code", ""),
                request.form.get("name", ""),
                request.form.get("city", ""),
                request.form.get("state", ""),
                request.form.get("platforms", 4),
                request.form.get("zone", "NR"),
            )
            flash(err or "Station added successfully.", "danger" if err else "success")
        elif action == "edit":
            ok, err = update_station(
                request.form.get("station_id", 0),
                request.form.get("code", ""),
                request.form.get("name", ""),
                request.form.get("city", ""),
                request.form.get("state", ""),
                request.form.get("platforms", 4),
                request.form.get("zone", "NR"),
            )
            flash(err or "Station updated successfully.", "success" if ok else "danger")
        elif action == "delete":
            ok, err = delete_station(request.form.get("station_id", 0))
            flash(err or "Station removed.", "success" if ok else "danger")
        return redirect(url_for("admin.stations"))

    q = request.args.get("q", "")
    all_stations = get_all_stations(q)
    return render_template("admin/stations.html", stations=all_stations, q=q)


@admin_bp.route("/routes", methods=["GET", "POST"])
@admin_required
def routes_view():
    if request.method == "POST":
        verify_csrf()
        action = request.form.get("action", "")
        train_id = request.form.get("train_id", type=int)
        if action == "add":
            ok, err = add_route_stop(
                train_id,
                request.form.get("station_id", 0),
                request.form.get("stop_order", 1),
                request.form.get("arrival_time", ""),
                request.form.get("departure_time", ""),
                request.form.get("day_number", 1),
                request.form.get("distance_from_source_km", 0),
                request.form.get("halt_minutes", 0),
            )
            flash(err or "Route stop added.", "success" if ok else "danger")
        elif action == "delete":
            delete_route_stop(request.form.get("route_id", 0))
            flash("Route stop removed.", "success")
        return redirect(url_for("admin.routes_view", train_id=train_id or ""))

    train_id = request.args.get("train_id", type=int)
    route_rows = get_routes_for_train(train_id)
    trains_list = get_all_trains()
    stations_list = get_all_stations()
    return render_template(
        "admin/routes.html",
        routes=route_rows,
        trains=trains_list,
        stations=stations_list,
        selected_train_id=train_id,
    )


@admin_bp.route("/schedules", methods=["GET", "POST"])
@admin_required
def schedules():
    if request.method == "POST":
        verify_csrf()
        action = request.form.get("action", "")
        if action == "add":
            ok, err = add_schedule(
                request.form.get("train_id", 0),
                request.form.get("journey_date", ""),
                request.form.get("status", "Scheduled"),
                request.form.get("delay_minutes", 0),
            )
            flash(err or "Train schedule created.", "success" if ok else "danger")
        elif action == "update_status":
            update_schedule_status(
                request.form.get("schedule_id", 0),
                request.form.get("status", "Scheduled"),
                request.form.get("delay_minutes", 0),
            )
            flash("Schedule status updated.", "success")
        elif action == "delete":
            ok, err = delete_schedule(request.form.get("schedule_id", 0))
            flash(err or "Schedule deleted.", "success" if ok else "danger")
        return redirect(url_for("admin.schedules"))

    q = request.args.get("q", "")
    train_id = request.args.get("train_id", type=int)
    sched_list = get_schedules(search_term=q, train_id=train_id)
    trains_list = get_all_trains()
    default_date = (date.today() + timedelta(days=8)).strftime("%Y-%m-%d")
    return render_template(
        "admin/schedules.html",
        schedules=sched_list,
        trains=trains_list,
        q=q,
        selected_train_id=train_id,
        default_date=default_date,
    )


@admin_bp.route("/coaches", methods=["GET", "POST"])
@admin_required
def coaches():
    if request.method == "POST":
        verify_csrf()
        action = request.form.get("action", "")
        train_id = request.form.get("train_id", type=int)
        if action == "add":
            ok, err = add_coach(
                train_id,
                request.form.get("coach_code", ""),
                request.form.get("travel_class", "3A"),
                request.form.get("total_seats", 64),
                request.form.get("fare_per_km", 1.50),
                request.form.get("base_fare", 450),
            )
            flash(err or "Coach and seats generated successfully.", "success" if ok else "danger")
        elif action == "delete":
            ok, err = delete_coach(request.form.get("coach_id", 0))
            flash(err or "Coach removed.", "success" if ok else "danger")
        return redirect(url_for("admin.coaches", train_id=train_id or ""))

    train_id = request.args.get("train_id", type=int)
    coach_list = get_coaches_with_seats(train_id)
    trains_list = get_all_trains()
    return render_template(
        "admin/coaches_seats.html",
        coaches=coach_list,
        trains=trains_list,
        selected_train_id=train_id,
        class_labels=CLASS_LABELS,
    )


@admin_bp.route("/passengers", methods=["GET", "POST"])
@admin_required
def passengers():
    if request.method == "POST":
        verify_csrf()
        uid = request.form.get("user_id", type=int)
        if uid and toggle_user_status(uid):
            flash("Passenger account status updated.", "success")
        else:
            flash("Unable to update account status.", "danger")
        return redirect(url_for("admin.passengers"))

    q = request.args.get("q", "")
    pax_list = list_all_passengers(q)
    return render_template("admin/passengers.html", passengers=pax_list, q=q)


@admin_bp.route("/bookings", methods=["GET", "POST"])
@admin_required
def bookings():
    if request.method == "POST":
        verify_csrf()
        pnr = request.form.get("pnr_number", "").strip()
        reason = request.form.get("reason", "Cancelled by Administrator").strip()
        try:
            res = cancel_booking(pnr, session["user_id"], is_admin=True, reason=reason)
            flash(
                f"Booking {res['pnr_number']} cancelled. Refund ₹{res['refund_amount']:.2f} ({res['refund_ref']}).",
                "success",
            )
        except ValueError as exc:
            flash(str(exc), "danger")
        return redirect(url_for("admin.bookings"))

    q = request.args.get("q", "")
    status = request.args.get("status", "")
    all_bookings = list_all_bookings(search_term=q, status_filter=status)
    return render_template("admin/bookings.html", bookings=all_bookings, q=q, status_filter=status)


@admin_bp.route("/cancellations")
@admin_required
def cancellations():
    q = request.args.get("q", "")
    rows = list_all_cancellations(q)
    return render_template("admin/cancellations.html", cancellations=rows, q=q)
