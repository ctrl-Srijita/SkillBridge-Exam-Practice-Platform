from datetime import timedelta
from flask import Blueprint, g, render_template
from .auth import login_required
from .models import Attempt, Category, LearnedWord, Task, now
bp = Blueprint("main", __name__)

@bp.get("/")
def home():
    return render_template("landing.html", categories=Category.query.all())

@bp.get("/dashboard")
@login_required
def dashboard():
    tests = Attempt.query.filter(Attempt.user_id == g.user.id, Attempt.submitted.isnot(None)).order_by(Attempt.submitted).all()
    tasks = Task.query.filter_by(user_id=g.user.id).all()
    days = {t.submitted.date() for t in tests} | {t.completed_at.date() for t in tasks if t.completed_at}
    day = now().date()
    if day not in days:
        day -= timedelta(1)
    streak = 0
    while day in days:
        streak, day = streak + 1, day - timedelta(1)
    best = {}
    for t in tests:
        best[t.category_id] = max(t.percent, best.get(t.category_id, 0))
    # untried categories first, then weakest scores
    weakest = sorted(Category.query.all(), key=lambda c: best.get(c.id, -1))[:3]
    return render_template("dashboard.html", tests=tests, streak=streak,
        recommended=[(c, best.get(c.id)) for c in weakest],
        subjects=[(c.name, round(sum(x) / len(x)), len(x)) for c in Category.query.all()
                  if (x := [t.percent for t in tests if t.category_id == c.id])],
        week=[(d.strftime("%a"), sum(t.submitted.date() == d for t in tests)
               + sum(bool(t.completed_at) and t.completed_at.date() == d for t in tasks))
              for d in (now().date() - timedelta(i) for i in range(6, -1, -1))],
        learned=LearnedWord.query.filter_by(user_id=g.user.id).count(),
        average=round(sum(t.percent for t in tests) / len(tests)) if tests else 0,
        done=sum(bool(t.completed_at) for t in tasks), total=len(tasks),
        pending=sorted((t for t in tasks if not t.completed_at), key=lambda t: (t.due is None, t.due or day))[:5],
        chart=[{"x": t.submitted.strftime("%d %b"), "y": t.percent} for t in tests[-10:]])
