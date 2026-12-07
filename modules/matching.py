import re


def term_pattern(term):
    """A search pattern that finds the term as a whole word or phrase.
    'API' matches 'API' and 'APIs' but not 'rapid'."""
    words = [re.escape(word) for word in term.split()]
    return re.compile(r"(?<![A-Za-z0-9])" + r"\s+".join(words) + r"(?:s|es)?(?![A-Za-z0-9])",
                      re.IGNORECASE)


def contains_term(text, term):
    """True if the term appears in the text as a whole word or phrase."""
    return bool(term_pattern(term).search(text))


def count_term(text, term):
    """How many times the term appears as a whole word or phrase."""
    return len(term_pattern(term).findall(text))


def blank_term(text, term):
    """Replace every whole-word occurrence of the term with _____."""
    return term_pattern(term).sub("_____", text)
