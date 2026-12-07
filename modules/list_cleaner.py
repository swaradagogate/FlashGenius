import re

# Words that are notes about a topic ("(Imp.)", "(theory)", "(Numerical)"), not topics themselves.
NOTE_WORDS = {"imp", "imp.", "important", "theory", "numerical", "numericals", "formula", "algo", "algo.",
              "diag", "diag.", "advantages", "disadvantages", "adv", "disadv", "tree", "grp", "th", "gpu",
              "as classification", "as prediction", "unit 5 definition", "pipeline", "diagram", "steps", "write probability", "one-line", "in detail steps"}
# Spellings people type differently from the notes
ALIASES = [(r"word\s*2\s*vec", "Word2Vec"), (r"tf\s*-?\s*idf", "TF-IDF"), (r"\bglove\b", "GloVe"),
           (r"\bfasttext\b", "FastText"), (r"\belmo\b", "ELMo")]


def clean_topic_list(text):
    """Turn what the student pasted from the teacher into plain topic names.
    Drops a heading line, bullets, stars, notes in brackets; splits lists in brackets and commas."""
    lines = [l.rstrip() for l in text.replace("\r", "").split("\n") if l.strip()]
    bulleted = sum(1 for l in lines if re.match(r"\s*[-•*●▪–]\s*\S", l))
    if bulleted >= 3:                      # a list with bullets: a line without one is a heading
        lines = [l for l in lines if re.match(r"\s*[-•*●▪–]\s*\S", l)]

    names = []
    for line in lines:
        line = re.sub(r"^\s*[-•*●▪–]+\s*", "", line)
        line = line.replace("*", " ").replace("→", ",").replace("/", ",").replace("&", ",")
        for _ in range(3):                 # brackets, innermost first
            def inner(match):
                body = match.group(1).strip()
                return " , " + body + " , " if "," in body and not set(
                    p.strip().lower() for p in body.split(",")) <= NOTE_WORDS else " , "
            line = re.sub(r"\(([^()]*)\)", inner, line)
        line = re.sub(r"\s-\s*(?=[A-Za-z])", " , ", line)    # '... labelling -As classification'
        for piece in line.split(","):
            piece = re.sub(r"\b\d+\s*-\s*\d+\s*\w*", " ", piece)     # '5-6 mrks'
            piece = re.sub(r"[()\[\]]", " ", piece)
            piece = re.sub(r"\s+", " ", piece).strip(" .:;-–")
            if len(piece) < 2 or piece.lower() in NOTE_WORDS or not re.search(r"[A-Za-z]{2}", piece):
                continue
            if re.search(r"\b(mrks?|marks|seminar|conducted)\b", piece, re.I):
                continue
            piece = re.sub(r"\s+Th$", "", piece)
            piece = re.sub(r"\balgo\b\.?", "algorithm", piece, flags=re.I)
            piece = re.sub(r"\blang\b\.?", "language", piece, flags=re.I)
            piece = re.sub(r"\s+techniques?$", "", piece, flags=re.I)
            if piece.lower() in NOTE_WORDS:
                continue
            for pattern, nice in ALIASES:
                piece = re.sub(pattern, nice, piece, flags=re.I)
            if piece.lower() not in [n.lower() for n in names]:
                names.append(piece)
    return names
