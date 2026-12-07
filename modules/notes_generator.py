from modules.text_cleaner import shorten
from modules.exam_config import NOTES_FULL

# For each answer style: (heading, content key, how many items to show)
SECTIONS_BY_MARKS = {
    2: [("Definition", "definition", 1), ("Key Points", "explanation", 2)],
    5: [("Definition", "definition", 1), ("Explanation", "explanation", 3),
        ("Diagram", "diagram", 1), ("Example", "example", 1),
        ("Applications", "applications", 3), ("Advantages", "advantages", 2)],
    10: [("Definition", "definition", 1), ("Explanation", "explanation", 5),
         ("Diagram", "diagram", 1), ("Example", "example", 2),
         ("Applications", "applications", 5), ("Advantages", "advantages", 4),
         ("Limitations", "disadvantages", 3)],
}

# Full study notes show everything we found, up to these limits
FULL_SECTIONS = [("Explanation", "explanation", 10), ("Steps / Process", "steps", 8),
                 ("Example", "example", 4), ("Applications", "applications", 6),
                 ("Advantages", "advantages", 5), ("Limitations", "disadvantages", 4)]


def style_for(marks):
    """Map any number of marks to the closest answer style: 2, 5 or 10."""
    if marks <= 2:
        return 2
    if marks <= 5:
        return 5
    return 10


def definition_label(content):
    """A real definition is called 'Definition'; a weaker first sentence is 'From your notes'."""
    return "Definition" if content["has_definition"] else "From your notes"


def make_answer(topic, content, marks, pattern):
    """Build one exam answer as a list of (heading, text or list)."""
    if pattern == "Interview Preparation":
        return [("One-line answer", shorten(content["definition"], 140))]
    if pattern == "MCQ Based Exam":
        return [("Quick fact", shorten(content["definition"], 160))]

    answer = []
    for heading, key, how_many in SECTIONS_BY_MARKS[style_for(marks)]:
        if key == "diagram":
            answer.append((heading, f"Draw a neat labelled diagram of {topic}."))
        elif key == "definition":
            answer.append((definition_label(content), shorten(content["definition"], 260)))
        elif content.get(key):                              # skip empty sections
            items = [shorten(s, 220) for s in content[key][:how_many]]
            answer.append((heading, items))
    return answer


def exam_outline(content, has_diagram):
    """A one-line plan for writing this topic in an exam, built from what we found."""
    parts = ["a definition"]
    if content.get("explanation") or content.get("steps"):
        parts.append("the main points")
    if content.get("example"):
        parts.append("an example")
    if has_diagram:
        parts.append("a labelled diagram")
    if content.get("applications") or content.get("advantages"):
        parts.append("applications or advantages")
    return "Write " + ", then ".join(parts) + "."


def make_full_notes(topic, content, extras):
    """Full study notes: everything we found about the topic."""
    extras = extras or {}
    sections = [(definition_label(content), shorten(content["definition"], 300))]
    for heading, key, how_many in FULL_SECTIONS:
        items = content.get(key) or []
        if items:
            sections.append((heading, [shorten(item, 260) for item in items[:how_many]]))

    diagram_pages = extras.get("diagram_pages", [])
    if diagram_pages:
        sections.append(("Diagram", "See " + ", ".join(diagram_pages) +
                         ". Redraw it with labels in the exam."))
    sections.append(("How to write this in the exam", exam_outline(content, bool(diagram_pages))))
    if extras.get("related"):
        sections.append(("Related topics", extras["related"]))
    return sections


def make_notes(topics, contents, config, extras=None):
    """Build the full notes: overview, one section per topic, key points, exam focus."""
    notes = {"overview": [f"This material covers: {', '.join(topics)}."],
             "topics": [], "key_points": [], "exam_focus": []}

    for topic in topics[:3]:                                # first 3 real definitions
        if contents[topic]["has_definition"]:
            notes["overview"].append(shorten(contents[topic]["definition"], 200))

    one_liner = config["pattern"] in ("Interview Preparation", "MCQ Based Exam")
    full = config.get("notes_style", NOTES_FULL) == NOTES_FULL and not one_liner
    for topic in topics:
        if full:
            sections = make_full_notes(topic, contents[topic], (extras or {}).get(topic))
            marks = None                                    # full notes are not tied to marks
        else:
            sections = make_answer(topic, contents[topic], config["marks"], config["pattern"])
            marks = config["marks"]
        notes["topics"].append({"topic": topic, "marks": marks, "sections": sections})
        notes["key_points"].append(f"{topic}: {shorten(contents[topic]['definition'], 110)}")
        headings = ", ".join(heading for heading, _ in sections)
        notes["exam_focus"].append(f"{topic} - covers: {headings}")
    return notes


def sections_to_md(sections):
    """Turn [(heading, text or list)] into Markdown text."""
    lines = []
    for heading, value in sections:
        lines += [f"**{heading}**", ""]
        if isinstance(value, list):
            lines += [f"- {item}" for item in value]
        else:
            lines.append(value)
        lines.append("")
    return "\n".join(lines)


def notes_to_md(notes):
    """Whole notes as Markdown (used for the download files)."""
    lines = ["## Overview", ""] + [f"- {s}" for s in notes["overview"]] + [""]
    for item in notes["topics"]:
        marks = f" ({item['marks']} marks)" if item["marks"] else ""
        lines += [f"### {item['topic']}{marks}", "", sections_to_md(item["sections"])]
    lines += ["## Key Points", ""] + [f"- {p}" for p in notes["key_points"]] + [""]
    lines += ["## Exam Focus", ""] + [f"- {p}" for p in notes["exam_focus"]] + [""]
    return "\n".join(lines)
