# SmartRail – Railway Reservation and Management System

SmartRail is an academic full-stack Railway Reservation and Operations Management web application built with **Python, Flask, Bootstrap 5, and MySQL** (with an automatic **SQLite development fallback** when MySQL is unavailable).

> **Academic Demonstration Notice:** SmartRail uses realistic Indian Railway sample stations, trains, and fare schedules strictly for educational demonstration. It does **not** connect to the official IRCTC system or process real financial transactions.

---

## Key Features

### Passenger Portal
- **Public Landing Page & Quick Train Search**: Search trains by origin, destination, and journey date across intermediate route stops.
- **Train Results & Filters**: Filter by travel class (`1A`, `2A`, `3A`, `SL`, `CC`, `EC`), train type (`Rajdhani`, `Shatabdi`, `Vande Bharat`, `Superfast`, `Mail`), and sort by departure, duration, fare, or availability.
- **Transactional Ticket Booking**: Multi-passenger details (up to 6 passengers), berth preference allocation, server-side fare calculation, double-booking prevention, simulated payment gateway, unique 10-digit PNR generation, and printable/downloadable E-Ticket.
- **PNR Status Enquiry**: Live lookup of booking status, train timings, and coach/seat assignments.
- **My Bookings & Cancellation**: Categorized tabs (Upcoming, Completed, Cancelled) with simulated refund calculation and instant seat release.

### Administrator Portal
- **Live Operations Dashboard**: Database-driven metrics for trains, stations, bookings, passengers, cancellations, and revenue.
- **Full CRUD & Operations**: Manage Trains, Stations, Intermediate Routes, Daily Schedules, Coaches & Auto-Generated Seats, Passenger Accounts, Bookings, and Cancellations/Refunds.

---

## Demonstration Login Credentials

| Role | Email | Password |
| :--- | :--- | :--- |
| **Passenger** | `passenger@smartrail.in` | `Pass@1234` |
| **Passenger 2** | `aarav@smartrail.in` | `Pass@1234` |
| **Administrator** | `admin@smartrail.in` | `Admin@1234` |

### Sample PNR Numbers
- `8429104512` — Confirmed upcoming booking (12952 Mumbai Rajdhani Express)
- `6190347821` — Completed past journey
- `7351902844` — Cancelled booking with simulated refund

---

## Project Structure

```
SmartRail/
├── app.py                      # Flask application factory & entrypoint
├── config.py                   # App & database configuration
├── requirements.txt            # Python dependencies
├── README.md
├── database/
│   ├── schema.sql              # MySQL 8.0 relational schema (11 tables)
│   ├── seed.sql                # MySQL Indian Railways sample data
│   ├── schema_sqlite.sql       # SQLite 3 fallback schema
│   └── seed_sqlite.sql         # SQLite 3 fallback sample data
├── models/
│   ├── db.py                   # Dual-backend DB helper & atomic transactions
│   ├── user_model.py           # User auth & passenger directory
│   ├── railway_model.py        # Stations, trains, routes, schedules, search
│   └── booking_model.py        # Transactional booking, PNR, cancellation
├── routes/
│   ├── __init__.py             # CSRF & role-based access decorators
│   ├── auth_routes.py          # Login, registration, admin login, logout
│   ├── main_routes.py          # Home, about, train search, PNR enquiry
│   ├── booking_routes.py       # Passenger dashboard, booking, e-ticket, cancel
│   └── admin_routes.py         # Admin dashboard & management consoles
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── about.html
│   ├── search.html
│   ├── error.html
│   ├── auth/
│   ├── passenger/
│   └── admin/
└── static/
    ├── css/style.css
    ├── js/main.js
    └── images/hero-train.svg
```

---

## Setup & Execution

### 1. Install Dependencies
```bash
cd SmartRail
pip install -r requirements.txt
```

### 2. Database Configuration

#### Option A: MySQL (Recommended)
1. Ensure MySQL Server is running locally on `127.0.0.1:3306`.
2. Set environment variables if your MySQL credentials differ from defaults:
   - `SMARTRAIL_DB_BACKEND=mysql` (or leave as `auto`)
   - `MYSQL_HOST=127.0.0.1`
   - `MYSQL_PORT=3306`
   - `MYSQL_USER=root`
   - `MYSQL_PASSWORD=your_password`
   - `MYSQL_DATABASE=smartrail_db`
3. Optionally pre-load `database/schema.sql` and `database/seed.sql` (or let `app.py` initialize them automatically on first launch).

#### Option B: Automatic SQLite Development Fallback
If MySQL is not installed or unreachable and `SMARTRAIL_DB_BACKEND=auto` (default), SmartRail automatically initializes `database/smartrail.db` using `database/schema_sqlite.sql` and `database/seed_sqlite.sql`.

### 3. Run the Application
```bash
python app.py
```
Then open `http://127.0.0.1:5000` in your browser.
