import re
import unicodedata

# A line ending with one of these words is unfinished: the next line continues it
DANGLING_WORDS = {"of", "the", "and", "to", "for", "in", "by", "a", "an", "that", "which",
                  "as", "with", "on", "or", "is", "are", "from", "into", "than", "its", "their"}
# Abbreviations whose dots must not end a sentence
ABBREVIATIONS = ["i.e.", "e.g.", "etc.", "vs."]


def clean_symbols(text):
    """Remove every character that PDF and PowerPoint files add but that is not real text:
    broken bullets, private-use glyphs, control and invisible characters, emoji-style symbols."""
    result = []
    for ch in text:
        code = ord(ch)
        if ch == "\n":
            result.append(ch)
        elif ch in "\u00ad\u200b\u200c\u200d\ufeff":          # invisible joiners: drop them
            continue
        elif ch == "\ufffd" or unicodedata.category(ch)[0] == "C":   # unknown, control, private-use
            result.append(" ")
        elif 0x2600 <= code <= 0x27BF:                        # symbol bullets
            result.append(" ")
        elif 0x1F800 <= code <= 0x1F8FF:                      # arrow symbols such as the long right arrow
            result.append("->")
        else:
            result.append(ch)
    return re.sub(r"[ \t]+", " ", "".join(result))


def ends_unfinished(line):
    """True if the line stops in the middle of a sentence ('... is the process of')."""
    words = line.split()
    return bool(words) and words[-1].strip(",;:").lower() in DANGLING_WORDS


BULLET_START = re.compile(r"[•●▪◦○■□◆◇➢➤►‣⁃*]\s*\S|[-–]\s+\S")     # a line that starts a new list item
LABEL_START = re.compile(r"^[A-Z][\w\-/ ]{1,40}:\s")                  # 'Label: text' starts a new item
ITEM_START = re.compile(r"^(\d+[.)]\s|step\s*\d|example\b|question\b|task\b|note\b|q\d)", re.I)
NUMBER_WORDS = {"exactly", "equal", "equals", "score", "count", "value", "=", "(", "than"}


def is_open(line):
    """True if the line does not end like a finished sentence."""
    line = line.rstrip().rstrip('"\u201d\u2019\')')          # a closing quote or bracket after the full stop
    if line.endswith(("e.g.", "i.e.", "vs.", "e.g.,", "i.e.,")):    # 'e.g.' does not end a sentence
        return True
    return not line.endswith((".", ":", "?", "!"))


def looks_heading(line):
    """Headings are not continued by the next line: Title Case, ALL CAPS, or 'Label: Short Title'."""
    letters = [ch for ch in line if ch.isalpha()]
    if len(line.split()) >= 2 and letters and sum(ch.isupper() for ch in letters) > 0.6 * len(letters):
        return True                                           # ALL CAPS title (one word like 'LDA' is just a bold term)
    small = {"of", "and", "in", "for", "to", "the", "a", "an", "on", "vs", "with", "using"}
    words = line.split()
    if (2 <= len(words) <= 8 and line.rstrip()[-1] not in ".?!,;"
            and all(w[0].isupper() or w[0] in "(" or w.lower() in small for w in words)):
        return True                                           # 'Maximum Likelihood Estimation (MLE)
    if is_heading(line) or line.rstrip().endswith(":"):
        return True
    if ITEM_START.match(line) and len(line.split()) <= 8:      # 'Example 1: POS Tagging', 'Step 2 Create Vocabulary'
        return True
    if ":" in line[:60]:
        tail = line.split(":", 1)[1].split()
        small = {"of", "and", "in", "for", "to", "the", "a", "an", "on", "vs", "with", "using"}
        return len(tail) <= 6 and all(w[0].isupper() or not w[0].isalpha() or w.lower() in small for w in tail)
    return False


def should_join(previous, line):
    """True if `line` is the rest of the sentence that `previous` started.
    PDF files break lines wherever a word is bold, or the line is full, not only at the end of sentences."""
    if not is_open(previous):
        return False
    if line[0].islower() or line[0] in "(—–,;)[":
        return True
    if ends_unfinished(previous):
        return True
    if looks_heading(previous) or looks_heading(line):
        return False
    if ITEM_START.match(line) or LABEL_START.match(line):
        return False
    return len(previous.split()) >= 4


def join_lines(raw_lines):
    """Clean raw lines and join the ones that belong together. Returns the list of lines."""
    result = []
    for raw in raw_lines:
        text = re.sub(r"\s*\b\d{1,3}\s*\|\s*Page\b", "", raw).strip()     # footer '104 | Page'
        if not text:
            continue
        is_bullet = bool(BULLET_START.match(text))
        line = text.lstrip("•●▪◦○-–* ").strip()          # remove bullet symbols
        if not line:
            continue
        if line.isdigit():                               # a page number, or a number the PDF put on its own line
            last = result[-1].split()[-1].lower() if result and result[-1].split() else ""
            if result and len(line) <= 2 and is_open(result[-1]) and (last in DANGLING_WORDS or last in NUMBER_WORDS):
                result[-1] += " " + line                 # 'a score of' + '1' + 'means ...'
            continue
        if result and not is_bullet and should_join(result[-1], line):
            result[-1] += " " + line
        else:
            result.append(line)
    return [tidy_spaces(line) for line in result]


def tidy_spaces(line):
    """'(a corpus )' -> '(a corpus)', 'word , next' -> 'word, next'."""
    line = re.sub(r"\s+([,.;:!?)\]])", r"\1", line)
    line = re.sub(r"([(\[])\s+", r"\1", line)
    if line.count("(") > line.count(")"):                # the PDF cut the line inside a bracket
        line += ")"
    return line


def clean_text(text):
    """Tidy raw PDF text: fix ligatures, drop page numbers, join broken lines."""
    text = clean_symbols(unicodedata.normalize("NFKC", text))   # turns ligatures like 'ﬁ' into 'fi'
    return "\n".join(join_lines(text.split("\n")))


def protect_dots(text):
    """'i.e.' -> 'i§e§' so the dots do not look like the end of a sentence."""
    for abbreviation in ABBREVIATIONS:
        text = text.replace(abbreviation, abbreviation.replace(".", "§"))
    return text


def split_sentences(text):
    """Split cleaned text into sentences worth using."""
    sentences = []
    for line in text.split("\n"):
        line = protect_dots(line)
        for part in re.split(r"(?<=[.!?])\s+", line):   # split after . ! ?
            part = part.replace("§", ".").strip()
            if len(part.split()) < 5 or len(part) > 300:  # too short or too long
                continue
            if part[0].isupper() and not part.endswith(":"):  # real sentence, not a heading
                sentences.append(part)
    return sentences


def shorten(text, limit=200):
    """Cut text to at most `limit` characters, ending on a whole word.
    Every piece of text shown to the user passes through here, so broken symbols are removed here too."""
    text = clean_symbols(text).strip().lstrip("•●▪◦○-–* ").rstrip(",;: ")   # no stray bullets or commas
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(",;: ") + "..."


def is_heading(line):
    """True for short Title Case lines such as 'Software Configuration Management'."""
    line = line.strip().rstrip(":")
    words = line.split()
    if not (2 <= len(words) <= 5) or len(line) > 50:     # headings are 2 to 5 words
        return False
    if line[-1] in ".,;?!" or any(ch.isdigit() for ch in line):
        return False
    small_words = {"of", "and", "in", "for", "to", "the", "a", "an", "on", "vs"}
    for word in words:
        if word.lower() in small_words:
            continue
        if not word[0].isupper():                         # every main word must start with a capital
            return False
    return True


def is_noise_line(line):
    """True for lines that are labels, captions, formulas or slide leftovers, not real content."""
    text = line.strip()
    words = text.split()
    if len(words) < 4 or text.endswith(":"):              # too short to teach anything, or a label
        return True
    letters = sum(ch.isalpha() for ch in text)
    if letters < 0.6 * len(text.replace(" ", "")):        # formulas and tables of numbers
        return True
    lower = text.lower()
    if lower.startswith(("figure ", "table ", "source:", "copyright", "©")):
        return True
    if " : " in text and len(words) <= 8:                 # 'Risk Identification : Tools and Techniques'
        return True
    core = re.sub(r"^\d+(\.\d+)*[.)]?\s+", "", text).rstrip(".")   # drop a leading '2.'
    return is_heading(core)                               # a heading, not a sentence
