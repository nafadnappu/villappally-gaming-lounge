import os, json, secrets
from datetime import datetime, date, timedelta
from dotenv import load_dotenv
from decimal import Decimal, ROUND_HALF_UP
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import check_password_hash
from sqlalchemy.exc import IntegrityError

load_dotenv()

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-secret"),
    SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///gaming_lounge.db").replace("postgres://", "postgresql://", 1),
    SQLALCHEMY_TRACK_MODIFICATIONS=False, SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
    MAX_CONTENT_LENGTH=1024 * 1024)
db = SQLAlchemy(app)
CSRFProtect(app)
limiter = Limiter(get_remote_address, app=app, default_limits=["300 per hour"],
                  storage_uri=os.environ.get("RATELIMIT_STORAGE_URI", "memory://"))

GAMES = {"pool": {"name": "Pool", "price": 160},
         "ps4": {"name": "PlayStation 4", "price": 140},
         "ps5": {"name": "PlayStation 5", "price": 160}}
OPEN_HOUR, CLOSE_HOUR = 14, 24

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(16), unique=True, nullable=False)
    customer_name = db.Column(db.String(80), nullable=False)
    mobile = db.Column(db.String(15), nullable=False)
    booking_date = db.Column(db.Date, nullable=False)
    items_json = db.Column(db.Text, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    advance = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="confirmed")
    payment_status = db.Column(db.String(20), nullable=False, default="demo_paid")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

class Slot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    game = db.Column(db.String(10), nullable=False)
    booking_date = db.Column(db.Date, nullable=False)
    hour = db.Column(db.Integer, nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), nullable=True)
    blocked = db.Column(db.Boolean, nullable=False, default=False)
    __table_args__ = (db.UniqueConstraint("game", "booking_date", "hour", name="uq_game_date_hour"),)

def owner_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("owner_logged_in"):
            return redirect(url_for("admin_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapped

def valid_date(value):
    try:
        d = date.fromisoformat(value)
        return d if date.today() <= d <= date.today() + timedelta(days=60) else None
    except (TypeError, ValueError):
        return None

def slot_label(hour):
    return datetime.strptime(str(hour), "%H").strftime("%I %p")

@app.after_request
def security_headers(response):
    response.headers.update({
        "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
        "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; img-src 'self' data:; base-uri 'self'; form-action 'self'; frame-ancestors 'none'"
    })
    return response

@app.route("/")
def index():
    return render_template(
        "index.html",
        games=GAMES,
        today=date.today()
    )

@app.get("/api/availability")
@limiter.limit("60 per minute")
def availability():
    d = valid_date(request.args.get("date"))
    if not d:
        return jsonify(error="Choose a date from today through the next 60 days."), 400
    rows = Slot.query.filter_by(booking_date=d).all()
    occupied = {f"{r.game}-{r.hour}": ("blocked" if r.blocked else "booked") for r in rows}
    return jsonify(date=d.isoformat(), hours=list(range(OPEN_HOUR, CLOSE_HOUR)), occupied=occupied)

@app.post("/book")
@limiter.limit("10 per minute")
def create_booking():
    name = (request.form.get("customer_name") or "").strip()
    mobile = (request.form.get("mobile") or "").strip()
    d = valid_date(request.form.get("booking_date"))
    try:
        items = json.loads(request.form.get("items", ""))
        if not name or len(name) > 80 or not any(c.isalpha() for c in name): raise ValueError()
        if not mobile.isdigit() or len(mobile) not in (10, 12) or not d: raise ValueError()
        if not isinstance(items, list) or not items or len(items) > 30: raise ValueError()
        clean, seen, total = [], set(), 0
        for item in items:
            game, hour = item.get("game"), item.get("hour")
            if game not in GAMES or not isinstance(hour, int) or hour < OPEN_HOUR or hour >= CLOSE_HOUR: raise ValueError()
            if (game, hour) in seen: raise ValueError()
            seen.add((game, hour))
            clean.append({"game": game, "game_name": GAMES[game]["name"], "hour": hour,
                          "time": slot_label(hour), "price": GAMES[game]["price"]})
            total += GAMES[game]["price"]
        advance = int((Decimal(total) * Decimal("0.25")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        booking = Booking(reference=secrets.token_hex(4).upper(), customer_name=name, mobile=mobile,
                          booking_date=d, items_json=json.dumps(clean), total=total, advance=advance)
        db.session.add(booking)
        db.session.flush()
        for item in clean:
            db.session.add(Slot(game=item["game"], booking_date=d, hour=item["hour"], booking_id=booking.id))
        db.session.commit()
        return render_template("confirmation.html", booking=booking, items=clean)
    except (ValueError, TypeError, AttributeError, json.JSONDecodeError):
        db.session.rollback()
        flash("Your selection was invalid. Please select the slots again.", "error")
    except IntegrityError:
        db.session.rollback()
        flash("One or more selected slots were just booked or blocked. Refresh availability.", "error")
    return redirect(url_for("index"))

@app.route("/admin/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def admin_login():
    if request.method == "POST":
        username = os.environ.get("OWNER_USERNAME", "owner")
        password_hash = os.environ.get("OWNER_PASSWORD_HASH")
        password = os.environ.get("OWNER_PASSWORD")
        supplied = request.form.get("password", "")
        valid = check_password_hash(password_hash, supplied) if password_hash else (
            password is not None and secrets.compare_digest(password, supplied))
        if secrets.compare_digest(username, request.form.get("username", "")) and valid:
            session.clear()
            session["owner_logged_in"] = True
            session.permanent = True
            return redirect(url_for("admin_dashboard"))
        flash("Invalid owner credentials.", "error")
    return render_template("admin/login.html")

@app.get("/admin/logout")
@owner_required
def admin_logout():
    session.clear()
    return redirect(url_for("index"))

@app.get("/admin")
@owner_required
def admin_dashboard():
    try: d = date.fromisoformat(request.args.get("date", date.today().isoformat()))
    except ValueError: d = date.today()
    bookings = Booking.query.filter_by(booking_date=d).order_by(Booking.created_at.desc()).all()
    for b in bookings: b.items = json.loads(b.items_json)
    active = [b for b in bookings if b.status != "cancelled"]
    total, advance = sum(b.total for b in active), sum(b.advance for b in active)
    return render_template("admin/dashboard.html", bookings=bookings, chosen=d, total=total, advance=advance)

@app.post("/admin/block")
@owner_required
def block_slot():
    d, game, hour = valid_date(request.form.get("booking_date")), request.form.get("game"), request.form.get("hour", type=int)
    if not d or game not in GAMES or hour is None or not OPEN_HOUR <= hour < CLOSE_HOUR:
        flash("Invalid slot details.", "error")
    else:
        row = Slot.query.filter_by(game=game, booking_date=d, hour=hour).first()
        if row and row.booking_id: flash("A customer booking already occupies this slot.", "error")
        elif row: row.blocked = True; db.session.commit(); flash("Slot blocked.", "success")
        else:
            db.session.add(Slot(game=game, booking_date=d, hour=hour, blocked=True))
            try: db.session.commit(); flash("Slot blocked.", "success")
            except IntegrityError: db.session.rollback(); flash("Could not block this slot.", "error")
    return redirect(url_for("admin_dashboard", date=request.form.get("booking_date")))

@app.post("/admin/unblock")
@owner_required
def unblock_slot():
    d, game, hour = valid_date(request.form.get("booking_date")), request.form.get("game"), request.form.get("hour", type=int)
    row = Slot.query.filter_by(game=game, booking_date=d, hour=hour).first() if d and game in GAMES and hour is not None else None
    if row and row.blocked and not row.booking_id:
        db.session.delete(row); db.session.commit(); flash("Slot reopened.", "success")
    else: flash("That slot cannot be reopened.", "error")
    return redirect(url_for("admin_dashboard", date=request.form.get("booking_date")))

@app.post("/admin/cancel/<int:booking_id>")
@owner_required
def cancel_booking(booking_id):
    b = db.session.get(Booking, booking_id)
    if not b: abort(404)
    if b.status != "cancelled":
        b.status = "cancelled"
        Slot.query.filter_by(booking_id=b.id).delete()
        db.session.commit()
        flash("Cancelled and slots released. Process any refund manually.", "success")
    return redirect(url_for("admin_dashboard", date=b.booking_date.isoformat()))

@app.context_processor
def globals_for_templates():
    return {"today": date.today(), "games": GAMES}

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
