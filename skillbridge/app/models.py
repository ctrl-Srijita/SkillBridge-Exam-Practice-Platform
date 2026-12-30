from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.engine import Engine
db = SQLAlchemy()

@event.listens_for(Engine, "connect")
def foreign_keys_on(conn, _):
    if type(conn).__module__.startswith("sqlite3"):
        conn.execute("PRAGMA foreign_keys=ON")

now = lambda: datetime.now(timezone.utc).replace(tzinfo=None)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created = db.Column(db.DateTime, default=now)
    role = db.Column(db.String(10), nullable=False, default="student", server_default="student")

class Category(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    questions = db.relationship("Question", backref="category")

    @property
    def active(self):
        return [q for q in self.questions if not q.archived]

class Question(db.Model):
    __table_args__ = (db.CheckConstraint("answer BETWEEN 0 AND 3", name="ck_question_answer"),)
    archived = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.ForeignKey("category.id"), nullable=False)
    text = db.Column(db.Text, nullable=False)
    options = db.Column(db.JSON, nullable=False)
    answer = db.Column(db.Integer, nullable=False)
    explanation = db.Column(db.Text, nullable=False)
    topic = db.Column(db.String(40), nullable=False, default="General")
    difficulty = db.Column(db.String(40), nullable=False, default="Beginner")

class Attempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False, index=True)
    category_id = db.Column(db.ForeignKey("category.id"), nullable=False)
    question_ids = db.Column(db.JSON, nullable=False)
    answers = db.Column(db.JSON, default=dict)
    started = db.Column(db.DateTime, default=now)
    deadline = db.Column(db.DateTime, nullable=False)
    snapshot = db.Column(db.JSON)
    submitted = db.Column(db.DateTime)
    correct = db.Column(db.Integer)
    percent = db.Column(db.Float)
    category = db.relationship(Category)

class Task(db.Model):
    __table_args__ = (db.CheckConstraint("priority IN ('Low','Medium','High')", name="ck_task_priority"),)
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    due = db.Column(db.Date)
    priority = db.Column(db.String(6), default="Medium")
    completed_at = db.Column(db.DateTime)
    created = db.Column(db.DateTime, default=now)

# category|question|right answer;wrong;wrong;wrong|explanation
SEED = """Python Programming|Which type is immutable?|tuple;list;dict;set|Tuples cannot be changed after creation.
Python Programming|What does len([1,[2,3]]) return?|2;3;1;4|The inner list counts as one item.
Java Programming|Which keyword inherits a class?|extends;implements;inherits;super|A class extends another class.
Java Programming|Size of a Java int?|32 bits;16 bits;64 bits;8 bits|int is always 32-bit.
SQL|Which clause filters grouped rows?|HAVING;WHERE;ORDER BY;LIMIT|HAVING applies after GROUP BY.
SQL|Which join keeps every left-table row?|LEFT JOIN;INNER JOIN;CROSS JOIN;RIGHT JOIN|Unmatched right columns become NULL.
Computer Fundamentals|Which memory is volatile?|RAM;ROM;SSD;DVD|RAM loses data without power.
Computer Fundamentals|1 byte equals?|8 bits;4 bits;16 bits;2 bits|A byte is eight bits.
Data Structures and Algorithms|Which structure is LIFO?|Stack;Queue;Heap;Graph|Last in, first out.
Data Structures and Algorithms|Binary search worst case?|O(log n);O(n);O(1);O(n log n)|Each step halves the range.
Quantitative Aptitude|What is 15% of 200?|30;15;35;45|200 × 0.15 = 30.
Quantitative Aptitude|60 km in 45 minutes is what speed?|80 km/h;75 km/h;45 km/h;90 km/h|60 ÷ 0.75 = 80.
Logical Reasoning|Next: 2, 6, 12, 20, ?|30;28;32;24|Differences are 4, 6, 8, 10.
Logical Reasoning|All A are B, all B are C. So?|All A are C;All C are A;No A is C;No B is A|Inclusion is transitive.
English Grammar|She ___ here since 2020.|has lived;lives;is living;lived|Since takes the present perfect.
English Grammar|He is ___ honest man.|an;a;the;no article|Honest starts with a vowel sound."""

def seed():
    if Category.query.first():
        return
    cats = {}
    for i, line in enumerate(SEED.splitlines()):
        name, text, opts, why = line.split("|")
        cat = cats.setdefault(name, Category(name=name))
        opts = opts.split(";")
        shift = i % 4
        cat.questions.append(Question(text=text, options=opts[-shift:] + opts[:-shift] if shift else opts,
                                      answer=shift, explanation=why))
    db.session.add_all(cats.values())
    db.session.commit()

class Word(db.Model):
    archived = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    id = db.Column(db.Integer, primary_key=True)
    term = db.Column(db.String(60), unique=True, nullable=False)
    meaning = db.Column(db.String(200), nullable=False)
    synonym = db.Column(db.String(60), nullable=False)
    antonym = db.Column(db.String(60), nullable=False)
    example = db.Column(db.String(200), nullable=False)

class LearnedWord(db.Model):
    user_id = db.Column(db.ForeignKey("user.id"), primary_key=True)
    word_id = db.Column(db.ForeignKey("word.id"), primary_key=True)
    learned_at = db.Column(db.DateTime, default=now)

class SeedLog(db.Model):
    name = db.Column(db.String(40), primary_key=True)

class Throttle(db.Model):
    key = db.Column(db.String(200), primary_key=True)
    count = db.Column(db.Integer, nullable=False, default=0)
    since = db.Column(db.DateTime, nullable=False, default=now)
