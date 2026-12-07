import random
from modules.text_cleaner import shorten
from modules.notes_generator import make_answer, sections_to_md
from modules.exam_config import MIXED_PATTERN, DEFAULT_WEIGHTS
from modules.matching import contains_term, blank_term

# The order questions appear in a paper: MCQs first, theory last
KIND_ORDER = ["mcq", "define", "short", "long"]
# The lists inside a topic's content (used to measure how much we found about a topic)
LIST_KEYS = ["explanation", "steps", "example", "applications", "advantages", "disadvantages"]


def content_size(content):
    """How much we found about a topic: the definition plus every listed item."""
    return 1 + sum(len(content.get(key, [])) for key in LIST_KEYS)


# ---------------------------------------------------------------- how many of each question?
def question_mix(config):
    """How many MCQ, short and long questions to make (every pattern except the mock paper)."""
    if config["manual_mix"]:                       # the user typed the numbers
        return config["manual_mix"]
    total = config["num_quiz"]
    if config["pattern"] == "MCQ Based Exam":
        return total, 0, 0
    if config["pattern"] == "Interview Preparation":
        return 0, total, 0
    mcq = round(total * 0.4)                       # University / Custom: 40% MCQ, 30% short, rest long
    short = round(total * 0.3)
    return mcq, short, total - mcq - short


def fit_to_total(counts, marks, total, auto):
    """Add or remove questions of the automatic types until the marks add up to the total."""
    def used():
        return sum(counts[kind] * marks[kind] for kind in counts)

    while used() > total:                                    # too many marks: remove the biggest question
        removable = [kind for kind in auto if counts[kind] > 0]
        if not removable:
            break
        counts[max(removable, key=lambda kind: marks[kind])] -= 1
    while used() < total:                                    # marks left: add the biggest question that fits
        fits = [kind for kind in auto if marks[kind] <= total - used()]
        if not fits:
            break
        counts[max(fits, key=lambda kind: marks[kind])] += 1
    return counts


def plan_mock_paper(config):
    """Mock paper: how many questions of each type, so that the marks add up to the total.
    Numbers the user typed are kept exactly; the app fills in the rest."""
    paper = config["paper"]
    marks = config["marks_each"]
    types = paper["types"] or ["mcq", "define", "long"]       # nothing chosen: use a sensible default
    counts = {kind: int(paper["counts"].get(kind, 0)) for kind in types}

    auto = [kind for kind in types if counts[kind] == 0]      # types the user left at 0
    remaining = paper["total"] - sum(counts[kind] * marks[kind] for kind in types)
    if auto and remaining > 0:
        weight_sum = sum(DEFAULT_WEIGHTS[kind] for kind in auto)
        for kind in auto:                                     # share the remaining marks by weight
            share = remaining * DEFAULT_WEIGHTS[kind] / weight_sum
            counts[kind] = round(share / marks[kind])
        counts = fit_to_total(counts, marks, paper["total"], auto)
    return counts


def build_plan(config):
    """The ordered list of question kinds for the quiz."""
    if config["pattern"] == MIXED_PATTERN:
        counts = plan_mock_paper(config)
        plan = []
        for kind in KIND_ORDER:
            plan += [kind] * counts.get(kind, 0)
        return plan
    mcq, short, long = question_mix(config)
    return ["mcq"] * int(mcq) + ["short"] * int(short) + ["long"] * int(long)


# ---------------------------------------------------------------- MCQ
def mcq_ready(topic, contents):
    """True if the topic has a real definition: a full sentence that starts with the topic name
    (within the first 35 characters) and is not a 'Label: text' line.
    Only such topics can be used for MCQs."""
    content = contents[topic]
    sentence = content["definition"]
    return (bool(content["has_definition"])
            and len(sentence.split()) >= 6
            and contains_term(sentence[:35], topic)
            and ":" not in sentence[:40])


def unique_definitions(topics, contents):
    """Keep only the first topic for each definition sentence, so two topics never share one."""
    seen, kept = set(), []
    for topic in topics:
        key = " ".join(contents[topic]["definition"].lower().split())[:80]
        if key in seen:
            continue
        seen.add(key)
        kept.append(topic)
    return kept


def make_mcq(topic, contents, marks):
    """One MCQ: the topic's own definition is correct; definitions of OTHER topics are wrong.
    Returns None if there are not enough good definitions to build four options."""
    ready = unique_definitions([t for t in contents if mcq_ready(t, contents)], contents)
    if topic not in ready:
        return None

    correct_text = shorten(contents[topic]["definition"], 120)
    wrong = []
    for other in ready:
        if other == topic:
            continue
        sentence = shorten(contents[other]["definition"], 120)
        if contains_term(sentence, topic):                    # it also talks about our topic
            continue
        if contains_term(correct_text, other):                # the right answer talks about that topic
            continue
        if not contains_term(sentence[:35], other):           # its own name must be visible to blank out
            continue
        wrong.append((other, sentence))
    if len(wrong) < 3:                                        # need 3 wrong options + 1 right
        return None

    chosen = random.sample(wrong, 3)
    options = [blank_term(sentence, name) for name, sentence in chosen]
    right_text = blank_term(correct_text, topic)
    options.append(right_text)
    random.shuffle(options)
    labelled = [f"{'ABCD'[i]}. {text}" for i, text in enumerate(options)]
    return {"type": "MCQ", "marks": marks,
            "question": f"Which of the following describes {topic}?",
            "options": labelled, "answer": labelled[options.index(right_text)]}


# ---------------------------------------------------------------- the other question makers
def make_define(topic, content, config):
    """A definition question: 'Define X.'"""
    return {"type": "Define", "marks": config["marks_each"]["define"],
            "question": f"Define {topic}.",
            "answer": shorten(content["definition"], 260)}


def make_short(topic, content, config):
    marks = config["marks_each"]["short"]
    if config["pattern"] == "Interview Preparation":
        return {"type": "Short", "marks": marks, "question": f"In one line, what is {topic}?",
                "answer": shorten(content["definition"], 140)}
    sections = make_answer(topic, content, marks, "University Exam")
    return {"type": "Short", "marks": marks, "question": f"Write a short note on {topic}.",
            "answer": sections_to_md(sections)}


def make_long(topic, content, config):
    marks = config["marks_each"]["long"]
    sections = make_answer(topic, content, marks, "University Exam")
    return {"type": "Long", "marks": marks,
            "question": f"Explain {topic} in detail with an example and applications.",
            "answer": sections_to_md(sections)}


# ---------------------------------------------------------------- the whole quiz
def choose_pools(topics, contents, config):
    """Which topics suit which kind of question.
    MCQ and definition questions need real definitions (never two topics with the same one);
    notes questions need the most content. The student's important topics always come first."""
    focus = [name.lower() for name in config["focus_topics"]]
    ready = unique_definitions([t for t in topics if mcq_ready(t, contents)], contents)
    defined = unique_definitions([t for t in topics if contents[t]["has_definition"]], contents) or topics
    rich = sorted(topics, key=lambda t: (t.lower() not in focus, -content_size(contents[t])))
    return {"mcq": ready or defined, "define": defined, "short": rich, "long": rich}


def next_unused(pool, used):
    """The first topic in the pool that has not been asked yet (None if all were asked)."""
    for topic in pool:
        if topic not in used:
            return topic
    return None


def pick_note_topic(pool, asked_notes):
    """A topic for a notes question: a fresh one if possible, otherwise start the list again."""
    topic = next_unused(pool, asked_notes)
    if topic is None:
        topic = pool[len(asked_notes) % len(pool)]
    asked_notes.append(topic)
    return topic


def make_quiz(topics, contents, config):
    """Build the quiz. An MCQ topic is used once. A definition question prefers a topic that has not been
    asked yet, but may reuse an MCQ topic. If nothing suits, the slot becomes a short note with the same marks."""
    pools = choose_pools(topics, contents, config)
    marks = config["marks_each"]
    asked_mcq, asked_define, asked_notes = [], [], []
    quiz = []
    for kind in build_plan(config):
        question = None
        if kind == "mcq":
            topic = next_unused(pools["mcq"], asked_mcq)
            if topic is not None:
                asked_mcq.append(topic)
                question = make_mcq(topic, contents, marks["mcq"])
        elif kind == "define":
            pool = pools["define"]
            fresh = [t for t in pool if t not in asked_mcq and t not in asked_define]
            topic = fresh[0] if fresh else next_unused(pool, asked_define)
            if topic is not None:
                asked_define.append(topic)
                question = make_define(topic, contents[topic], config)
        elif kind == "short":
            topic = pick_note_topic(pools["short"], asked_notes)
            question = make_short(topic, contents[topic], config)
        else:
            topic = pick_note_topic(pools["long"], asked_notes)
            question = make_long(topic, contents[topic], config)

        if question is None:                            # no fresh MCQ or definition possible
            topic = pick_note_topic(pools["short"], asked_notes)
            question = make_short(topic, contents[topic], config)
            question["marks"] = marks[kind]             # keep the paper's total marks unchanged
        quiz.append(question)
    return quiz


def quiz_to_md(quiz):
    lines = []
    for number, q in enumerate(quiz, 1):
        lines += [f"**Q{number}. [{q['type']} - {q['marks']} mark(s)] {q['question']}**", ""]
        if q["type"] == "MCQ":
            lines += [f"- {option}" for option in q["options"]] + [""]
            lines += [f"Answer: {q['answer']}", ""]
        else:
            lines += [q["answer"], ""]
    return "\n".join(lines)
