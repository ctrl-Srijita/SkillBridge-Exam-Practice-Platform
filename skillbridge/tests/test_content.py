from app.database import init_db
from app import create_app
from app.content import load_content
from app.models import Question, Word, Category
from test_app import post, user

def test_content_and_vocabulary(tmp_path):
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        init_db()
        n = Question.query.count(), Word.query.count()
        load_content()
        assert n == (Question.query.count(), Word.query.count())
        for q in Question.query:
            assert len(set(q.options)) == 4 and 0 <= q.answer < 4
        print({c.name: len(c.questions) for c in Category.query}, "words", n[1])
    a, b = user(app, "a@x.com"), user(app, "b@x.com")
    post(a, "/english/1/toggle")
    assert b"1 of 40" in a.get("/english/").data
    assert b"0 of 40" in b.get("/english/").data
