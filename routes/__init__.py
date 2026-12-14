from functools import wraps
import secrets
from flask import abort, flash, redirect, request, session, url_for


def get_csrf_token():
    if "_csrf_token" not in session:
        session["_csrf_token"] = secrets.token_hex(16)
    return session["_csrf_token"]


def verify_csrf():
    token = request.form.get("csrf_token", "")
    expected = session.get("_csrf_token")
    if not expected or not token or not secrets.compare_digest(token, expected):
        abort(403, description="Invalid or missing security token. Please refresh and try again.")


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.full_path))
        return view(*args, **kwargs)

    return wrapped


def passenger_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in as a passenger to continue.", "warning")
            return redirect(url_for("auth.login", next=request.full_path))
        if session.get("user_role") != "passenger":
            flash("Please use a Passenger account to book or manage personal tickets.", "warning")
            return redirect(url_for("admin.dashboard"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Administrator authentication is required.", "warning")
            return redirect(url_for("auth.admin_login"))
        if session.get("user_role") != "admin":
            flash("Unauthorized: Administrator privileges required.", "danger")
            return redirect(url_for("main.index"))
        return view(*args, **kwargs)

    return wrapped
