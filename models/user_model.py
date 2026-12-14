from werkzeug.security import check_password_hash, generate_password_hash

from models.db import execute_query, query_all, query_one


def get_user_by_id(user_id):
    return query_one(
        """
        SELECT id, full_name, email, phone, role, age, gender,
               id_proof_type, id_proof_number, is_active, created_at
        FROM users WHERE id = ?
        """,
        (user_id,),
    )


def get_user_by_email(email):
    return query_one("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (email.strip(),))


def authenticate_user(email, password, required_role=None):
    user = get_user_by_email(email)
    if not user:
        return None, "Invalid email or password."
    if not user.get("is_active", 1):
        return None, "This account has been deactivated. Contact SmartRail support."
    if required_role and user["role"] != required_role:
        return None, f"Access denied. Please use the {user['role'].title()} login portal."
    pw_hash = user.get("password_hash") or ""
    if pw_hash.startswith("SEED_HASH:") or not check_password_hash(pw_hash, password):
        return None, "Invalid email or password."
    return user, None


def create_passenger(full_name, email, phone, password, age=None, gender=None, id_proof_type="Aadhaar", id_proof_number=None):
    existing = get_user_by_email(email)
    if existing:
        return None, "An account with this email address already exists."

    pw_hash = generate_password_hash(password)
    user_id = execute_query(
        """
        INSERT INTO users (full_name, email, phone, password_hash, role, age, gender, id_proof_type, id_proof_number)
        VALUES (?, ?, ?, ?, 'passenger', ?, ?, ?, ?)
        """,
        (
            full_name.strip(),
            email.strip().lower(),
            phone.strip(),
            pw_hash,
            int(age) if age else None,
            gender or None,
            id_proof_type or "Aadhaar",
            id_proof_number.strip() if id_proof_number else None,
        ),
    )
    return get_user_by_id(user_id), None


def update_passenger_profile(user_id, full_name, phone, age, gender, id_proof_type, id_proof_number):
    execute_query(
        """
        UPDATE users
        SET full_name = ?, phone = ?, age = ?, gender = ?, id_proof_type = ?, id_proof_number = ?
        WHERE id = ?
        """,
        (
            full_name.strip(),
            phone.strip(),
            int(age) if age else None,
            gender or None,
            id_proof_type or "Aadhaar",
            id_proof_number.strip() if id_proof_number else None,
            user_id,
        ),
    )
    return get_user_by_id(user_id)


def list_all_passengers(search_term=""):
    if search_term:
        like = f"%{search_term.strip()}%"
        return query_all(
            """
            SELECT u.id, u.full_name, u.email, u.phone, u.age, u.gender,
                   u.id_proof_type, u.id_proof_number, u.is_active, u.created_at,
                   COUNT(b.id) AS total_bookings
            FROM users u
            LEFT JOIN bookings b ON b.user_id = u.id
            WHERE u.role = 'passenger'
              AND (u.full_name LIKE ? OR u.email LIKE ? OR u.phone LIKE ?)
            GROUP BY u.id
            ORDER BY u.created_at DESC
            """,
            (like, like, like),
        )
    return query_all(
        """
        SELECT u.id, u.full_name, u.email, u.phone, u.age, u.gender,
               u.id_proof_type, u.id_proof_number, u.is_active, u.created_at,
               COUNT(b.id) AS total_bookings
        FROM users u
        LEFT JOIN bookings b ON b.user_id = u.id
        WHERE u.role = 'passenger'
        GROUP BY u.id
        ORDER BY u.created_at DESC
        """
    )


def toggle_user_status(user_id):
    user = get_user_by_id(user_id)
    if not user or user["role"] == "admin":
        return False
    new_status = 0 if user["is_active"] else 1
    execute_query("UPDATE users SET is_active = ? WHERE id = ?", (new_status, user_id))
    return True
