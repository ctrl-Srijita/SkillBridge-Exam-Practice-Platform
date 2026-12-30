# SkillBridge
## Run locally (Python 3.10+)
    python -m venv .venv
    source .venv/bin/activate      # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env           # then set SECRET_KEY
    python run.py                  # open http://127.0.0.1:5000
Tables and sample questions are created on first start. Test with `python -m pytest`.

## Deploy (Render)
Push to GitHub, then in Render choose New > Blueprint and pick the repository.
`render.yaml` creates the web service and PostgreSQL, and Render shows the public URL.
Check current free-tier limits (free databases can expire). Never commit `.env`.

## Built
Landing page, accounts, dashboard, timed mock tests, tasks, light/dark theme.

## Not built yet
Full question targets, AI features, content import/export, negative marking, full analytics, admin panel, notifications, . Dates and streaks use UTC.

## Upgrading and security
- Stop the app, keep your `instance/` folder and `.env`, then run `flask --app run init-db` (`python run.py` also does it).
- SQLite is backed up beside the database as `*.before-0002`. To roll back, restore that file and the old code.
- For PostgreSQL, take a `pg_dump` backup first; the automatic backup covers SQLite only.
- Outside `APP_ENV=development`, a 32+ character `SECRET_KEY` is required.
- Grant the admin role with `flask --app run make-admin you@example.com`.
- Logins are limited to 5 failures per account and IP (20 per IP) in 15 minutes. Sessions end after 4 idle hours or 24 hours.
