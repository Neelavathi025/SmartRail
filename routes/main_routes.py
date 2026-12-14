from datetime import date, timedelta
from flask import Blueprint, flash, render_template, request

from models.booking_model import get_booking_by_pnr
from models.railway_model import (
    CLASS_LABELS,
    get_all_stations,
    get_popular_routes,
    search_trains,
)
from routes import verify_csrf

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    stations = get_all_stations()
    popular_routes = get_popular_routes()
    today_str = date.today().strftime("%Y-%m-%d")
    tomorrow_str = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    return render_template(
        "index.html",
        stations=stations,
        popular_routes=popular_routes,
        today_str=today_str,
        default_date=tomorrow_str,
    )


@main_bp.route("/about")
def about():
    return render_template("about.html")


@main_bp.route("/search")
def search():
    stations = get_all_stations()
    today_str = date.today().strftime("%Y-%m-%d")
    default_date = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")

    from_code = request.args.get("from", "").strip().upper()
    to_code = request.args.get("to", "").strip().upper()
    journey_date = request.args.get("date", default_date).strip()
    travel_class = request.args.get("travel_class", "").strip().upper()
    train_type = request.args.get("train_type", "").strip()
    sort_by = request.args.get("sort_by", "departure").strip()

    trains = []
    searched = bool(from_code or to_code)
    if searched:
        if not from_code or not to_code:
            flash("Please select both origin and destination stations.", "warning")
        elif from_code == to_code:
            flash("Origin and destination stations cannot be the same.", "warning")
        else:
            trains = search_trains(
                source_code=from_code,
                dest_code=to_code,
                journey_date=journey_date,
                travel_class=travel_class,
                sort_by=sort_by,
                train_type=train_type,
            )

    return render_template(
        "search.html",
        stations=stations,
        trains=trains,
        searched=searched,
        from_code=from_code,
        to_code=to_code,
        journey_date=journey_date,
        travel_class=travel_class,
        train_type=train_type,
        sort_by=sort_by,
        today_str=today_str,
        class_labels=CLASS_LABELS,
    )


@main_bp.route("/pnr", methods=["GET", "POST"])
def pnr_status():
    if request.method == "POST":
        verify_csrf()
    pnr = (request.form.get("pnr") or request.args.get("pnr") or "").strip()
    booking = None
    searched = bool(pnr)
    if searched:
        if not pnr.isdigit() or len(pnr) != 10:
            flash("Please enter a valid 10-digit PNR number (e.g. 8429104512).", "warning")
        else:
            booking = get_booking_by_pnr(pnr)
            if not booking:
                flash(f"No reservation found for PNR {pnr}.", "danger")
    return render_template("passenger/pnr_status.html", pnr=pnr, booking=booking, searched=searched)
