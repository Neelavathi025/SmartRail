import re
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from models.user_model import authenticate_user, create_passenger
from routes import verify_csrf

auth_bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[0-9]{10}$")


def _set_user_session(user):
    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]
    session["user_name"] = user["full_name"]
    session["user_email"] = user["email"]
    session["user_role"] = user["role"]


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        if session.get("user_role") == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("booking.dashboard"))

    if request.method == "POST":
        verify_csrf()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        next_url = request.form.get("next", "").strip()

        if not email or not password:
            flash("Please enter both email and password.", "danger")
            return render_template("auth/login.html", email=email, next_url=next_url)

        user, err = authenticate_user(email, password, required_role="passenger")
        if err:
            flash(err, "danger")
            return render_template("auth/login.html", email=email, next_url=next_url)

        _set_user_session(user)
        flash(f"Welcome back, {user['full_name']}!", "success")
        if next_url and next_url.startswith("/") and not next_url.startswith("//"):
            return redirect(next_url)
        return redirect(url_for("booking.dashboard"))

    next_url = request.args.get("next", "")
    return render_template("auth/login.html", email="", next_url=next_url)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        return redirect(url_for("booking.dashboard"))

    if request.method == "POST":
        verify_csrf()
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        age = request.form.get("age", "").strip()
        gender = request.form.get("gender", "").strip()
        id_proof_type = request.form.get("id_proof_type", "Aadhaar").strip()
        id_proof_number = request.form.get("id_proof_number", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        form_data = {
            "full_name": full_name,
            "email": email,
            "phone": phone,
            "age": age,
            "gender": gender,
            "id_proof_type": id_proof_type,
            "id_proof_number": id_proof_number,
        }

        if len(full_name) < 2:
            flash("Please enter your full name (minimum 2 characters).", "danger")
            return render_template("auth/register.html", form=form_data)
        if not EMAIL_RE.match(email):
            flash("Please enter a valid email address.", "danger")
            return render_template("auth/register.html", form=form_data)
        if not PHONE_RE.match(phone):
            flash("Please enter a valid 10-digit mobile number.", "danger")
            return render_template("auth/register.html", form=form_data)
        if age and (not age.isdigit() or not (5 <= int(age) <= 120)):
            flash("Please enter a valid age between 5 and 120.", "danger")
            return render_template("auth/register.html", form=form_data)
        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "danger")
            return render_template("auth/register.html", form=form_data)
        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html", form=form_data)

        user, err = create_passenger(
            full_name=full_name,
            email=email,
            phone=phone,
            password=password,
            age=age or None,
            gender=gender or None,
            id_proof_type=id_proof_type,
            id_proof_number=id_proof_number or None,
        )
        if err:
            flash(err, "danger")
            return render_template("auth/register.html", form=form_data)

        _set_user_session(user)
        flash("Account created successfully! Welcome to SmartRail.", "success")
        return redirect(url_for("booking.dashboard"))

    return render_template("auth/register.html", form={})


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if session.get("user_id") and session.get("user_role") == "admin":
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        verify_csrf()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter administrator email and password.", "danger")
            return render_template("auth/admin_login.html", email=email)

        user, err = authenticate_user(email, password, required_role="admin")
        if err:
            flash(err, "danger")
            return render_template("auth/admin_login.html", email=email)

        _set_user_session(user)
        flash(f"Signed in as Administrator ({user['full_name']}).", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("auth/admin_login.html", email="")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been signed out safely.", "info")
    return redirect(url_for("main.index"))
