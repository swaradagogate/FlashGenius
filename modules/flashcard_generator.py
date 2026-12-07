from modules.text_cleaner import shorten

# (content key, question)
ROUNDS = [
    ("definition", "What is {t}?"),
    ("explanation", "Explain {t} in brief."),
    ("applications", "List some applications of {t}."),
    ("advantages", "What are the advantages of {t}?"),
    ("example", "Give an example of {t}."),
]

# Words that may open a sentence before the topic name ("In Gradient Descent, ...")
LEAD_INS = {"in", "for", "the", "a", "an", "with", "using", "by", "on", "at", "as", "this", "when",
            "while", "unlike", "like", "to", "and", "but", "so", "then", "also", "however", "since",
            "because", "if", "to"}


def is_full_sentence(text):
    """A card answer must be a real, finished sentence, not a table cell, a 'Label: text'
    fragment or a sentence that was cut off ('... designed to address')."""
    words = text.split()
    finished = text.rstrip()[-1:] in (".", "!", "?", ")", '"', "”", "’")
    return len(words) >= 6 and ":" not in text[:40] and finished


def is_about(topic, sentence):
    """True if the sentence is about this topic: the topic name comes near the start, and it is
    not only the end of a longer name ('Stochastic Gradient Descent ...' is not about 'Gradient Descent')."""
    at = sentence.lower().find(topic.lower())
    if at < 0 or at > 70:
        return False
    before = sentence[:at].split()
    if len(before) > 10:
        return False
    if before and before[-1][0].isalpha() and before[-1][0].isupper() and before[-1].lower() not in LEAD_INS:
        return False
    return True


def answer_for(topic, key, content):
    """The answer text for one kind of card, or '' if the topic has nothing good for it."""
    if key == "definition":
        definition = content["definition"]
        if content["has_definition"] and is_full_sentence(definition):
            return definition
        return ""                                          # weak definitions never become cards
    items = [item for item in content.get(key, []) if is_full_sentence(item)]
    if key == "explanation":
        items = [item for item in items if is_about(topic, item)]   # no sentences about other topics
        return " ".join(items[:2])
    if key == "example":
        return items[0] if items else ""
    return "; ".join(items[:2])


def make_flashcards(topics, contents, config):
    limit = 120 if config["pattern"] == "Interview Preparation" else 220
    cards = []
    for key, question in ROUNDS:                           # one kind of card per round
        for topic in topics:
            answer = answer_for(topic, key, contents[topic])
            if answer:
                cards.append({"question": question.format(t=topic),
                              "answer": shorten(answer, limit)})
    return cards[:config["num_cards"]]


def flashcards_to_md(cards):
    lines = []
    for number, card in enumerate(cards, 1):
        lines += [f"**Q{number}. {card['question']}**", "", card["answer"], ""]
    return "\n".join(lines)
