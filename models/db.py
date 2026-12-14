import logging
import os
import sqlite3
from contextlib import contextmanager
from werkzeug.security import generate_password_hash

from config import BASE_DIR, Config

logger = logging.getLogger(__name__)

try:
    import mysql.connector
    from mysql.connector import Error as MySQLError
    MYSQL_DRIVER_AVAILABLE = True
except ImportError:
    mysql = None
    MySQLError = Exception
    MYSQL_DRIVER_AVAILABLE = False

_ACTIVE_BACKEND = None
_BACKEND_REASON = ""


def _resolve_backend():
    """Determine whether to use MySQL or SQLite fallback."""
    global _ACTIVE_BACKEND, _BACKEND_REASON
    if _ACTIVE_BACKEND is not None:
        return _ACTIVE_BACKEND

    requested = Config.DB_BACKEND
    if requested in ("mysql", "auto") and MYSQL_DRIVER_AVAILABLE:
        try:
            conn = mysql.connector.connect(
                host=Config.MYSQL_HOST,
                port=Config.MYSQL_PORT,
                user=Config.MYSQL_USER,
                password=Config.MYSQL_PASSWORD,
                connection_timeout=3,
            )
            conn.close()
            _ACTIVE_BACKEND = "mysql"
            _BACKEND_REASON = f"Connected to MySQL at {Config.MYSQL_HOST}:{Config.MYSQL_PORT}"
            return _ACTIVE_BACKEND
        except Exception as exc:
            if requested == "mysql":
                raise RuntimeError(f"MySQL connection failed and DB_BACKEND='mysql': {exc}") from exc
            _BACKEND_REASON = f"MySQL unavailable ({exc}); using SQLite development fallback"
            logger.warning(_BACKEND_REASON)
    elif requested == "mysql" and not MYSQL_DRIVER_AVAILABLE:
        raise RuntimeError("mysql-connector-python is not installed and DB_BACKEND='mysql'.")
    else:
        _BACKEND_REASON = (
            "SQLite configured explicitly"
            if requested == "sqlite"
            else "mysql-connector-python not installed; using SQLite development fallback"
        )

    _ACTIVE_BACKEND = "sqlite"
    return _ACTIVE_BACKEND


def get_backend_info():
    """Return active database backend metadata."""
    backend = _resolve_backend()
    return {"backend": backend, "reason": _BACKEND_REASON}


def get_connection():
    """Create a fresh database connection for the active backend."""
    backend = _resolve_backend()
    if backend == "mysql":
        conn = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            port=Config.MYSQL_PORT,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            autocommit=True,
        )
        return conn

    os.makedirs(os.path.dirname(Config.SQLITE_PATH), exist_ok=True)
    conn = sqlite3.connect(Config.SQLITE_PATH, timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _adapt_query(query):
    """Convert '?' placeholders to '%s' when using MySQL."""
    if _resolve_backend() == "mysql":
        return query.replace("?", "%s")
    return query


def query_all(query, params=()):
    """Execute a SELECT query and return a list of dictionaries."""
    conn = get_connection()
    backend = _resolve_backend()
    try:
        sql = _adapt_query(query)
        if backend == "mysql":
            cur = conn.cursor(dictionary=True)
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close()
            return rows
        cur = conn.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()]
        return rows
    finally:
        conn.close()


def query_one(query, params=()):
    """Execute a SELECT query and return one dictionary or None."""
    rows = query_all(query, params)
    return rows[0] if rows else None


def execute_query(query, params=()):
    """Execute an INSERT/UPDATE/DELETE query and return lastrowid."""
    conn = get_connection()
    backend = _resolve_backend()
    try:
        sql = _adapt_query(query)
        if backend == "mysql":
            cur = conn.cursor()
            cur.execute(sql, params)
            conn.commit()
            last_id = cur.lastrowid
            cur.close()
            return last_id
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


@contextmanager
def db_transaction():
    """Provide an atomic transaction wrapper across MySQL and SQLite."""
    conn = get_connection()
    backend = _resolve_backend()
    try:
        if backend == "mysql":
            conn.autocommit = False
            conn.start_transaction()
        else:
            conn.execute("BEGIN IMMEDIATE")
        yield conn, backend
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def tx_query_all(conn, backend, query, params=()):
    """Run SELECT inside an active transaction."""
    sql = query.replace("?", "%s") if backend == "mysql" else query
    if backend == "mysql":
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        rows = cur.fetchall()
        cur.close()
        return rows
    cur = conn.execute(sql, params)
    return [dict(r) for r in cur.fetchall()]


def tx_query_one(conn, backend, query, params=()):
    """Run SELECT single row inside an active transaction."""
    rows = tx_query_all(conn, backend, query, params)
    return rows[0] if rows else None


def tx_execute(conn, backend, query, params=()):
    """Run INSERT/UPDATE/DELETE inside an active transaction."""
    sql = query.replace("?", "%s") if backend == "mysql" else query
    if backend == "mysql":
        cur = conn.cursor()
        cur.execute(sql, params)
        last_id = cur.lastrowid
        cur.close()
        return last_id
    cur = conn.execute(sql, params)
    return cur.lastrowid


def get_berth_type(travel_class, seat_number):
    """Return realistic Indian Railways berth/seat code for a coach class and seat number."""
    idx = seat_number - 1
    if travel_class in ("SL", "3A"):
        return ["LB", "MB", "UB", "LB", "MB", "UB", "SL", "SU"][idx % 8]
    if travel_class == "2A":
        return ["LB", "UB", "LB", "UB", "SL", "SU"][idx % 6]
    if travel_class == "1A":
        return ["LB", "UB"][idx % 2]
    if travel_class == "CC":
        return ["WS", "MS", "AS", "AS", "WS"][idx % 5]
    if travel_class == "EC":
        return ["WS", "AS", "AS", "WS"][idx % 4]
    return "LB"


def populate_coach_seats(coach_id, travel_class, total_seats):
    """Generate seat rows for a coach if not already populated."""
    existing = query_one("SELECT COUNT(*) AS cnt FROM seats WHERE coach_id = ?", (coach_id,))
    if existing and existing["cnt"] > 0:
        return
    with db_transaction() as (conn, backend):
        for num in range(1, int(total_seats) + 1):
            berth = get_berth_type(travel_class, num)
            tx_execute(
                conn,
                backend,
                "INSERT INTO seats (coach_id, seat_number, berth_type) VALUES (?, ?, ?)",
                (coach_id, num, berth),
            )


def _run_sql_script_mysql(script_path):
    """Execute a multi-statement SQL script against MySQL."""
    with open(script_path, "r", encoding="utf-8") as f:
        sql_text = f.read()

    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
        autocommit=True,
    )
    try:
        cur = conn.cursor()
        for statement in sql_text.split(";"):
            stmt = statement.strip()
            if stmt:
                cur.execute(stmt)
        cur.close()
    finally:
        conn.close()


def _run_sql_script_sqlite(script_path):
    """Execute a SQLite script cleanly."""
    with open(script_path, "r", encoding="utf-8") as f:
        sql_text = f.read()
    conn = get_connection()
    try:
        conn.executescript(sql_text)
        conn.commit()
    finally:
        conn.close()


def _ensure_seats_and_passwords():
    """Upgrade seeded password hashes, populate missing coach seats, and link seeded passenger seats."""
    users = query_all("SELECT id, password_hash FROM users")
    for u in users:
        pw_hash = u["password_hash"] or ""
        if pw_hash.startswith("SEED_HASH:"):
            raw_pw = pw_hash[len("SEED_HASH:") :]
            hashed = generate_password_hash(raw_pw)
            execute_query("UPDATE users SET password_hash = ? WHERE id = ?", (hashed, u["id"]))

    coaches = query_all("SELECT id, travel_class, total_seats FROM coaches")
    for c in coaches:
        populate_coach_seats(c["id"], c["travel_class"], c["total_seats"])

    # Link seeded sample passenger rows that specify coach_code & seat_number to seats.id
    unlinked = query_all(
        """
        SELECT p.id, p.coach_code, p.seat_number, s.train_id
        FROM passengers p
        JOIN bookings b ON p.booking_id = b.id
        JOIN schedules s ON b.schedule_id = s.id
        WHERE p.seat_id IS NULL AND p.coach_code IS NOT NULL AND p.seat_number IS NOT NULL
        """
    )
    for row in unlinked:
        seat = query_one(
            """
            SELECT st.id
            FROM seats st
            JOIN coaches c ON st.coach_id = c.id
            WHERE c.train_id = ? AND c.coach_code = ? AND st.seat_number = ?
            """,
            (row["train_id"], row["coach_code"], row["seat_number"]),
        )
        if seat:
            execute_query("UPDATE passengers SET seat_id = ? WHERE id = ?", (seat["id"], row["id"]))


def _mysql_table_exists(table_name):
    conn = mysql.connector.connect(
        host=Config.MYSQL_HOST,
        port=Config.MYSQL_PORT,
        user=Config.MYSQL_USER,
        password=Config.MYSQL_PASSWORD,
    )
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = %s AND table_name = %s",
            (Config.MYSQL_DATABASE, table_name),
        )
        cnt = cur.fetchone()[0]
        cur.close()
        return cnt > 0
    finally:
        conn.close()


def init_db():
    """Initialize schema and sample data if needed."""
    backend = _resolve_backend()
    db_dir = os.path.join(BASE_DIR, "database")

    if backend == "mysql":
        if not _mysql_table_exists("users"):
            _run_sql_script_mysql(os.path.join(db_dir, "schema.sql"))
        existing_users = query_one("SELECT COUNT(*) AS cnt FROM users")
        if not existing_users or existing_users["cnt"] == 0:
            _run_sql_script_mysql(os.path.join(db_dir, "seed.sql"))
    else:
        _run_sql_script_sqlite(os.path.join(db_dir, "schema_sqlite.sql"))
        existing_users = query_one("SELECT COUNT(*) AS cnt FROM users")
        if not existing_users or existing_users["cnt"] == 0:
            _run_sql_script_sqlite(os.path.join(db_dir, "seed_sqlite.sql"))

    _ensure_seats_and_passwords()
