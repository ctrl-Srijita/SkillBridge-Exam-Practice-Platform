"""Idempotent content loader and safe upgrade for existing databases."""
import zlib
from .models import db, Category, Question, Word

PY, JA, SQ, CF, DS, QA, LR, EG = ("Python Programming", "Java Programming", "SQL", "Computer Fundamentals",
    "Data Structures and Algorithms", "Quantitative Aptitude", "Logical Reasoning", "English Grammar")
LEVEL = {"B": "Beginner", "I": "Intermediate", "A": "Advanced"}

# topic|level|question|right;wrong;wrong;wrong|explanation
BANK = {
PY: """Operators|B|What is 7 // 2?|3;3.5;4;1|// is floor division.
Functions|I|What does a function without return give back?|None;0;False;An empty string|Python returns None implicitly.
Collections|B|Which type stores unique values only?|set;list;tuple;str|A set discards duplicates.
Functions|A|When is a default argument value evaluated?|When the function is defined;On every call;On first import of the caller;When the argument is passed|Defaults are evaluated once, at definition.""",
JA: """Basics|B|Which method starts a Java application?|main;start;run;init|The JVM calls public static void main.
OOP|B|Which keyword creates an object?|new;this;class;create|new allocates an instance.
Strings|I|What compares two String contents?|equals();==;=;compare()|== compares references.
Collections|I|Which collection rejects duplicates?|HashSet;ArrayList;LinkedList;ArrayDeque|A Set holds unique elements.""",
SQ: """Queries|B|Which keyword removes duplicate rows from a result?|DISTINCT;UNIQUE;GROUP;FILTER|SELECT DISTINCT returns each row once.
Constraints|B|Which key uniquely identifies a row?|Primary key;Foreign key;Sort key;Check|A primary key is unique and not null.
NULL|I|How do you test for NULL?|IS NULL;= NULL;== NULL;LIKE NULL|Comparing with = NULL is never true.
Aggregates|I|What does COUNT(column) skip?|NULL values;Zeros;Duplicates;Empty strings in every database|COUNT(column) counts non-null values.""",
CF: """Hardware|B|Which part executes instructions?|CPU;Monitor;Power supply;Keyboard|The CPU runs program instructions.
Numbers|B|Binary 1010 in decimal is?|10;8;12;5|8 + 2 = 10.
Networking|I|What does DNS translate?|Domain names to IP addresses;IP addresses to MAC addresses;Text to binary;Files to packets|DNS resolves names to addresses.
Operating systems|I|What is needed for a deadlock besides mutual exclusion, hold and wait, and no preemption?|Circular wait;Paging;Starvation;Caching|These four are the Coffman conditions.""",
DS: """Queues|B|Which structure is FIFO?|Queue;Stack;Tree;Set|First in, first out.
Arrays|B|Time to read an array element by index?|O(1);O(n);O(log n);O(n²)|The address is computed directly.
Sorting|I|Worst-case time of merge sort?|O(n log n);O(n²);O(n);O(log n)|It always halves and merges linearly.
Hashing|A|Worst-case lookup in a hash table with chaining?|O(n);O(1);O(log n) in every case;O(n²)|All keys may collide into one chain.""",
QA: """Averages|B|Average of 4, 8 and 12?|8;6;10;12|24 ÷ 3 = 8.
Profit and loss|B|Cost 80, selling price 100. Profit percent?|25%;20%;80%;15%|20 ÷ 80 = 25%.
Time and work|I|A takes 6 days, B takes 3. Together?|2 days;4.5 days;9 days;1 day|1/6 + 1/3 = 1/2 per day.
Interest|I|Simple interest on 1000 at 5% for 3 years?|150;50;157.63;300|1000 × 0.05 × 3 = 150.""",
LR: """Series|B|Next: 3, 9, 27, 81, ?|243;162;108;324|Each term is multiplied by 3.
Coding|B|If CAT is DBU, then DOG is?|EPH;CNF;EPG;FQI|Each letter shifts forward by one.
Directions|I|Facing north, turn right twice, then left once. Facing?|East;West;South;North|North, east, south, then east.
Relations|I|Ravi's father's only daughter is Meena. Meena is Ravi's?|Sister;Mother;Aunt;Cousin|His father's daughter is his sister.""",
EG: """Tenses|B|By 2030, she ___ here for ten years.|will have worked;works;has worked;worked|Future perfect describes duration up to a future point.
Tenses|I|I ___ TV when you called.|was watching;am watching;have watched;watch|Past continuous for an interrupted action.
Articles|B|She plays ___ violin.|the;a;an;no article|Instruments usually take "the".
Articles|I|He goes to ___ university near home.|a;an;the only;no article|University starts with a consonant sound.
Prepositions|B|The meeting is ___ Monday.|on;in;at;by the|Days take "on".
Prepositions|I|She is good ___ maths.|at;in the;on;for|The idiom is "good at".
Subject-verb agreement|B|Each of the students ___ a book.|has;have;are having;were|"Each" is singular.
Subject-verb agreement|I|Neither the teacher nor the pupils ___ ready.|were;was;is;has been|The verb agrees with the nearer subject.
Sentence correction|I|Choose the correct sentence.|He doesn't like tea.;He don't like tea.;He doesn't likes tea.;He not like tea.|"Does not" takes the base verb.
Sentence correction|I|Choose the correct sentence.|She is taller than I am.;She is more taller than me.;She is tallest than me.;She is tall than me.|Use one comparative form with "than".
Error detection|I|Which part is wrong: "The news are very good"?|are;The news;very;good|"News" is singular, so use "is".
Error detection|A|Which part is wrong: "I look forward to meet you"?|meet;I look;forward;you|"Look forward to" takes an -ing form.
Sentence formation|B|Choose the correct word order.|She always drinks milk.;Always she drinks milk not.;She drinks always milk.;Drinks she always milk.|Frequency adverbs go before the main verb.
Sentence formation|I|Choose the correct indirect question.|Do you know where he lives?;Do you know where does he live?;Do you know where lives he?;Do you know he lives where?|Indirect questions use statement order.""",
}

# word|meaning|synonym|antonym|example
WORDS = """abundant|more than enough|plentiful|scarce|The region has abundant rainfall.
accurate|free from mistakes|precise|wrong|Keep accurate records.
adapt|change to suit conditions|adjust|resist|New staff adapt quickly.
ambiguous|having more than one meaning|unclear|clear|The reply was ambiguous.
benefit|an advantage|gain|drawback|Practice has a clear benefit.
brief|short in length|concise|lengthy|Give a brief summary.
candid|honest and direct|frank|evasive|She gave candid feedback.
cautious|careful to avoid risk|wary|reckless|Be cautious with deadlines.
collaborate|work together|cooperate|compete|Teams collaborate on the design.
competent|able to do a job well|capable|inept|He is a competent developer.
confident|sure of your ability|assured|doubtful|She sounded confident.
consistent|staying the same over time|steady|erratic|Consistent study works.
crucial|extremely important|vital|trivial|Testing is crucial.
decline|become smaller or refuse|decrease|increase|Sales began to decline.
diligent|hard-working and careful|industrious|lazy|A diligent student revises often.
efficient|working without waste|productive|wasteful|This loop is efficient.
eloquent|fluent and persuasive|articulate|inarticulate|He made an eloquent speech.
enhance|improve|boost|worsen|Examples enhance understanding.
essential|absolutely necessary|indispensable|optional|Sleep is essential.
evaluate|judge the value of|assess|ignore|Evaluate both options.
flexible|able to change easily|adaptable|rigid|We offer flexible hours.
genuine|real, not fake|authentic|fake|Her interest was genuine.
gratitude|thankfulness|appreciation|ingratitude|He expressed his gratitude.
hinder|make progress difficult|obstruct|help|Noise can hinder focus.
humble|not proud|modest|arrogant|The winner stayed humble.
imply|suggest without saying|hint|state|Her tone may imply doubt.
inevitable|certain to happen|unavoidable|avoidable|Change is inevitable.
initiative|readiness to act first|drive|passivity|He showed initiative.
meticulous|very careful about detail|thorough|careless|She keeps meticulous notes.
obsolete|no longer used|outdated|current|The tool is now obsolete.
optimistic|expecting good results|hopeful|pessimistic|I am optimistic about the test.
persevere|keep trying|persist|quit|Persevere with hard problems.
prompt|done without delay|quick|slow|Thanks for the prompt reply.
reliable|able to be trusted|dependable|unreliable|Use a reliable source.
reluctant|unwilling|hesitant|eager|He was reluctant to speak.
resilient|quick to recover|tough|fragile|Resilient teams learn from failure.
significant|large or important|notable|minor|There was significant progress.
tentative|not yet certain|provisional|definite|We set a tentative date.
thrive|grow or do well|flourish|languish|Curious learners thrive.
versatile|able to do many things|all-round|limited|Python is a versatile language."""

def load_content():
    cats = {c.name: c for c in Category.query.all()}
    seen = {" ".join(q.text.lower().split()) + str(q.category_id) + q.options[q.answer] for q in Question.query.all()}
    for name, block in BANK.items():
        for line in block.splitlines():
            topic, level, qtext, opts, why = line.split("|")
            right = opts.split(";")[0]
            if " ".join(qtext.lower().split()) + str(cats[name].id) + right in seen:
                continue
            options = opts.split(";")
            k = zlib.crc32(qtext.encode()) % 4
            options = options[k:] + options[:k]
            db.session.add(Question(category_id=cats[name].id, text=qtext, options=options,
                answer=options.index(right), explanation=why, topic=topic, difficulty=LEVEL[level]))
    terms = {w.term for w in Word.query.all()}
    for line in WORDS.splitlines():
        term, meaning, syn, ant, example = line.split("|")
        if term not in terms:
            db.session.add(Word(term=term, meaning=meaning, synonym=syn, antonym=ant, example=example))
    db.session.commit()
