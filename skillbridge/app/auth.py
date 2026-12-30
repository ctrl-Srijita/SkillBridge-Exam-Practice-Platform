import time
from datetime import timedelta
from functools import wraps
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from .models import db, now, Throttle, User
bp = Blueprint("auth", __name__)

@bp.before_app_request
def load_user():
    if "uid" in session and time.time() - session.get("at", 0) > 86400:  # log in again after a day
        session.clear()
    uid = session.get("uid")
    g.user = db.session.get(User, uid) if uid else None

def login_required(view):
    @wraps(view)
    def wrapped(*a, **kw):
        if g.user:
            return view(*a, **kw)
        wanted = request.full_path.rstrip("?") if request.method == "GET" else None
        return redirect(url_for("auth.login", next=wanted))
    return wrapped

def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*a, **kw):
        if g.user.role != "admin":
            abort(403)
        return view(*a, **kw)
    return wrapped

def recent(key):
    row = db.session.get(Throttle, key)
    if row and now() - row.since > timedelta(minutes=15):
        row.count, row.since = 0, now()
    return row

def failed(key):
    row = recent(key)
    if not row:
        row = Throttle(key=key, count=0, since=now())
        db.session.add(row)
    row.count += 1
    db.session.commit()

def sign_in(user):
    session.clear()
    session.permanent = True
    session["uid"], session["at"] = user.id, time.time()
    target = request.args.get("next", "")
    # only paths on this site, never another website
    if not target.startswith("/") or target.startswith("//") or "\\" in target or not target.isprintable():
        target = url_for("main.dashboard")
    return redirect(target)

@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()[:80]
        email = request.form.get("email", "").strip().lower()[:120]
        pw = request.form.get("password", "")
        if not name or "@" not in email or not 8 <= len(pw) <= 128:
            flash("Enter your name, a valid email and 8+ password characters.")
        elif User.query.filter_by(email=email).first():
            flash("That email is already registered. Log in instead.")
        else:
            user = User(name=name, email=email, password_hash=generate_password_hash(pw))
            db.session.add(user)
            db.session.commit()
            return sign_in(user)
    return render_template("auth.html", register=True)

@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("main.dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()[:120]
        pw = request.form.get("password", "")[:129]
        limits = {f"{request.remote_addr}|{email}": 5, f"ip|{request.remote_addr}": 20}
        for key, limit in limits.items():
            row = recent(key)
            if row and row.count >= limit:
                abort(429)
        user = User.query.filter_by(email=email).first()
        if user and len(pw) <= 128 and check_password_hash(user.password_hash, pw):
            row = recent(f"{request.remote_addr}|{email}")
            if row:
                row.count = 0
                db.session.commit()
            return sign_in(user)
        for key in limits:
            failed(key)
        flash("Email or password is incorrect.")
    return render_template("auth.html", register=False)

@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("main.home"))

@bp.get("/profile")
@login_required
def profile():
    return render_template("profile.html")
