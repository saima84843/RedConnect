# app.py
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import init_db, get_db_connection
from db_helpers import (
    add_user, get_user_by_email, update_stock_units,
    add_request, get_requests_by_user, add_donation, get_donations_by_user,
    add_notification, get_all_requests, get_user_by_id,
    get_total_pending_requests, get_total_donors, get_active_donors_today,
    search_users, calculate_eligibility, get_all_stock, add_stock,
    search_stock, update_request_status,
    get_total_users, get_total_blood_units, get_total_locations,
    set_user_donor_status, update_user_profile, get_notifications_by_user, search_blood_stock, delete_user_by_id, toggle_admin_status,
    update_user_password, get_last_donation_date
)
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf.csrf import CSRFProtect
import os
import secrets

from datetime import datetime
from functools import wraps

# -----------------------------
# Flask App Initialization
# -----------------------------
app = Flask(__name__)

def load_secret_key():
    # 1) Environment variable thakle oita use koro (deploy korar shomoy)
    key = os.environ.get("SECRET_KEY")
    if key:
        return key
    # 2) Na thakle ekta random key banie secret_key.txt file-e rakho
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "secret_key.txt")
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(secrets.token_hex(32))
    with open(path) as f:
        return f.read().strip()

app.secret_key = load_secret_key()
csrf = CSRFProtect(app)

init_db()

# -----------------------------
# Decorators
# -----------------------------
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please login to access this page.", "error")
            return redirect(url_for("login"))
        # User delete hoye gele session clear koro
        if not get_user_by_id(session["user_id"]):
            session.clear()
            flash("Your account no longer exists.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user_id = session.get("user_id")
        user = get_user_by_id(user_id) if user_id else None
        # Protibar database theke check, session-er upor bhorsha na
        if not user or not user["is_admin"]:
            session["is_admin"] = 0
            flash("Access denied. Admins only.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated_function

def parse_positive_int(value):
    """'5' -> 5, kintu 'abc', '0', '-3' hole None"""
    try:
        n = int(value)
        return n if n > 0 else None
    except (TypeError, ValueError):
        return None

# -----------------------------
# FRONTEND ROUTES
# -----------------------------
@app.route("/")
def index():
    total_users = get_total_users()
    total_units = get_total_blood_units()
    total_locations = get_total_locations()

    return render_template(
        "index.html",
        total_users=total_users,
        total_units=total_units,
        total_locations=total_locations
    )


@app.route("/admin/toggle-admin/<int:user_id>", methods=["POST"])
@admin_required
def toggle_admin(user_id):
    if user_id == session.get("user_id"):
        flash("You cannot change your own admin role.", "error")
        return redirect(url_for("admin_user"))

    toggle_admin_status(user_id)
    flash("Admin role updated successfully!", "success")
    return redirect(url_for("admin_user"))

@app.route("/admin/delete-user/<int:user_id>", methods=["POST"])
@admin_required
def delete_user(user_id):
    if user_id == session.get("user_id"):
        flash("You cannot delete your own account.", "error")
        return redirect(url_for("admin_user"))

    delete_user_by_id(user_id)
    flash("User deleted successfully!", "success")
    return redirect(url_for("admin_user"))


@app.route("/search", methods=["GET"])
def search():
    blood_group = request.args.get("blood_group")
    location = request.args.get("location")
    results = []

    if blood_group:
        results = search_blood_stock(blood_group, location)

    return render_template("search.html", results=results)

@app.route("/user_requests")
@login_required
def user_requests():
    requests = get_requests_by_user(session["user_id"])
    return render_template("user_requests.html", requests=requests)

@app.route("/new_request", methods=["GET", "POST"])
@login_required
def new_request():
    if request.method == "POST":
        blood_group = request.form["blood_group"]
        location = request.form["location"]
        units = parse_positive_int(request.form.get("units"))
        if units is None:
            flash("Units must be a positive number.", "error")
            return redirect(url_for("new_request"))
        message = request.form.get("message")
        add_request(session["user_id"], blood_group, location, units, message)
        flash("Blood request submitted successfully!", "success")
        return redirect(url_for("user_requests"))

    return render_template("new_request.html")

@app.route("/donate_blood", methods=["GET", "POST"])
@login_required
def donate_blood():
    if request.method == "POST":
        blood_group = request.form["blood_group"]
        donation_type = request.form["donation_type"]
        donation_date = request.form["donation_date"]
        notes = request.form.get("notes")

        # Date check: bhobishyoter date na
        try:
            d = datetime.strptime(donation_date, "%Y-%m-%d")
        except (TypeError, ValueError):
            flash("Invalid date.", "error")
            return redirect(url_for("donate_blood"))
        if d > datetime.now():
            flash("Donation date cannot be in the future.", "error")
            return redirect(url_for("donate_blood"))

        # 90 diner rule check
        last = get_last_donation_date(session["user_id"])
        if last:
            gap = (d - datetime.strptime(last, "%Y-%m-%d")).days
            if abs(gap) < 90:
                flash("You must wait 90 days between donations.", "error")
                return redirect(url_for("donate_blood"))

        add_donation(session["user_id"], blood_group, donation_type, donation_date, notes)
        flash("Thank you for your donation!", "success")
        return redirect(url_for("profile"))

    return render_template("donate_blood.html")

# -----------------------------
# ADMIN ROUTES
# -----------------------------
@app.route("/dashboard_admin")
@admin_required
def dashboard_admin():
    all_requests = get_all_requests()
    top_requests = all_requests[:10]

    requests_with_user = []
    for r in top_requests:
        user = get_user_by_id(r["user_id"])
        requests_with_user.append({
            "id": r["id"],
            "user_name": user["name"] if user else "Unknown",
            "blood_group": r["blood_group"],
            "units": r["units"],
            "location": r["location"],
            "status": r["status"],
            "request_date": r["request_date"],
            "contact": user["phone"] if user else "-"
        })

    return render_template(
        "dashboard_admin.html",
        requests=requests_with_user,
        total_requests=len(all_requests),
        pending_requests=get_total_pending_requests(),
        total_donors=get_total_donors(),
        active_donors_today=get_active_donors_today()
    )

@app.route("/admin_user", methods=["GET"])
@admin_required
def admin_user():
    blood_group = request.args.get("blood_group")
    location = request.args.get("location")

    users = search_users(blood_group, location)
    processed_users = []

    for u in users:
        eligibility = calculate_eligibility(u["last_donation"])
        processed_users.append({
            "id": u["id"],                 
            "name": u["name"],
            "phone": u["phone"],
            "blood_group": u["blood_group"],
            "is_donor": u["is_donor"],
            "is_admin": u["is_admin"],     
            "last_donation": u["last_donation"],
            "eligibility": eligibility,
            "location": u["location"]
        })


    return render_template("admin_user.html", users=processed_users)

@app.route("/stock", methods=["GET", "POST"])
@admin_required
def stock():
    if request.method == "POST":
        stock_id = request.form.get("stock_id")
        blood_group = request.form.get("blood_group")
        units = request.form.get("units")
        location = request.form.get("location")

        try:
            units = int(units)
            if units < 0:
                raise ValueError
        except (TypeError, ValueError):
            flash("Units must be 0 or a positive number.", "error")
            return redirect(url_for("stock"))

        if stock_id:
            update_stock_units(stock_id, units)
            flash("Stock updated successfully!", "success")
        elif blood_group and location:
            add_stock(blood_group, units, location)
            flash("Stock added successfully!", "success")
        return redirect(url_for("stock"))

    blood_group_filter = request.args.get("blood_group")
    location_filter = request.args.get("location")
    stock = search_stock(blood_group_filter, location_filter) if blood_group_filter or location_filter else get_all_stock()

    return render_template("stock.html", stock=stock)

@app.route("/approve_request/<int:request_id>", methods=["POST"])
@admin_required
def approve_request(request_id):
    conn = get_db_connection()
    req = conn.execute("SELECT * FROM blood_requests WHERE id = ?", (request_id,)).fetchone()
    conn.close()

    if not req:
        flash("Request not found", "error")
        return redirect(url_for("dashboard_admin"))

    update_request_status(request_id, "Approved")

    user = get_user_by_id(req["user_id"])
    if not user:
        flash("Request approved, but the user no longer exists.", "info")
        return redirect(url_for("dashboard_admin"))

    admin = get_user_by_id(session["user_id"])   # login kora ADMIN
    admin_name = admin["name"]
    admin_phone = admin["phone"] or "Not provided"

    add_notification(
        user_id=user["id"],
        title="Blood Request Approved",
        message=f"Your request for {req['units']} unit(s) of {req['blood_group']} blood has been approved.",
        n_type="approved",
        admin_name=admin_name,
        admin_phone=admin_phone
    )

    flash("Request approved & user notified!", "success")
    return redirect(url_for("dashboard_admin"))

@app.route("/reject_request/<int:request_id>", methods=["POST"])
@admin_required
def reject_request(request_id):
    update_request_status(request_id, "Rejected")
    flash("Request rejected!", "info")
    return redirect(url_for("dashboard_admin"))

# -----------------------------
# AUTHENTICATION
# -----------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id"):
        flash("You are already logged in.", "info")
        return redirect(url_for("index"))

    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")
        blood_group = request.form.get("blood_group")
        location = request.form.get("location")
        phone = request.form.get("phone")

        if not all([name, email, password, blood_group, location, phone]):
            flash("Please fill in all fields.", "error")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match", "error")
            return redirect(url_for("register"))

        if get_user_by_email(email):
            flash("Email already registered", "error")
            return redirect(url_for("register"))

        add_user(name, email, generate_password_hash(password), blood_group, location, phone)
        flash("Registration successful! Please login.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        flash("You are already logged in.", "info")
        return redirect(url_for("index"))

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")
        user = get_user_by_email(email)

        ok = False
        if user:
            stored = user["password"]
            if stored.startswith(("scrypt:", "pbkdf2:")):
                ok = check_password_hash(stored, password)
            elif stored == password:
                # Purono plain-text password: ekbar mile gele hash kore rakho
                ok = True
                update_user_password(user["id"], generate_password_hash(password))

        if ok:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["contact"] = user["phone"]
            session["is_admin"] = user["is_admin"]
            flash("Login successful!", "success")
            return redirect(url_for("index"))
        else:
            flash("Invalid email or password", "error")
            return redirect(url_for("login"))

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully", "info")
    return redirect(url_for("index"))

# -----------------------------
# PROFILE
# -----------------------------
@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    user_id = session["user_id"]
    user = get_user_by_id(user_id)

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form["phone"]
        blood_group = request.form["blood_group"]
        location = request.form["location"]

        existing = get_user_by_email(email)
        if existing and existing["id"] != user_id:
            flash("This email is already used by another account.", "error")
            return redirect(url_for("profile"))

        update_user_profile(user_id, name, email, phone, blood_group, location)
        session["user_name"] = name
        flash("Profile updated successfully!", "success")
        return redirect(url_for("profile"))

    donations = get_donations_by_user(user_id)
    notifications = get_notifications_by_user(user_id)

    return render_template(
        "profile.html",
        user=user,
        donations=donations[:2],
        notifications=notifications
    )

@app.route("/toggle_donor", methods=["POST"])
@login_required
def toggle_donor():
    user_id = session["user_id"]
    is_donor = request.form.get("is_donor") == "on"
    set_user_donor_status(user_id, is_donor)
    flash("Donor status updated!", "success")
    return redirect(url_for("profile"))

# -----------------------------
# RUN SERVER
# -----------------------------
if __name__ == "__main__":
    app.run(debug=True)
