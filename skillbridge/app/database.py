import os, sqlite3
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from flask import current_app
from flask_migrate import upgrade
from .content import load_content
from .models import db, seed, SeedLog

def backup_before_upgrade():
    path = db.engine.url.database
    if db.engine.name != "sqlite" or not path or not os.path.isfile(path):
        return
    ext = current_app.extensions["migrate"]
    head = ScriptDirectory.from_config(ext.migrate.get_config()).get_current_head()
    with db.engine.connect() as conn:
        current = MigrationContext.configure(conn).get_current_revision()
    if current != head:
        with sqlite3.connect(path) as src, sqlite3.connect(f"{path}.before-{head}") as copy:
            src.backup(copy)

def init_db():
    backup_before_upgrade()
    upgrade()
    if not db.session.get(SeedLog, "content-v1"):  # seed only once
        seed()
        load_content()
        db.session.add(SeedLog(name="content-v1"))
        db.session.commit()
