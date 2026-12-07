import re
from modules.ai_helper import ask_json
from modules.text_cleaner import is_heading, is_noise_line, ends_unfinished, join_lines
from modules.matching import contains_term, term_pattern

LIST_KEYS = ["explanation", "steps", "example", "applications", "advantages", "disadvantages"]
# Clear defining wording: 'X is a ...', 'X refers to ...'.
DEFINITION_STRONG = [" is a ", " is an ", " is the ", " refers to", " refer to",
                     " means ", " are a ", " are the "]
# Softer wording: 'SGD aims to ...'. Only accepted when the sentence STARTS with the topic.
DEFINITION_WEAK = [" aims to ", " is used ", " are used ", " works by ", " relies on ",
                   " is particularly ", " is widely ", " combines ", " computes ", " is ", " are "]
# A first sentence that starts like this is not a definition
WEAK_START = ("for example", "for instance", "example", "note", "e.g", "figure", "table",
              "however", "moreover", "this ", "these ", "it ", "they ", "also", "but ", "and ",
              "specifically", "in other words", "in these", "instead")
# Words that tell us what kind of sentence this is
CUES = {
    "example": ["for example", "for instance", "e.g."],
    "applications": ["used in", "used for", "application"],
    "advantages": ["advantage", "benefit", "improves", "helps"],
    "disadvantages": ["disadvantage", "limitation", "drawback", "cannot"],
}
STEP_PATTERN = re.compile(r"^\d+[.)]\s+\S")           # '1. Define the end product'

# A topic needs at least this many pieces of content (definition + 2 more) to be worth showing.
MIN_CONTENT = 3

PROMPT = """You are helping a student study. Using ONLY the context below, write
exam-ready content about the topic "{topic}" at {difficulty} level.
Write in your own words. Keep every item short.

Return ONLY a JSON object with these keys:
definition (one or two sentences),
explanation (list of 3 to 8 short points),
steps (list of steps, only if the topic is a process; otherwise an empty list),
example (list of 1 or 2 short examples),
applications (list of 2 to 5 items),
advantages (list of 2 to 4 items),
disadvantages (list of 0 to 3 items).
Use an empty list when the context does not cover a key.

Context:
{context}
"""


def name_variants(topic):
    """Other ways the notes may write the same name: 'Out-of-Vocabulary', 'OOV', 'BoW'."""
    variants = [topic, topic.replace(" ", "-"), topic.replace(" ", "")]
    words = topic.split()
    if len(words) >= 3:
        variants.append("".join(w[0] for w in words).upper())        # Out of Vocabulary -> OOV
    return variants


def find_related(topic, sentences, limit):
    """Sentences that talk about the topic.
    First choice: sentences containing the topic name (any usual spelling) as whole words.
    Second choice: sentences containing nearly all of the topic's main words (names of 2+ words only)."""
    for variant in name_variants(topic):
        exact = [s for s in sentences if contains_term(s, variant)]
        if exact:
            return exact[:limit]

    words = [w for w in topic.lower().split() if len(w) > 3]    # ignore tiny words like 'of'
    if len(words) < 2:
        return []                       # one loose word (e.g. 'vocabulary') matches unrelated text
    # every distinctive word must appear (all but one for long names), or loose matches
    # like 'machine translation' would be used for 'Rule Based Machine Translation'
    needed = len(words) if len(words) <= 3 else len(words) - 1
    close = [s for s in sentences if sum(contains_term(s, w) for w in words) >= needed]
    return close[:limit]


def tidy_lines(lines):
    """Remove bullet signs and join lines that the PDF broke in the middle of a sentence."""
    return join_lines(lines)


def usable_line(line):
    """False for lines that cannot stand alone: labels ('Example 1:'), formulas, and pieces that
    start in the middle of a bracket or sentence (') is the simplest way', ', not the entire history')."""
    text = line.strip()
    if not text or text.endswith(":") or is_noise_line(text):
        return False
    if not (text[0].isupper() or text[0].isdigit() or text[0] in "\"'(\u201c\u2018"):
        return False                                          # starts with ) , - or a lower-case word
    if text.count(")") > text.count("("):                     # the opening bracket is missing
        return False
    return True


def section_lines(topic, page_texts, limit):
    """Documents and slides keep a topic's content in the lines UNDER its heading.
    Find every heading that mentions the topic, then collect the lines below it
    until the next heading."""
    found = []
    for page in page_texts or []:
        lines = tidy_lines(page.split("\n"))
        for number, line in enumerate(lines):
            title = line.strip(" :-–•")
            if not contains_term(title, topic):
                continue                                      # this line does not mention the topic
            if not (title.lower() == topic.lower() or number < 2 or is_heading(line)):
                continue                                      # it is a normal sentence, not a heading
            for following in lines[number + 1:]:
                if is_heading(following):                    # next heading: this section ends
                    break
                if not usable_line(following):               # label, formula or cut-off piece
                    continue
                found.append(following if following.endswith((".", "?", "!", '."', '?"')) else following + ".")
                if len(found) >= limit:
                    return found
    return found


def fingerprint(text):
    """A short key used to spot the same sentence twice."""
    return " ".join(text.lower().replace(".", "").split())[:60]


def gather_context(topic, sentences, page_texts, limit):
    """All the text we have about a topic: matching sentences plus the lines of its sections.
    Noise (labels, captions) and repeats are removed."""
    candidates = find_related(topic, sentences, limit) + section_lines(topic, page_texts, limit)
    context, seen = [], set()
    for line in candidates:
        key = fingerprint(line)
        if key in seen or is_noise_line(line) or not usable_line(line):
            continue
        seen.add(key)
        context.append(line)
    return context[:limit + 8]


def fix_subject(topic, sentence):
    """'is a variant of ...' lost its subject (the slide had a symbol there): put the topic name back."""
    words = sentence.split()
    if words and words[0].lower() in ("is", "are", "refers", "means"):
        return topic + " " + sentence
    # 'Allocation (LDA) is an ...': the start of the name was lost, so begin with the short name
    match = re.match(r"^\S+(?:\s\S+)?\s*\(\s*" + re.escape(topic) + r"\s*\)\s*(.*)$", sentence, re.I)
    if match and match.group(1):
        return topic + " " + match.group(1)
    return sentence


def is_definition_for(topic, sentence, wording, latest_start):
    """True if the sentence defines the topic: it is not a label or a weak opening,
    the topic appears early (before position `latest_start`), and the defining wording
    comes RIGHT AFTER the topic ('SGD aims to ...', 'RMSprop (...) is an ...')."""
    lower = sentence.lower()
    if lower.startswith(WEAK_START) or ":" in sentence[:40]:
        return False
    if re.search(r"\b(this|these|such)\b", lower):         # 'is the simplest way to achieve this': points at an earlier sentence
        return False
    for match in term_pattern(topic).finditer(sentence):      # the name may appear several times
        if match.start() > latest_start:
            break
        after = sentence[match.end(): match.end() + 45]       # the words right after the topic
        positions = [after.lower().find(word) for word in wording if word in after.lower()]
        if positions:
            between = re.sub(r"\([^)]*\)", "", after[:min(positions)])   # ignore '(BoW)'
            if not re.search(r"[A-Z0-9]", between):           # no other name or number in between
                return True
    return False


def trim_glued_start(topic, sentence):
    """'The main methods Word2vec Glove 1.Word2vec Word2Vec is one of ...': a list heading got glued in front.
    Start at the last place where the topic begins the real sentence."""
    best = None
    for match in term_pattern(topic).finditer(sentence):
        if match.start() > 0 and sentence[:match.start()].split()[-1:] and match.start() > 25:
            rest = sentence[match.end(): match.end() + 45].lower()
            if any(word in rest for word in DEFINITION_STRONG + [" is one of ", " are one of "]):
                best = match.start()
    if best and not sentence[:best].rstrip().endswith((".", "!", "?")):
        return sentence[best:]
    return sentence


def pick_definition(topic, context):
    """Choose the best sentence to use as the definition.
    Returns (sentence, True if it really is a definition, the original line it came from)."""
    for original in context:                                  # 1) 'Topic is a ...', 'Topic refers to ...'
        sentence = trim_glued_start(topic, fix_subject(topic, original))
        if is_definition_for(topic, sentence, DEFINITION_STRONG, 70):
            return sentence, True, original
    for original in context:                                  # 2) 'Topic aims to ...' (must start the sentence)
        sentence = trim_glued_start(topic, fix_subject(topic, original))
        if is_definition_for(topic, sentence, DEFINITION_WEAK, 25):
            return sentence, True, original
    named = [o for o in context if contains_term(o, topic) and not o.lower().startswith(WEAK_START)
             and len(o.split()) >= 6 and not re.search(r"\b\d\.\w", o)]   # 3) a full sentence that names the topic
    for original in named:                                    #    best: the topic is the subject (near the start)
        match = term_pattern(topic).search(original)
        if match and match.start() <= 40 and " or " not in original[:match.end() + 6]:
            return original, False, original
    for original in named:                                    #    next best: not just one name in a list ('A or B ...')
        match = term_pattern(topic).search(original)
        if match and " or " not in original[max(0, match.start() - 6):match.end() + 6]:
            return original, False, original
    if named:
        return named[0], False, named[0]
    for original in context:                                  # 4) any full sentence from its section
        if len(original.split()) >= 6 and not original.lower().startswith(WEAK_START):
            return original, False, original
    return context[0], False, context[0]


def content_size(content):
    """How much we found about a topic: the definition plus every listed item."""
    return 1 + sum(len(content[key]) for key in LIST_KEYS)


def build_with_ai(topic, sentences, page_texts, difficulty):
    related = gather_context(topic, sentences, page_texts, 15)
    if not related:
        return None
    prompt = PROMPT.format(topic=topic, difficulty=difficulty,
                           context=" ".join(related)[:5000])
    data = ask_json(prompt)
    if not isinstance(data, dict) or not data.get("definition"):
        return None
    content = {"definition": str(data["definition"]), "has_definition": True}
    for key in LIST_KEYS:
        value = data.get(key, [])
        value = value if isinstance(value, list) else [value]
        content[key] = [str(v) for v in value]
    return content


def build_with_rules(topic, sentences, page_texts):
    context = gather_context(topic, sentences, page_texts, 20)
    if not context:
        return None

    definition, is_real, original = pick_definition(topic, context)
    content = {"definition": definition, "has_definition": is_real}
    for key in LIST_KEYS:
        content[key] = []

    for sentence in context:                                  # sort the rest by what kind of line it is
        if sentence == original:
            continue
        lower = sentence.lower()
        if STEP_PATTERN.match(sentence):                      # numbered lines are steps
            content["steps"].append(re.sub(r"^\d+[.)]\s+", "", sentence))
            continue
        placed = False
        for key, words in CUES.items():
            if any(w in lower for w in words):
                content[key].append(sentence)
                placed = True
                break
        if not placed:                                        # no cue word found
            content["explanation"].append(sentence)
    return content


def build_content(topic, sentences, config, page_texts=None):
    """Use the AI if it is on (and works), otherwise use the simple rules.
    A topic with almost no content is dropped (returns None), unless the student marked it important."""
    if config["use_ai"]:
        content = build_with_ai(topic, sentences, page_texts, config["difficulty"])
        if content:
            return content
    content = build_with_rules(topic, sentences, page_texts)
    important = topic.lower() in [name.lower() for name in config["focus_topics"]]
    if content and content_size(content) < MIN_CONTENT and not important:
        return None
    return content
