import os
import sqlite3
from datetime import date

from flask import Flask, abort, g, redirect, render_template, request, url_for

app = Flask(__name__)
DATABASE = os.path.join(app.root_path, "garagelog.db")

# How often (in miles) each service should be done.
SERVICE_INTERVALS = {
    "Oil Change": 5000,
    "Tire Rotation": 7500,
    "Air Filter": 15000,
    "Cabin Air Filter": 15000,
    "Brake Pads": 30000,
    "Transmission Fluid": 60000,
    "Coolant Flush": 60000,
    "Spark Plugs": 100000,
}
SERVICE_TYPES = list(SERVICE_INTERVALS) + ["Other"]
DUE_SOON_MILES = 500


# ---------- Database ----------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS cars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vin TEXT,
            year INTEGER,
            make TEXT NOT NULL,
            model TEXT NOT NULL,
            nickname TEXT,
            mileage INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS services (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            car_id INTEGER NOT NULL REFERENCES cars(id) ON DELETE CASCADE,
            service_date TEXT NOT NULL,
            mileage INTEGER NOT NULL,
            service_type TEXT NOT NULL,
            cost REAL NOT NULL DEFAULT 0,
            notes TEXT
        );
    """)
    db.commit()
    db.close()


def get_car(car_id):
    car = get_db().execute("SELECT * FROM cars WHERE id = ?", (car_id,)).fetchone()
    if car is None:
        abort(404)
    return car


def get_reminders(car):
    """Work out the next due mileage for each service type and flag overdue ones."""
    db = get_db()
    reminders = []
    for service_type, interval in SERVICE_INTERVALS.items():
        last = db.execute(
            "SELECT MAX(mileage) AS m FROM services WHERE car_id = ? AND service_type = ?",
            (car["id"], service_type),
        ).fetchone()["m"]
        last_mileage = last if last is not None else 0
        due_at = last_mileage + interval
        miles_left = due_at - car["mileage"]
        if last is None:
            status = "never"
        elif miles_left <= 0:
            status = "overdue"
        elif miles_left <= DUE_SOON_MILES:
            status = "due-soon"
        else:
            status = "ok"
        reminders.append({
            "service_type": service_type,
            "last_mileage": last,
            "due_at": due_at,
            "miles_left": miles_left,
            "status": status,
        })
    # Overdue/due-soon first, then never-logged, then the rest.
    order = {"overdue": 0, "due-soon": 1, "never": 2, "ok": 3}
    reminders.sort(key=lambda r: (order[r["status"]], r["miles_left"]))
    return reminders


def to_int(value, default=None):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def to_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


# ---------- Routes ----------

@app.route("/")
def home():
    cars = get_db().execute("SELECT * FROM cars ORDER BY id").fetchall()
    garage = []
    for car in cars:
        reminders = get_reminders(car)
        upcoming = [r for r in reminders if r["status"] != "ok"]
        never_logged = all(r["status"] == "never" for r in reminders)
        garage.append({"car": car, "upcoming": upcoming, "never_logged": never_logged})
    return render_template("index.html", garage=garage)


@app.route("/add-car", methods=["GET", "POST"])
def add_car():
    error = None
    if request.method == "POST":
        vin = request.form.get("vin", "").strip().upper()
        make = request.form.get("make", "").strip()
        model = request.form.get("model", "").strip()
        year = to_int(request.form.get("year"))
        mileage = to_int(request.form.get("mileage"), 0)
        nickname = request.form.get("nickname", "").strip()

        # Server-side checks mirror the JavaScript validation.
        if vin and len(vin) != 17:
            error = "VIN must be exactly 17 characters."
        elif not make or not model:
            error = "Make and model are required."
        elif mileage < 0:
            error = "Mileage can't be negative."
        else:
            db = get_db()
            cur = db.execute(
                "INSERT INTO cars (vin, year, make, model, nickname, mileage) VALUES (?, ?, ?, ?, ?, ?)",
                (vin or None, year, make, model, nickname or None, mileage),
            )
            db.commit()
            return redirect(url_for("car_details", car_id=cur.lastrowid))
    return render_template("add_car.html", error=error, form=request.form)


@app.route("/car/<int:car_id>")
def car_details(car_id):
    car = get_car(car_id)
    services = get_db().execute(
        "SELECT * FROM services WHERE car_id = ? ORDER BY mileage DESC, service_date DESC",
        (car_id,),
    ).fetchall()
    return render_template(
        "car.html",
        car=car,
        services=services,
        reminders=get_reminders(car),
        service_types=SERVICE_TYPES,
    )


@app.route("/car/<int:car_id>/log", methods=["GET", "POST"])
def log_service(car_id):
    car = get_car(car_id)
    error = None
    if request.method == "POST":
        service_date = request.form.get("service_date", "").strip()
        mileage = to_int(request.form.get("mileage"))
        service_type = request.form.get("service_type", "")
        cost = to_float(request.form.get("cost"))
        notes = request.form.get("notes", "").strip()

        if not service_date:
            error = "Date is required."
        elif mileage is None:
            error = "Enter a mileage."
        elif mileage < 0:
            error = "Mileage can't be negative."
        elif service_type not in SERVICE_TYPES:
            error = "Pick a service type."
        elif cost < 0:
            error = "Cost can't be negative."
        else:
            db = get_db()
            db.execute(
                "INSERT INTO services (car_id, service_date, mileage, service_type, cost, notes) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (car_id, service_date, mileage, service_type, cost, notes or None),
            )
            # Only raise the car's mileage, so logging an older record doesn't lower it.
            db.execute("UPDATE cars SET mileage = MAX(mileage, ?) WHERE id = ?", (mileage, car_id))
            db.commit()
            return redirect(url_for("car_details", car_id=car_id))
    return render_template(
        "log_service.html",
        car=car,
        error=error,
        form=request.form,
        service_types=SERVICE_TYPES,
        today=date.today().isoformat(),
    )


@app.route("/car/<int:car_id>/delete", methods=["POST"])
def delete_car(car_id):
    get_car(car_id)
    db = get_db()
    db.execute("DELETE FROM cars WHERE id = ?", (car_id,))
    db.commit()
    return redirect(url_for("home"))


@app.route("/schedule")
def schedule():
    return render_template("schedule.html", intervals=SERVICE_INTERVALS)


@app.route("/about")
def about():
    return render_template("about.html")


init_db()

if __name__ == "__main__":
    app.run(debug=True)
