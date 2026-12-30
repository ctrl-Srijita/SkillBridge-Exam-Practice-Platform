from flask import Blueprint, g, redirect, render_template, request, url_for
from .auth import login_required
from .models import db, Attempt, Category, LearnedWord, Word, now
bp = Blueprint("language", __name__, url_prefix="/english")

@bp.get("/")
@login_required
def index():
    show = request.args.get("show", "unlearned")
    words = Word.query.filter_by(archived=False).order_by(Word.term).all()
    learned = {r.word_id for r in LearnedWord.query.filter_by(user_id=g.user.id)}
    learned &= {w.id for w in words}
    grammar = Category.query.filter_by(name="English Grammar").first()
    history = Attempt.query.filter(Attempt.user_id == g.user.id, Attempt.category_id == grammar.id,
        Attempt.submitted.isnot(None)).order_by(Attempt.submitted.desc()).limit(5).all()
    return render_template("english.html", show=show, learned=learned, total=len(words), grammar=grammar,
        history=history, daily=words[now().toordinal() % len(words)] if words else None,
        words=[w for w in words if show == "all" or (w.id in learned) == (show == "learned")])

@bp.post("/<int:wid>/toggle")
@login_required
def toggle(wid):
    db.get_or_404(Word, wid)
    row = db.session.get(LearnedWord, (g.user.id, wid))
    if row:
        db.session.delete(row)
    else:
        db.session.add(LearnedWord(user_id=g.user.id, word_id=wid))
    db.session.commit()
    show = request.args.get("show")
    return redirect(url_for(".index", show=show if show in ("all", "learned") else "unlearned"))
