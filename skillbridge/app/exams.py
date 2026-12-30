import random
from datetime import timedelta
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from .auth import login_required
from .models import db, Attempt, Category, Question, now
bp = Blueprint("exams", __name__, url_prefix="/tests")

def own(aid):
    return Attempt.query.filter_by(id=aid, user_id=g.user.id).first_or_404()

def questions(a):
    return a.snapshot  # frozen copy: later edits never change this attempt

def posted(a):
    return {str(i): int(request.form[f"q{i}"]) for i in a.question_ids
            if request.form.get(f"q{i}") in ("0", "1", "2", "3")}

def finish(a, answers):
    a.answers = answers
    a.submitted = min(now(), a.deadline)
    a.correct = sum(answers.get(str(q["id"])) == q["answer"] for q in questions(a))
    a.percent = round(100 * a.correct / len(a.question_ids), 1)
    db.session.commit()

@bp.get("/")
@login_required
def index():
    return render_template("setup.html", categories=Category.query.all())

@bp.post("/start")
@login_required
def start():
    cat = db.session.get(Category, request.form.get("category", type=int) or 0) or abort(404)
    count = request.form.get("count", type=int) or 0
    minutes = request.form.get("minutes", type=int) or 0
    if not (1 <= count <= 50 and 1 <= minutes <= 180 and cat.active):
        abort(400)
    level = request.form.get("difficulty")
    pool = [q for q in cat.active if not level or q.difficulty == level]
    if not pool:
        flash("No questions at that level in this subject yet. Choose another.")
        return redirect(url_for(".index"))
    picked = random.sample(pool, min(count, len(pool)))
    keys = ("id", "text", "options", "answer", "explanation", "topic", "difficulty")
    ids = [q.id for q in picked]
    frozen = [{k: getattr(q, k) for k in keys} for q in picked]
    a = Attempt(user_id=g.user.id, category_id=cat.id, question_ids=ids, snapshot=frozen, deadline=now() + timedelta(minutes=minutes))
    db.session.add(a)
    db.session.commit()
    return redirect(url_for(".take", aid=a.id))

@bp.get("/<int:aid>")
@login_required
def take(aid):
    a = own(aid)
    if not a.submitted and now() >= a.deadline:
        finish(a, a.answers or {})
    if a.submitted:
        return redirect(url_for(".result", aid=a.id))
    # Only text and options reach the browser, never answers.
    safe = [{k: q[k] for k in ("id", "text", "options")} for q in questions(a)]
    return render_template("exam.html", a=a, questions=safe, left=int((a.deadline - now()).total_seconds()))

@bp.post("/<int:aid>/save")
@login_required
def save(aid):
    a = own(aid)
    if a.submitted or now() >= a.deadline:
        abort(409)
    a.answers = posted(a)
    db.session.commit()
    return "", 204

@bp.post("/<int:aid>/submit")
@login_required
def submit(aid):
    a = own(aid)
    if not a.submitted:
        # 5s grace for network delay; later posts only count autosaved answers.
        late = now() > a.deadline + timedelta(seconds=5)
        finish(a, (a.answers or {}) if late else posted(a))
    return redirect(url_for(".result", aid=a.id))

@bp.get("/<int:aid>/result")
@login_required
def result(aid):
    a = own(aid)
    if not a.submitted:
        return redirect(url_for(".take", aid=aid))
    return render_template("result.html", a=a, questions=questions(a),
                           seconds=int((a.submitted - a.started).total_seconds()))
