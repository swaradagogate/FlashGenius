from collections import Counter
from itertools import combinations

# Everyday long words we do not want in the word cloud
COMMON_WORDS = {"because", "through", "between", "should", "another", "different",
                "following", "example", "using", "called", "which", "these", "their",
                "there", "where", "other", "about", "could", "would", "within",
                "often", "usually", "known", "makes", "model"}

# Section name -> key inside a topic's content dictionary
SECTIONS = [("Definition", "definition"), ("Explanation", "explanation"),
            ("Example", "example"), ("Applications", "applications"),
            ("Advantages", "advantages")]


def count_mentions(text, topics):
    """How many times each topic name appears in the document."""
    lower_text = text.lower()
    return [lower_text.count(topic.lower()) for topic in topics]


def count_pairs(pieces, topics):
    """How often two topics appear in the SAME piece of text (a slide or a sentence).
    Used for the concept map."""
    pairs = Counter()
    for piece in pieces:
        lower = piece.lower()
        present = [t for t in topics if t.lower() in lower]    # topics found in this piece
        for first, second in combinations(present, 2):         # every pair of them
            pairs[(first, second)] += 1
    return pairs


def top_terms(text, how_many=30):
    """The most frequent longer words (used for the word cloud)."""
    words = [w.strip(".,;:()\"'") for w in text.lower().split()]
    words = [w for w in words if len(w) > 5 and w.isalpha() and w not in COMMON_WORDS]
    return Counter(words).most_common(how_many)


def coverage_table(topics, contents):
    """For each topic: which sections (definition, example, ...) did we find?"""
    table = {}
    for topic in topics:
        row = {}
        for name, key in SECTIONS:
            if key == "definition":
                found = contents[topic]["has_definition"]      # only a REAL definition counts
            else:
                found = bool(contents[topic].get(key))
            row[name] = "✅" if found else "—"
        table[topic] = row
    return table


def priority_list(topics, contents, mentions, focus_topics):
    """Rank topics for last-minute revision.
    Topics the student marked as important come first, then topics with a real
    definition, then the ones mentioned most often."""
    ranked = []
    for topic, count in zip(topics, mentions):
        defined = contents[topic]["has_definition"]
        focus = topic in focus_topics
        score = count + (1000 if defined else 0) + (5000 if focus else 0)
        ranked.append((score, topic, count, defined, focus))
    ranked.sort(reverse=True)
    return [(topic, count, defined, focus) for _, topic, count, defined, focus in ranked]


def reading_minutes(text):
    """Reading time, assuming about 220 words per minute."""
    return max(1, round(len(text.split()) / 220))
