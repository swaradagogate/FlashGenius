import html
import random
from modules.styles import COLORS, SECTION_STYLE

# Every function here takes data and returns a piece of HTML (or DOT text for the graph).
# html.escape() turns characters like < and & into safe text.


def hero_html():
    return ('<div class="hero"><div class="emoji">🧠</div><h1>FlashGenius</h1>'
            '<p>Turn any study file into notes, flashcards and exam-style quizzes.</p></div>')


def panel_title_html(text):
    """Bold heading used above each dashboard chart."""
    return f'<div class="panel-title">{text}</div>'


def steps_html(stage):
    """Progress bar of 4 steps. `stage` is the current step number (0 to 3)."""
    names = ["1 · Upload", "2 · Configure", "3 · Generate", "4 · Study"]
    boxes = []
    for number, name in enumerate(names):
        if number == stage:
            style = "active"
        elif number < stage:
            style = "done"
        else:
            style = ""
        boxes.append(f'<div class="step {style}">{name}</div>')
    return '<div class="steps">' + "".join(boxes) + "</div>"


def feature_cards_html(features):
    """Landing-page cards. `features` is a list of (icon, title, description)."""
    cards = []
    for icon, title, text in features:
        cards.append(f'<div class="feature"><div class="ic">{icon}</div>'
                     f'<h4>{title}</h4><p>{text}</p></div>')
    return cards


def stat_cards_html(stats):
    """Coloured number cards. `stats` is a list of (icon, value, label)."""
    cards = []
    for number, (icon, value, label) in enumerate(stats):
        color = COLORS[number % len(COLORS)]
        # "cc" after the colour code makes the second colour slightly transparent (gradient)
        cards.append(f'<div class="stat" style="background:linear-gradient(135deg,{color},{color}cc)">'
                     f'<div class="n">{icon} {html.escape(str(value))}</div>'
                     f'<div class="l">{label}</div></div>')
    return '<div class="stats">' + "".join(cards) + "</div>"


def chips_html(topics):
    """One coloured pill per topic."""
    chips = []
    for number, topic in enumerate(topics):
        color = COLORS[number % len(COLORS)]
        chips.append(f'<span class="chip" style="background:{color}">{html.escape(topic)}</span>')
    return "".join(chips)


def section_cards_html(sections):
    """Notes sections as coloured cards with an icon."""
    cards = []
    for heading, value in sections:
        icon, color = SECTION_STYLE.get(heading, ("📌", "#6C63FF"))
        if isinstance(value, list):
            items = "".join(f"<li>{html.escape(item)}</li>" for item in value)
            body = f"<ul>{items}</ul>"
        else:
            body = f"<p>{html.escape(value)}</p>"
        cards.append(f'<div class="sec" style="border-left-color:{color}">'
                     f'<div class="sec-h" style="color:{color}">{icon} {html.escape(heading)}</div>'
                     f'{body}</div>')
    return "".join(cards)


def question_card_html(tag, text):
    return f'<div class="qcard"><span class="qtag">{html.escape(tag)}</span>{html.escape(text)}</div>'


def big_card_html(side, text):
    """The large flashcard. `side` is 'front' (question) or 'back' (answer)."""
    label = "QUESTION" if side == "front" else "ANSWER"
    return (f'<div class="bigcard {side}"><div class="tag">{label}</div>'
            f'<div class="txt">{html.escape(text)}</div></div>')


def score_card_html(right, total, answered):
    percent = int(100 * right / total)
    return (f'<div class="scorecard"><div><div>MCQ score</div>'
            f'<div class="big">{right} / {total}</div></div>'
            f'<div style="text-align:right"><div>{answered} answered</div>'
            f'<div class="big">{percent}%</div></div></div>')


def cloud_html(terms):
    """Word cloud: more frequent words are drawn bigger. `terms` = [(word, count), ...]."""
    if not terms:
        return ""
    highest = terms[0][1]
    lowest = terms[-1][1]
    words = terms[:]
    random.Random(7).shuffle(words)                    # same shuffle every time
    spans = []
    for number, (word, count) in enumerate(words):
        if highest > lowest:
            size = 0.95 + 1.7 * (count - lowest) / (highest - lowest)
        else:
            size = 1.5
        color = COLORS[number % len(COLORS)]
        spans.append(f'<span style="font-size:{size:.2f}rem; color:{color}" '
                     f'title="{count} mentions">{html.escape(word)}</span>')
    return '<div class="cloud">' + "".join(spans) + "</div>"


def concept_map_dot(topics, pairs):
    """Graphviz text for the concept map: topics are boxes, shared pages are lines."""
    strongest_pairs = pairs.most_common(24)
    if not strongest_pairs:
        return None
    biggest = strongest_pairs[0][1]

    names = []                                          # topics that appear in at least one line
    for (first, second), _ in strongest_pairs:
        for name in (first, second):
            if name not in names:
                names.append(name)

    lines = ["graph G {", 'bgcolor="transparent";',
             'node [shape=box, style="rounded,filled", fontcolor="white", color="transparent"];']
    for name in names:
        color = COLORS[topics.index(name) % len(COLORS)]
        lines.append(f'"{name}" [fillcolor="{color}"];')
    for (first, second), count in strongest_pairs:
        thickness = 1 + 4 * count / biggest             # more shared pages = thicker line
        lines.append(f'"{first}" -- "{second}" [penwidth={thickness:.1f}, label="{count}"];')
    lines.append("}")
    return "\n".join(lines)
