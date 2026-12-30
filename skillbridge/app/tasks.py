from datetime import date
from flask import Blueprint, abort, g, redirect, render_template, request, url_for
from .auth import login_required
from .models import db, Task, now
bp = Blueprint("tasks", __name__, url_prefix="/tasks")

def own(tid):
    return Task.query.filter_by(id=tid, user_id=g.user.id).first_or_404()

def fill(task):
    task.title = request.form.get("title", "").strip()[:160]
    task.priority = request.form.get("priority")
    try:
        task.due = date.fromisoformat(request.form["due"]) if request.form.get("due") else None
    except ValueError:
        abort(400)
    if not task.title or task.priority not in ("Low", "Medium", "High"):
        abort(400)

@bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "POST":
        task = Task(user_id=g.user.id)
        fill(task)
        db.session.add(task)
        db.session.commit()
        return redirect(url_for(".index"))
    show = request.args.get("show", "all")
    every = Task.query.filter_by(user_id=g.user.id).order_by(Task.created.desc()).all()
    shown = [t for t in every if show == "all" or bool(t.completed_at) == (show == "completed")]
    return render_template("tasks.html", tasks=shown, show=show, total=len(every),
                           done=sum(bool(t.completed_at) for t in every))

@bp.post("/<int:tid>/<action>")
@login_required
def act(tid, action):
    task = own(tid)
    if action == "edit":
        fill(task)
    elif action == "toggle":
        task.completed_at = None if task.completed_at else now()
    elif action == "delete":
        db.session.delete(task)
    else:
        abort(404)
    db.session.commit()
    return redirect(url_for(".index"))
