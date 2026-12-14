import secrets
from datetime import date, timedelta
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from models.booking_model import (
    cancel_booking,
    create_booking,
    get_booking_by_pnr,
    get_user_bookings,
)
from models.railway_model import (
    calculate_fare,
    get_all_stations,
    get_journey_segment_details,
)
from models.user_model import get_user_by_id, update_passenger_profile
from routes import login_required, passenger_required, verify_csrf

booking_bp = Blueprint("booking", __name__)


@booking_bp.route("/passenger/dashboard")
@passenger_required
def dashboard():
    user = get_user_by_id(session["user_id"])
    bookings_data = get_user_bookings(session["user_id"])
    stations = get_all_stations()
    today_str = date.today().strftime("%Y-%m-%d")
    default_date = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")

    total_spent = sum(
        float(b["final_amount"])
        for b in bookings_data["all"]
        if b["effective_status"] != "Cancelled"
    )

    stats = {
        "total": len(bookings_data["all"]),
        "upcoming": len(bookings_data["upcoming"]),
        "completed": len(bookings_data["completed"]),
        "cancelled": len(bookings_data["cancelled"]),
        "total_spent": round(total_spent, 2),
    }

    return render_template(
        "passenger/dashboard.html",
        user=user,
        stats=stats,
        upcoming=bookings_data["upcoming"],
        previous=(bookings_data["completed"] + bookings_data["cancelled"])[:5],
        recent=bookings_data["all"][:5],
        stations=stations,
        today_str=today_str,
        default_date=default_date,
    )


@booking_bp.route("/passenger/profile", methods=["POST"])
@passenger_required
def update_profile():
    verify_csrf()
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    age = request.form.get("age", "").strip()
    gender = request.form.get("gender", "").strip()
    id_proof_type = request.form.get("id_proof_type", "Aadhaar").strip()
    id_proof_number = request.form.get("id_proof_number", "").strip()

    if len(full_name) < 2 or not phone.isdigit() or len(phone) != 10:
        flash("Please provide a valid name and 10-digit mobile number.", "danger")
        return redirect(url_for("booking.dashboard"))

    updated = update_passenger_profile(
        session["user_id"], full_name, phone, age or None, gender or None, id_proof_type, id_proof_number
    )
    session["user_name"] = updated["full_name"]
    flash("Passenger profile updated successfully.", "success")
    return redirect(url_for("booking.dashboard"))


@booking_bp.route("/book/<int:schedule_id>", methods=["GET", "POST"])
@passenger_required
def book_ticket(schedule_id):
    src = request.values.get("src", type=int)
    dst = request.values.get("dst", type=int)
    travel_class = (request.values.get("travel_class") or "").strip().upper()

    if not src or not dst or not travel_class:
        flash("Missing journey selection parameters. Please search trains again.", "warning")
        return redirect(url_for("main.search"))

    segment = get_journey_segment_details(schedule_id, src, dst, travel_class)
    if not segment:
        flash("Selected train or travel class is unavailable.", "danger")
        return redirect(url_for("main.search"))

    if segment["class_info"]["available_seats"] < 1:
        flash(f"No seats available in {travel_class} for this date. Please pick another class.", "warning")
        return redirect(
            url_for(
                "main.search",
                **{
                    "from": segment["source_code"],
                    "to": segment["dest_code"],
                    "date": segment["journey_date"],
                },
            )
        )

    user = get_user_by_id(session["user_id"])

    if request.method == "POST":
        verify_csrf()
        names = request.form.getlist("pax_name")
        ages = request.form.getlist("pax_age")
        genders = request.form.getlist("pax_gender")
        berths = request.form.getlist("pax_berth")
        contact_email = request.form.get("contact_email", "").strip()
        contact_phone = request.form.get("contact_phone", "").strip()

        passengers = []
        for i in range(len(names)):
            name = names[i].strip() if i < len(names) else ""
            age_str = ages[i].strip() if i < len(ages) else ""
            gender = genders[i].strip() if i < len(genders) else ""
            berth = berths[i].strip() if i < len(berths) else "No Preference"

            if not name or len(name) < 2:
                flash(f"Passenger {i + 1}: Please enter a valid full name.", "danger")
                return render_template("passenger/book.html", segment=segment, user=user)
            if not age_str.isdigit() or not (1 <= int(age_str) <= 120):
                flash(f"Passenger {i + 1}: Age must be between 1 and 120.", "danger")
                return render_template("passenger/book.html", segment=segment, user=user)
            if gender not in ("Male", "Female", "Other"):
                flash(f"Passenger {i + 1}: Please select gender.", "danger")
                return render_template("passenger/book.html", segment=segment, user=user)

            passengers.append(
                {
                    "full_name": name,
                    "age": int(age_str),
                    "gender": gender,
                    "berth_preference": berth or "No Preference",
                }
            )

        if not passengers or len(passengers) > 6:
            flash("Please add between 1 and 6 passengers.", "danger")
            return render_template("passenger/book.html", segment=segment, user=user)

        if len(passengers) > segment["class_info"]["available_seats"]:
            flash(
                f"Only {segment['class_info']['available_seats']} seat(s) left in {travel_class}.",
                "danger",
            )
            return render_template("passenger/book.html", segment=segment, user=user)

        if not contact_email or not contact_phone.isdigit() or len(contact_phone) != 10:
            flash("Please enter a valid contact email and 10-digit mobile number.", "danger")
            return render_template("passenger/book.html", segment=segment, user=user)

        session["pending_booking"] = {
            "token": secrets.token_hex(12),
            "schedule_id": schedule_id,
            "src": src,
            "dst": dst,
            "travel_class": travel_class,
            "passengers": passengers,
            "contact_email": contact_email,
            "contact_phone": contact_phone,
        }
        return redirect(url_for("booking.payment_summary"))

    return render_template("passenger/book.html", segment=segment, user=user)


@booking_bp.route("/book/payment", methods=["GET"])
@passenger_required
def payment_summary():
    pending = session.get("pending_booking")
    if not pending:
        flash("No pending booking found. Please select a train first.", "warning")
        return redirect(url_for("main.search"))

    segment = get_journey_segment_details(
        pending["schedule_id"],
        pending["src"],
        pending["dst"],
        pending["travel_class"],
    )
    if not segment:
        session.pop("pending_booking", None)
        flash("Selected train schedule is no longer available.", "danger")
        return redirect(url_for("main.search"))

    cls_info = segment["class_info"]
    fare = calculate_fare(
        segment["distance_km"],
        pending["travel_class"],
        cls_info["fare_per_km"],
        cls_info["base_fare"],
        len(pending["passengers"]),
    )

    return render_template(
        "passenger/payment.html",
        pending=pending,
        segment=segment,
        fare=fare,
    )


@booking_bp.route("/book/confirm", methods=["POST"])
@passenger_required
def confirm_booking():
    verify_csrf()
    pending = session.get("pending_booking")
    submitted_token = request.form.get("booking_token", "")
    payment_method = request.form.get("payment_method", "UPI")

    if payment_method not in ("UPI", "NetBanking", "Debit Card (Demo)", "Wallet"):
        payment_method = "UPI"

    if not pending or not submitted_token or not secrets.compare_digest(submitted_token, pending["token"]):
        flash("This booking session has expired or was already submitted.", "warning")
        return redirect(url_for("booking.my_bookings"))

    # Pop token immediately to prevent duplicate submissions
    session.pop("pending_booking", None)

    try:
        pnr = create_booking(
            user_id=session["user_id"],
            schedule_id=pending["schedule_id"],
            source_station_id=pending["src"],
            destination_station_id=pending["dst"],
            travel_class=pending["travel_class"],
            passengers_data=pending["passengers"],
            contact_email=pending["contact_email"],
            contact_phone=pending["contact_phone"],
            payment_method=payment_method,
        )
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(
            url_for(
                "booking.book_ticket",
                schedule_id=pending["schedule_id"],
                src=pending["src"],
                dst=pending["dst"],
                travel_class=pending["travel_class"],
            )
        )

    flash(f"Ticket booked successfully! Your PNR is {pnr}.", "success")
    return redirect(url_for("booking.view_ticket", pnr_number=pnr))


@booking_bp.route("/ticket/<pnr_number>")
@login_required
def view_ticket(pnr_number):
    booking = get_booking_by_pnr(pnr_number)
    if not booking:
        abort(404)
    if session.get("user_role") != "admin" and int(booking["user_id"]) != int(session["user_id"]):
        flash("You do not have permission to view this ticket.", "danger")
        return redirect(url_for("booking.my_bookings"))
    return render_template("passenger/ticket.html", booking=booking)


@booking_bp.route("/bookings")
@passenger_required
def my_bookings():
    tab = request.args.get("tab", "upcoming")
    data = get_user_bookings(session["user_id"])
    return render_template("passenger/my_bookings.html", bookings_data=data, active_tab=tab)


@booking_bp.route("/bookings/cancel/<pnr_number>", methods=["POST"])
@login_required
def cancel_ticket(pnr_number):
    verify_csrf()
    reason = request.form.get("reason", "Personal reasons").strip()
    is_admin = session.get("user_role") == "admin"
    try:
        res = cancel_booking(pnr_number, session["user_id"], is_admin=is_admin, reason=reason)
        flash(
            f"Ticket {res['pnr_number']} cancelled. Simulated refund of ₹{res['refund_amount']:.2f} "
            f"processed (Ref: {res['refund_ref']}).",
            "success",
        )
    except ValueError as exc:
        flash(str(exc), "danger")

    if is_admin:
        return redirect(url_for("admin.bookings"))
    return redirect(url_for("booking.my_bookings", tab="cancelled"))
