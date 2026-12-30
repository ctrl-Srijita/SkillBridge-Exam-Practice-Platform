from datetime import timedelta
import pytest
from app import create_app
from app.database import init_db
from app.models import db, Attempt, Question, Task, now

@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        init_db()
    return app

def post(c, url, **data):
    with c.session_transaction() as s:
        s["csrf"] = "t"
    return c.post(url, data={"csrf": "t", **data})

def user(app, email):
    c = app.test_client()
    assert post(c, "/register", name="A", email=email, password="password123").status_code == 302
    return c

def test_exam_and_isolation(app):
    a, b = user(app, "a@x.com"), user(app, "b@x.com")
    url = post(a, "/tests/start", category=1, count=2, minutes=5).location
    assert b"explanation" not in a.get(url).data
    with app.app_context():
        right = {f"q{q.id}": q.answer for q in Question.query.filter_by(category_id=1)}
    assert b.get(url).status_code == 404
    post(a, url + "/submit", **right)
    assert b"100.0%" in a.get(url + "/result").data
    assert b"100%" in a.get("/dashboard").data

def test_late_answers_ignored(app):
    a = user(app, "a@x.com")
    url = post(a, "/tests/start", category=1, count=2, minutes=1).location
    with app.app_context():
        db.session.get(Attempt, 1).deadline = now() - timedelta(minutes=1)
        db.session.commit()
    post(a, url + "/submit", q1=0, q2=1)
    with app.app_context():
        assert db.session.get(Attempt, 1).correct == 0

def test_tasks_and_auth(app):
    a, b = user(app, "a@x.com"), user(app, "b@x.com")
    post(a, "/tasks/", title="Revise OOP", priority="High", due="")
    assert post(b, "/tasks/1/delete").status_code == 404
    assert b"Revise OOP" in a.get("/tasks/").data
    post(a, "/tasks/1/delete")
    with app.app_context():
        assert Task.query.count() == 0
    post(a, "/logout")
    assert a.get("/dashboard").status_code == 302
    assert post(a, "/login", email="a@x.com", password="password123").status_code == 302
    assert a.post("/tasks/", data={}).status_code == 400
