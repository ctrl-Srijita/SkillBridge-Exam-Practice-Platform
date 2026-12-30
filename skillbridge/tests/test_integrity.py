import glob, shutil
from pathlib import Path
import pytest
from app import create_app
from app.database import init_db
from app.models import db, Attempt, LearnedWord, Question, Task, User, Word
from test_app import app, post, user

@pytest.mark.parametrize("old", sorted(glob.glob(str(Path(__file__).parent / "fixtures/*.db"))))
def test_upgrade_keeps_data(old, tmp_path):
    path = tmp_path / "live.db"
    shutil.copy(old, path)
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{path}"})
    with app.app_context():
        init_db()
        assert User.query.one().email == "old@x.com" and Task.query.one().title == "Keep me"
        assert len(Attempt.query.one().snapshot) == 2
        assert LearnedWord.query.count() == (1 if "v2" in old else 0)
        assert (Question.query.count(), Word.query.count()) == (58, 40)
    assert glob.glob(f"{path}.before-*")
    c = app.test_client()
    assert post(c, "/login", email="old@x.com", password="password123").status_code == 302
    assert c.get("/tests/1/result").status_code == 200

def test_history_and_seed_are_stable(app):
    c = user(app, "a@x.com")
    url = post(c, "/tests/start", category=1, count=6, minutes=5).location
    post(c, url + "/submit")
    before = c.get(url + "/result").data
    with app.app_context():
        first, second = Question.query.filter_by(category_id=1).limit(2)
        first.text = "Edited"
        second.archived = True
        db.session.delete(Word.query.first())
        db.session.commit()
        init_db()
        assert (Question.query.count(), Word.query.count()) == (58, 39)
    after = c.get(url + "/result").data
    assert b"Edited" not in after and after.count(b"Correct answer") == 6
