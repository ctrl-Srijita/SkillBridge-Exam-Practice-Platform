import pytest
from app import create_app
from app.auth import admin_required
from app.security import make_admin
from test_app import app, post, user

def test_roles_headers_errors(app):
    app.add_url_rule("/probe", "probe", admin_required(lambda: "ok"))
    c = user(app, "a@x.com")
    assert c.get("/probe").status_code == 403
    with app.app_context():
        make_admin("a@x.com")
    assert c.get("/probe").data == b"ok"
    r = c.get("/missing")
    assert r.status_code == 404 and b"find that page" in r.data
    assert "nonce-" in r.headers["Content-Security-Policy"] and r.headers["X-Frame-Options"] == "DENY"

def test_rate_limit_and_expiry(app):
    c = user(app, "a@x.com")
    with c.session_transaction() as s:
        s["at"] = 0
    assert c.get("/dashboard").status_code == 302
    for _ in range(5):
        assert post(c, "/login", email="a@x.com", password="wrong-pass").status_code == 200
    assert post(c, "/login", email="a@x.com", password="password123").status_code == 429

def test_secret_key_required(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SECRET_KEY", "short")
    with pytest.raises(RuntimeError):
        create_app()
