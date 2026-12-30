import os, secrets
from datetime import timedelta
from flask import g, render_template
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix
from .models import db, User

MESSAGES = {400: "That request was invalid or your form expired. Reload the page and try again.",
    403: "You don’t have access to this page.", 404: "We couldn’t find that page.",
    405: "That action isn’t allowed here.", 409: "That was already changed. Reload and try again.",
    429: "Too many failed attempts. Wait 15 minutes and try again.", 500: "Something went wrong on our side."}

def configure(app, test_config):
    env = os.getenv("APP_ENV", "production")
    key = os.getenv("SECRET_KEY", "")
    weak = len(key) < 32 or key.startswith("change-me")
    if weak and not (test_config or {}).get("TESTING"):
        if env != "development":
            raise RuntimeError("Set SECRET_KEY to at least 32 random characters")
        key = secrets.token_hex(32)  # development only; restarting logs you out
    app.config.update(SECRET_KEY=key or secrets.token_hex(32), SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=env == "production" and not (test_config or {}).get("TESTING"),
        PERMANENT_SESSION_LIFETIME=timedelta(hours=4), MAX_CONTENT_LENGTH=2 * 1024 * 1024)
    if env == "production":
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    @app.before_request
    def nonce():
        g.nonce = secrets.token_urlsafe(16)

    @app.after_request
    def headers(response):
        response.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
            "Referrer-Policy": "same-origin", "Content-Security-Policy":
            f"default-src 'self'; script-src 'self' https://cdnjs.cloudflare.com 'nonce-{g.get('nonce', '')}'; "
            "style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
            "img-src 'self' data:; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"})
        if g.get("user"):
            response.headers["Cache-Control"] = "no-store"
        if env == "production":
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    def page(code):
        return render_template("error.html", code=code, message=MESSAGES.get(code, "Request failed.")), code

    app.register_error_handler(HTTPException, lambda e: page(e.code))

    @app.errorhandler(IntegrityError)
    def conflict(e):
        db.session.rollback()
        return page(409)

    @app.errorhandler(500)
    def crash(e):
        db.session.rollback()
        return page(500)

def make_admin(email):
    user = User.query.filter_by(email=email.lower()).first()
    if not user:
        raise SystemExit("No account with that email")
    user.role = "admin"
    db.session.commit()
    print("Admin role granted")
