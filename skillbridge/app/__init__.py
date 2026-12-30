import os, secrets
from flask import Flask, abort, request, session
from dotenv import load_dotenv
from flask_migrate import Migrate
import click
from .database import init_db
from .security import configure, make_admin
from .models import db

def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__)
    url = os.getenv("DATABASE_URL", "sqlite:///skillbridge.db").replace("postgres://", "postgresql://", 1)
    app.config["SQLALCHEMY_DATABASE_URI"] = url
    app.config.update(test_config or {})
    configure(app, test_config)
    db.init_app(app)

    def csrf_token():
        return session.setdefault("csrf", secrets.token_hex(16))
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method == "POST":
            sent = request.form.get("csrf") or request.headers.get("X-CSRF")
            if not sent or sent != session.get("csrf"):
                abort(400)

    from .auth import bp as auth
    from .main import bp as main
    from .exams import bp as exams
    from .tasks import bp as tasks
    from .language import bp as language
    for bp in (auth, main, exams, tasks, language):
        app.register_blueprint(bp)
    Migrate(app, db, directory=os.path.join(os.path.dirname(app.root_path), "migrations"))
    app.cli.command("init-db")(init_db)
    app.cli.command("make-admin")(click.argument("email")(make_admin))
    return app
