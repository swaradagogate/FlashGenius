def has_picture(graphics, page_number):
    """True if this page (numbered from 1) was flagged as having a picture or drawing."""
    return page_number - 1 < len(graphics) and graphics[page_number - 1]


def first_lines(text):
    """The first two lines of a page, where a slide or section title usually is."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    return " ".join(lines[:2]).lower()


def find_pages(topic, page_texts, graphics, limit=3):
    """The pages that best match a topic. Returns page numbers (starting at 1), in order."""
    lower_topic = topic.lower()
    words = [w for w in lower_topic.split() if len(w) > 3]
    scored = []
    for number, text in enumerate(page_texts, 1):
        lower = text.lower()
        score = min(lower.count(lower_topic), 3) * 2          # mentions of the topic (max 3 counted)
        if score == 0 and words and sum(w in lower for w in words) >= min(len(words), 2):
            score = 1                                         # page mentions the topic's key words
        if score == 0:
            continue                                          # page is not about this topic
        if lower_topic in first_lines(text):
            score += 6                                        # the topic is the page's TITLE
        if has_picture(graphics, number):
            score += 3                                        # slides with pictures likely hold the diagram
        scored.append((score, number))
    scored.sort(reverse=True)                                 # best score first
    best = [number for _, number in scored[:limit]]
    return sorted(best)                                       # show them in page order


def parse_page_ranges(text, total_pages):
    """'1-20, 25' -> {1, 2, ..., 20, 25}. Page numbers outside the document are ignored."""
    pages = set()
    for part in text.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, _, end = part.partition("-")
            if start.strip().isdigit() and end.strip().isdigit():
                for number in range(int(start), int(end) + 1):
                    pages.add(number)
        elif part.isdigit():
            pages.add(int(part))
    return {number for number in pages if 1 <= number <= total_pages}
