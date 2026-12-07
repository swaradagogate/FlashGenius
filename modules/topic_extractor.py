import re
import yake
from modules.ai_helper import ask_json
from modules.content_builder import find_related
from modules.text_cleaner import is_heading

# Words that make a phrase a bad topic if it starts or ends with them
IGNORE = {"the", "a", "an", "of", "and", "or", "is", "are", "in", "to", "for", "with",
          "on", "by", "as", "at", "from", "this", "that", "it", "be", "page", "step",
          "example", "using", "based", "figure", "table"}
# Sentence beginnings that are not a real term ("This is a ...", "It is a ...", "And AdaGrad")
BAD_FIRST_WORDS = {"this", "that", "these", "it", "they", "there", "here", "which",
                   "we", "you", "each", "such", "if", "when", "in", "for", "a", "an", "the",
                   "and", "or", "but", "so", "then", "also", "plus", "while", "because",
                   "what", "why", "how", "who", "where", "when", "whose", "whom"}
# A real concept name almost never contains these words ('Building a House', 'Your Project')
NOT_IN_TOPIC = {"a", "an", "your", "my", "our", "you", "we", "i", "his", "her", "their"}
# Words that show a slide title is really a figure caption or a picture label
CAPTION_WORDS = {"snapshot", "graphic", "illustrative", "sample", "screenshot", "screen",
                 "image", "picture", "template", "media", "figure"}
# A title containing one of these words structures the lecture; it is not a concept
STRUCTURE_ANYWHERE = {"description", "previous", "advancements", "improvements", "challenge",
                      "challenges", "summary", "overview"}
# Phrases that show the document is defining something
DEFINING_PHRASES = [" is a ", " is an ", " is the process", " refers to ", " refer to ", " means "]
# Small words that stay lowercase inside a topic name ("Bag of Words")
SMALL_WORDS = {"of", "and", "in", "for", "to", "the", "a", "an"}
# Headings that are not topics
GENERIC_TITLES = {"introduction", "agenda", "overview", "summary", "conclusion", "contents",
                  "outline", "references", "thank you", "thanks", "questions", "recap",
                  "objectives", "motivation", "example", "examples", "exercise", "quiz",
                  "homework", "next", "history", "references and further reading",
                  "best practice", "best practices", "updates", "update"}
# A heading starting with one of these structures the lecture; it is not a concept
STRUCTURE_FIRST_WORDS = {"why", "how", "what", "when", "where", "who", "challenges", "challenge",
                         "comparison", "practical", "limitations", "issues", "problems",
                         "steps", "basics", "key", "common", "important", "need", "working",
                         "difference", "differences", "review", "goal", "goals", "context",
                         "background", "demo", "case", "tips", "unit", "chapter", "module",
                         "lecture", "session", "topic", "part", "example", "examples",
                         "scenario", "understand", "building", "consider", "note", "notes",
                         "activity", "exercise", "discussion", "assignment", "question",
                         "questions", "answer", "solution", "tip", "remember", "best",
                         "advancements", "improvements", "enhancements", "drawbacks", "drawback"}
# "Purpose of X", "Components of X" ... are parts of the topic X, so we keep only X
PREFIXES = ["purpose of", "components of", "benefits of", "advantages of", "disadvantages of",
            "importance of", "role of", "need for", "features of", "characteristics of",
            "types of", "introduction to", "overview of", "concept of", "definition of",
            "meaning of", "working of", "process of", "steps in", "elements of"]
# "Earned Value Management Terms" -> "Earned Value Management"
SUFFIXES = [" terms", " concepts", " basics", " overview", " summary", " fundamentals"]
# A topic never ends with an adjective: 'Optimizer Adaptive' is a table header, not a concept
ADJECTIVE_ENDINGS = {"adaptive", "key", "main", "common", "different", "various", "several", "new",
                     "general", "basic", "simple", "complex", "better", "best", "good", "high", "low",
                     "large", "small", "fast", "slow", "more", "less", "other", "same", "similar"}
# One-word topics that are too general to be useful
GENERIC_SINGLE_WORDS = {"software", "system", "systems", "data", "information", "project",
                        "projects", "process", "processes", "application", "applications",
                        "technology", "management", "benefits", "benefit", "features", "purpose",
                        "components", "importance", "role", "advantages", "characteristics",
                        "example", "examples", "introduction", "overview", "summary", "concept",
                        "concepts", "definition", "focus", "considerations", "comparison",
                        "cost", "costs", "scope", "time", "risk", "risks", "quality", "schedule",
                        "budget", "performance", "updates", "update", "resources", "resource",
                        "plan", "planning", "estimate", "estimates", "analysis", "control",
                        "monitoring", "reports", "report", "team", "teams", "work", "tools",
                        "techniques", "methods", "method", "requirements", "changes", "change",
                        "illustration", "merits", "demerits", "advantages", "disadvantages",
                        "limitations", "features", "algorithm", "algorithms", "model", "models",
                        "distribution", "distributions", "function", "functions", "value", "values",
                        "type", "types", "order", "level", "form", "number", "case", "result",
                        "results", "step", "steps", "word", "words", "text", "sentence", "sentences",
                        "input", "output", "layer", "layers", "feature", "approach", "approaches"}


def tidy_topic(topic):
    """Give every topic the same capital letters: 'back propagation algorithm' -> 'Back Propagation Algorithm'.
    Trailing dots and commas are removed first."""
    topic = topic.strip(" .,:;–-")
    words = []
    for index, word in enumerate(topic.split()):
        if word.isupper():                                   # acronyms such as TF-IDF or POS stay as they are
            words.append(word)
        elif word.lower() in SMALL_WORDS and index > 0:      # 'of', 'and' ... stay lowercase
            words.append(word.lower())
        else:
            words.append(word[0].upper() + word[1:])         # capital first letter, rest untouched
    return " ".join(words)


def strip_prefix(title):
    """'Purpose of Functional Specifications' -> 'Functional Specifications'."""
    lower = title.lower()
    for prefix in PREFIXES:
        if lower.startswith(prefix + " "):
            return title[len(prefix) + 1:].strip()
    return title


def strip_suffix(title):
    """'Earned Value Management Terms' -> 'Earned Value Management'."""
    lower = title.lower()
    for suffix in SUFFIXES:
        if lower.endswith(suffix) and len(title.split()) > 2:
            return title[:-len(suffix)].strip()
    return title


def is_generic_single(topic):
    """True for one-word topics such as 'Software', 'Cost' or 'Benefits'."""
    return len(topic.split()) == 1 and topic.lower() in GENERIC_SINGLE_WORDS


def has_bad_word(topic):
    """True if the topic contains a word like 'a' or 'your' ('Building a House', 'Your Project')."""
    return any(word.lower() in NOT_IN_TOPIC for word in topic.split())


def topics_from_definitions(sentences):
    """Find terms the document explains, e.g. 'Tokenization is the process of ...'."""
    found = []
    for sentence in sentences:
        for phrase in DEFINING_PHRASES:
            if phrase in sentence:
                words = sentence.split(phrase)[0].strip().split()   # words before "is a"
                if len(words) >= 2 and words[0].lower() == words[1].lower():
                    words = words[1:]                    # heading repeated: "Parsing Parsing"
                subject = " ".join(words)
                if (1 <= len(words) <= 4 and subject[0].isupper()
                        and words[0].lower() not in BAD_FIRST_WORDS
                        and not any(ch.isdigit() for ch in subject)):
                    subject = tidy_topic(strip_suffix(strip_prefix(subject)))
                    if subject and subject not in found:
                        found.append(subject)
                break
    return found


def is_good_title(title):
    """Reject headings that only structure the document ('Why We Need ...', 'Best for')
    and captions of figures ('Media Snapshot')."""
    words = title.split()
    if not words or not title[0].isalpha() or title.endswith("?"):
        return False
    if any(ch.isdigit() for ch in title) or ":" in title:
        return False
    if title.lower() in GENERIC_TITLES or " vs " in title.lower():
        return False
    lower_words = [word.lower() for word in words]
    if has_bad_word(title) or any(word in CAPTION_WORDS for word in lower_words):
        return False
    if any(word in STRUCTURE_ANYWHERE for word in lower_words):
        return False
    if lower_words[-1] in IGNORE:                         # 'Best for', 'Types of' stop mid-phrase
        return False
    first = lower_words[0]
    return first not in BAD_FIRST_WORDS and first not in STRUCTURE_FIRST_WORDS


def topics_from_headings(page_texts, text):
    """Headings are short lines that name a topic. Two kinds are used:
    1. the first line of each page (slide titles, any capitalisation)
    2. Title Case lines anywhere ('Software Configuration Management')
    Lines that end with a colon are labels ('Best for:'), not headings."""
    pages_per_title = {}
    for page in page_texts or []:
        lines = [line.strip() for line in page.split("\n") if line.strip()]
        lines = [line for line in lines if not line.isdigit()]       # skip slide numbers
        titles_on_page = set()
        for number, line in enumerate(lines):
            if line.endswith(":"):                                   # a label, not a heading
                continue
            title = line.strip(" :-–•.,;")                           # no trailing dots or colons
            looks_like_slide_title = (number == 0 and 1 <= len(title.split()) <= 5)
            if not (looks_like_slide_title or is_heading(title)):
                continue
            title = strip_suffix(strip_prefix(title))                # keep only the real topic name
            if title and is_good_title(title):
                titles_on_page.add(tidy_topic(title))
        for title in titles_on_page:
            pages_per_title[title] = pages_per_title.get(title, 0) + 1

    running_header = len(page_texts) * 0.4                   # a title on 40%+ of pages is a header, not a topic
    titles = [t for t, pages in pages_per_title.items() if pages <= running_header]
    lower_text = text.lower()
    titles = [t for t in titles if lower_text.count(t.lower()) >= 2]   # real concepts are mentioned again
    titles.sort(key=lambda t: -lower_text.count(t.lower()))  # topics mentioned most across the document first
    return titles


def looks_like_name(word):
    """True for code-style names (AdaGrad, RMSProp) and acronyms (SGD, EVM).
    Plain capitalised words (Root, Mean, Estimation) are not names."""
    camel = word[0].isupper() and any(ch.isupper() for ch in word[1:]) and not word.isupper()
    acronym = word.isupper() and 3 <= len(word) <= 6
    return camel or acronym


def topics_from_named_terms(text, page_texts):
    """Names such as AdaGrad, RMSProp, SGD or EVM: they appear at least 3 times,
    on at least 3 different pages. Words used as labels ('Focus:') are skipped."""
    counts = {}
    labels = {}
    for line in text.split("\n"):
        for token in line.split():
            word = token.strip(".,;:()[]\"'")
            if len(word) >= 3 and word.isalpha() and looks_like_name(word):
                counts[word] = counts.get(word, 0) + 1
                if token.endswith(":"):                      # 'Focus:' is a label, not a topic
                    labels[word] = labels.get(word, 0) + 1

    lower_pages = [page.lower() for page in page_texts or []]
    names = []
    for word, count in counts.items():
        is_label = labels.get(word, 0) * 2 >= count
        pages_with_word = sum(1 for page in lower_pages if word.lower() in page)
        spread_out = (not lower_pages) or pages_with_word >= 3   # one example slide is not a concept
        if count >= 3 and not is_label and spread_out and word.lower() not in IGNORE:
            names.append((count, word))
    names.sort(reverse=True)                                 # most frequent first
    return [word for _, word in names]


def topics_from_keywords(text, count):
    """Use YAKE (keyword extractor) to suggest 2-3 word topics."""
    extractor = yake.KeywordExtractor(lan="en", n=3, dedupLim=0.6, top=count * 4)
    lower_text = text.lower()
    topics = []
    for phrase, score in extractor.extract_keywords(text):
        words = phrase.split()
        if len(words) < 2:                                       # need 2+ words
            continue
        if any(word.lower() in SMALL_WORDS for word in words):   # 'Number of Hidden' stops in the middle
            continue
        if words[0].lower() in IGNORE or words[-1].lower() in IGNORE:
            continue
        if len(set(w.lower() for w in words)) < len(words):      # repeated word
            continue
        if lower_text.count(phrase.lower()) < 3:                 # must appear often
            continue
        topics.append(tidy_topic(phrase))
    return topics


def same_topic(first, second):
    """True if two names are really the same concept.
    'Linear Function' and 'Linear Activation Function': every word of the shorter name
    is inside the longer one, so they count as the same topic."""
    a, b = first.lower(), second.lower()
    if a in b or b in a:                                   # 'Hidden layer' / 'Hidden layers'
        return True
    words_a, words_b = set(a.split()), set(b.split())
    return words_a <= words_b or words_b <= words_a


def remove_duplicates(topics):
    """Keep the first of every group of topics that mean the same thing."""
    kept = []
    for topic in topics:
        if any(same_topic(topic, k) for k in kept):
            continue
        kept.append(topic)
    return kept


def sample_text(text, size=8000):
    """A short sample taken from 6 evenly spaced places, so the AI sees the whole document."""
    if len(text) <= size:
        return text
    chunk = size // 6
    step = (len(text) - chunk) // 5
    pieces = [text[i * step: i * step + chunk] for i in range(6)]
    return " ... ".join(pieces)


def topics_from_ai(text, sentences, count):
    """Ask the AI which concepts the document teaches, then keep only the ones the document mentions."""
    prompt = (f"Below are excerpts from a student's study document.\n"
              f"List the {count} most important concepts, terms or techniques a student must learn.\n"
              f"Use short names (1 to 4 words), as they appear in the document.\n"
              f'Return ONLY JSON like {{"topics": ["Topic One", "Topic Two"]}}.\n\n'
              f"Document:\n{sample_text(text)}")
    data = ask_json(prompt)
    if not isinstance(data, dict) or not isinstance(data.get("topics"), list):
        return []
    topics = []
    for name in data["topics"]:
        name = tidy_topic(str(name).strip())
        if name and find_related(name, sentences, 1):        # the document must really talk about it
            topics.append(name)
    return topics


def page_count(word, page_texts):
    """On how many pages does this word appear?"""
    pattern = re.compile(r"(?<!\w)" + re.escape(word) + r"(?!\w)", re.I)
    return sum(1 for page in page_texts if pattern.search(page))


def acronym_only(topic):
    """'Processing (NLP)' is the end of 'Natural Language Processing (NLP)': the front was lost, so use 'NLP'.
    'Part-of-speech (POS)' has as many words as letters, so it stays."""
    match = re.match(r"^(.+?)\s*\(([A-Z]{2,6})\)$", topic)
    if not match:
        return topic
    words = [w for w in re.split(r"[\s-]+", match.group(1)) if w]
    return match.group(2) if len(words) < len(match.group(2)) else topic


def complete_name(topic, text):
    """'Adaptive Learning' is nearly always followed by 'Rate' in the notes: the real name is 'Adaptive Learning Rate'."""
    if len(topic.split()) < 2:
        return topic
    pattern = re.compile(re.escape(topic) + r"\s+([A-Za-z]+)", re.I)
    followers = {}
    for match in pattern.finditer(text):
        word = match.group(1).lower()
        followers[word] = followers.get(word, 0) + 1
    total = len(re.findall(re.escape(topic), text, re.I))
    if not followers or total < 3:
        return topic
    word, count = max(followers.items(), key=lambda item: item[1])
    if count >= 0.7 * total and word not in IGNORE and word not in SMALL_WORDS and len(word) > 2:
        return topic + " " + word.capitalize()
    return topic


def repair_topics(topics, text, page_texts):
    """Fix names the PDF cut, and drop one-word names that appear on only one or two pages
    (a person in an example sentence, a word from one question)."""
    fixed = []
    for topic in topics:
        topic = complete_name(acronym_only(topic), text)
        one_word = len(topic.split()) == 1 and not topic.isupper()
        if one_word and page_texts and page_count(topic, page_texts) < 3:
            continue
        fixed.append(topic)
    return fixed


def find_topics(text, sentences, count, use_ai=False, page_texts=None,
                focus_topics=None, skip_topics=None):
    """Main function: return the best `count` topics for this document."""
    lower_text = text.lower()
    defined = topics_from_definitions(sentences)
    defined = [t for t in defined if lower_text.count(t.lower()) >= 2]
    defined.sort(key=lambda t: -lower_text.count(t.lower()))     # most mentioned first

    # order matters: real definitions, headings, named terms, then keywords
    rule_topics = (defined + topics_from_headings(page_texts, text)
                   + topics_from_named_terms(text, page_texts)
                   + topics_from_keywords(text, count))

    rule_topics = repair_topics(rule_topics, text, page_texts)
    ai_topics = topics_from_ai(text, sentences, count + 5) if use_ai else []
    # AI topics first; rule-based topics fill any gaps
    topics = remove_duplicates(ai_topics + rule_topics)
    topics = [t for t in topics if not is_generic_single(t) and not has_bad_word(t)
              and t.split()[-1].lower() not in ADJECTIVE_ENDINGS]

    # topics the student wants to skip
    skip = [tidy_topic(name.strip()) for name in (skip_topics or []) if name.strip()]
    topics = [t for t in topics if not any(same_topic(t, s) for s in skip)]

    # topics the student said are important: they go first, if the document really talks about them
    focus = []
    for name in focus_topics or []:
        if not name.strip():
            continue
        name = tidy_topic(name.strip())
        if name.lower() in lower_text or find_related(name, sentences, 1):
            focus.append(name)
    topics = remove_duplicates(focus + topics)
    return topics[:max(count, len(focus))]               # important topics are never cut off
