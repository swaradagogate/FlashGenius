from streamlit.runtime import exists
if not exists():
    print("Start this app with:  python -m streamlit run app.py")
    raise SystemExit

import os
import pandas as pd
import streamlit as st

from modules.pdf_processor import (read_many, render_page, extract_page_pdf,
                                   unsupported_files, SUPPORTED_TYPES)
from modules.page_finder import find_pages, has_picture, parse_page_ranges
from modules.text_cleaner import clean_text, clean_symbols, split_sentences, shorten
from modules.topic_extractor import find_topics, same_topic
from modules.content_builder import build_content
from modules.exam_config import (create_exam_config, MIXED_PATTERN, TYPE_NAMES,
                                 NOTES_FULL, NOTES_BY_MARKS)
from modules.notes_generator import make_notes, notes_to_md
from modules.flashcard_generator import make_flashcards, flashcards_to_md
from modules.quiz_generator import make_quiz, quiz_to_md
from modules.analytics import (count_mentions, count_pairs, top_terms, coverage_table,
                               priority_list, reading_minutes, SECTIONS)
from modules.charts import importance_chart, coverage_chart
from modules.ai_helper import ai_available, ai_name, ollama_models
from modules.exports import build_markdown, markdown_to_pdf
from modules.styles import CSS
from modules.list_cleaner import clean_topic_list
from modules.ui_components import (hero_html, panel_title_html, steps_html, feature_cards_html,
                                   stat_cards_html, chips_html, section_cards_html,
                                   question_card_html, big_card_html, score_card_html,
                                   cloud_html, concept_map_dot)

st.set_page_config(page_title="FlashGenius", page_icon="📚", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)       # load the styles
st.markdown(hero_html(), unsafe_allow_html=True)


# These functions remember their results, so each is only computed once per set of files.
@st.cache_data(show_spinner=False)
def load_documents(files):
    return read_many(list(files))


@st.cache_data(show_spinner=False)
def get_page_image(file_bytes, page_number):
    return render_page(file_bytes, page_number)


@st.cache_data(show_spinner=False)
def get_page_pdf(file_bytes, page_number):
    return extract_page_pdf(file_bytes, page_number)


# ================================================================ sidebar
def split_lines(text):
    """'Software Process, Risk' or one name per line -> ['Software Process', 'Risk']."""
    names = text.replace(",", "\n").split("\n")
    return [name.strip() for name in names if name.strip()]


def ai_settings():
    """The AI part of the sidebar. Returns True if the AI should be used.
    The model is chosen from the list of models really installed in Ollama, so nothing is typed."""
    st.markdown("**🤖 AI engine**")
    use_local = st.checkbox("Use local AI (Ollama)", value=False,
                            help="Needs the Ollama app running and a model installed "
                                 "(terminal:  ollama pull llama3.1).")
    if use_local:
        models = ollama_models()
        if models:
            model = st.selectbox("Installed model", models)
            os.environ["FLASHGENIUS_OLLAMA_MODEL"] = model         # the AI helper reads this
            st.caption("✅ Ollama is running")
        else:
            os.environ.pop("FLASHGENIUS_OLLAMA_MODEL", None)
            st.caption("❌ Ollama is not running, or no model is installed. "
                       "Open the Ollama app, and in a terminal run:  ollama pull llama3.1")
    else:
        os.environ.pop("FLASHGENIUS_OLLAMA_MODEL", None)           # local AI is off

    available = ai_available()
    use_ai = st.checkbox("Use AI", value=available, disabled=not available)
    st.caption(f"Engine: **{ai_name()}**")
    return use_ai


def mock_paper_settings():
    """Mock paper: what kinds of questions does the student expect, and how many?"""
    total = st.number_input("Total marks of the exam", 5, 200, 20)
    chosen = st.multiselect("Question types I expect", list(TYPE_NAMES),
                            default=["MCQ", "Definition", "Theory (long answer)"])
    counts = {}
    for name in chosen:
        kind = TYPE_NAMES[name]
        counts[kind] = int(st.number_input(f"How many {name} questions? (0 = app decides)",
                                           0, 50, 0, key=f"count_{kind}"))
    st.caption("Leave a number at 0 and the app fills the remaining marks for you.")
    return {"total": int(total), "types": [TYPE_NAMES[name] for name in chosen], "counts": counts}


def quiz_settings(pattern):
    """Quiz part of the sidebar. Returns (marks_each, manual_mix)."""
    with st.expander("🎛️ Quiz settings"):
        marks_each = {"mcq": int(st.number_input("Marks per MCQ", 1, 10, 1)),
                      "define": int(st.number_input("Marks per definition", 1, 10, 2)),
                      "short": int(st.number_input("Marks per short note / short answer", 1, 10, 3)),
                      "long": int(st.number_input("Marks per theory / long answer", 1, 20, 5))}
        manual_mix = None
        if pattern != MIXED_PATTERN:
            if st.checkbox("Set the question mix manually", value=(pattern == "Custom")):
                manual_mix = (st.number_input("How many MCQs", 0, 40, 4),
                              st.number_input("How many short answers", 0, 40, 2),
                              st.number_input("How many long answers", 0, 40, 2))
                st.caption("The 'number of quiz questions' above is ignored.")
    return marks_each, manual_mix


def exam_knowledge_form():
    """What the student knows about the exam. Plain boxes: Generate uses what is typed."""
    with st.expander("🎓 What I know about the exam", expanded=True):
        focus_text = st.text_area("Topics my teacher said are important (one per line)",
                                  placeholder="Requirement Gathering\nProject Life Cycle")
        skip_text = st.text_area("Topics to skip (one per line)")
        pages_text = st.text_input("Only use these pages (optional)", placeholder="1-20, 25")
        st.caption("After typing, click outside the box (or press Enter / Ctrl+Enter). "
                   "The 'Applied:' line above Generate shows what is in use.")
    return clean_topic_list(focus_text), clean_topic_list(skip_text), pages_text


def sidebar():
    """Draw the settings panel and return all choices as one config dictionary.
    Only the settings for what you chose to create are shown."""
    with st.sidebar:
        st.markdown("## 📚 FlashGenius")
        st.caption("Your AI study companion")
        st.header("⚙️ What to create")
        resources = st.multiselect("Create", ["Notes", "Flashcards", "Quiz"],
                                   default=["Notes", "Flashcards", "Quiz"])
        difficulty = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"], index=1)
        pattern = st.selectbox("Paper pattern", [MIXED_PATTERN, "University Exam", "MCQ Based Exam",
                                                 "Interview Preparation", "Custom"])
        n_topics = st.slider("Number of topics", 3, 20, 10)

        notes_style, marks = NOTES_FULL, 5
        if "Notes" in resources:
            notes_style = st.selectbox("Notes style", [NOTES_FULL, NOTES_BY_MARKS],
                                       help="Full notes show everything found about each topic. "
                                            "'By marks' shapes it like a 2, 5 or 10 mark exam answer.")
            if notes_style == NOTES_BY_MARKS:
                marks = st.selectbox("Marks per answer (notes)", [2, 5, 10], index=1)
        show_pages = st.checkbox("Show PDF pages and diagrams next to the notes", value=True)

        num_cards = 10
        if "Flashcards" in resources:
            num_cards = int(st.number_input("Number of flashcards", 1, 60, 10))

        paper = {"total": 20, "types": [], "counts": {}}
        num_quiz = 8
        marks_each = {"mcq": 1, "define": 2, "short": 3, "long": 5}
        manual_mix = None
        if "Quiz" in resources:
            if pattern == MIXED_PATTERN:
                paper = mock_paper_settings()
            else:
                num_quiz = int(st.number_input("Number of quiz questions", 1, 40, 8))
            marks_each, manual_mix = quiz_settings(pattern)

        focus_topics, skip_topics, pages_text = exam_knowledge_form()

        st.divider()
        use_ai = ai_settings()
    return create_exam_config(difficulty, pattern, marks, resources, n_topics,
                              num_cards, num_quiz, manual_mix, marks_each,
                              show_pages, use_ai, paper,
                              focus_topics, skip_topics, pages_text,
                              notes_style)


def config_key(config):
    """A text that changes whenever any setting changes."""
    return str(sorted(config.items(), key=lambda item: item[0]))


def applied_summary(config):
    """One line that shows which of the student's details are really in use."""
    parts = []
    if config["focus_topics"]:
        parts.append(f"⭐ {len(config['focus_topics'])} important topic(s)")
    if config["skip_topics"]:
        parts.append(f"🚫 {len(config['skip_topics'])} skipped topic(s)")
    if config["pages_text"].strip():
        parts.append(f"📑 pages {config['pages_text'].strip()}")
    parts.append(f"🤖 {ai_name()}" if config["use_ai"] else "🤖 AI off")
    return "Applied: " + " · ".join(parts)


# ================================================================ pipeline
def related_topics(topic, pairs, limit=4):
    """Topics that appear on the same pages as this one, most often first."""
    scored = []
    for (first, second), count in pairs.items():
        if first == topic:
            scored.append((count, second))
        elif second == topic:
            scored.append((count, first))
    scored.sort(reverse=True)
    return [name for _, name in scored[:limit]]

def is_figure_page(page_texts, page):
    """A slide with almost no text is usually a figure or diagram slide (page numbers start at 1)."""
    return len(page_texts[page - 1].split()) <= 15


def generate(text, docs, config):
    """The whole pipeline: topics -> content -> notes, flashcards, quiz, analytics."""
    page_texts = docs["page_texts"]
    sentences = split_sentences(text)
    bar = st.progress(0.0, text="Finding topics...")
    topics = find_topics(text, sentences, config["n_topics"] + 3, config["use_ai"], page_texts,
                         config["focus_topics"], config["skip_topics"])

    contents = {}                                          # topic -> its structured content
    for number, topic in enumerate(topics, 1):
        content = build_content(topic, sentences, config, page_texts)
        if content:
            contents[topic] = content
        bar.progress(number / len(topics), text=f"Processing: {topic}")
    bar.empty()

    # the student's important topics first, then topics that have a real definition
    focus_hit = {t for t in contents if any(same_topic(t, f) for f in config["focus_topics"])}
    topics = sorted(contents, key=lambda t: (t not in focus_hit, not contents[t]["has_definition"]))
    topics = topics[:max(config["n_topics"], len(focus_hit))]
    if not topics:
        return None
    contents = {t: contents[t] for t in topics}
    missing = [f for f in config["focus_topics"] if not any(same_topic(f, t) for t in topics)]

    result = {"topics": topics, "contents": contents, "config": config,
              "config_key": config_key(config),
              "focus_hit": focus_hit, "missing_focus": missing,
              "pages": len(page_texts), "page_texts": page_texts,
              "page_sources": docs["page_sources"], "graphics": docs["graphics"],
              "files": docs["files"],
              "topic_pages": {t: find_pages(t, page_texts, docs["graphics"]) for t in topics},
              "mentions": count_mentions(text, topics),
              "pairs": count_pairs(page_texts, topics),
              "terms": top_terms(text),
              "minutes": reading_minutes(text)}
    
    
    extras = {}                                            # extra facts the notes can use
    for topic in topics:
        pages = result["topic_pages"][topic]
        figure_pages = [page_label(result, p) for p in pages if is_figure_page(page_texts, p)]
        extras[topic] = {"diagram_pages": figure_pages[:2],
                         "related": related_topics(topic, result["pairs"])}

    if "Notes" in config["resources"]:
        result["notes"] = make_notes(topics, contents, config, extras)
    if "Flashcards" in config["resources"]:
        result["cards"] = make_flashcards(topics, contents, config)
    if "Quiz" in config["resources"]:
        result["quiz"] = make_quiz(topics, contents, config)
    return result


def page_label(result, number):
    """A readable place name for a page, e.g. 'Page 5' or 'deck.pptx · Slide 5'."""
    source = result["page_sources"][number - 1]
    word = "Slide" if source["kind"] == "pptx" else "Page"
    if len(result["files"]) > 1:
        return f"{source['name']} · {word} {source['page']}"
    return f"{word} {source['page']}"


# ================================================================ landing page
def show_landing():
    st.markdown(steps_html(0), unsafe_allow_html=True)
    features = [("📊", "Visual dashboard", "Topic importance, a concept map and a key-term cloud."),
                ("📖", "Full study notes", "Definitions, explanations, steps, examples and where to find them."),
                ("🃏", "Flashcards", "Flip cards and track what you know versus what needs review."),
                ("🎯", "Mock exam paper", "Built from what you know about the exam: types, counts and marks.")]
    for column, card in zip(st.columns(4), feature_cards_html(features)):
        column.markdown(card, unsafe_allow_html=True)
    st.write("")
    st.info("⬆️ Upload one or more files (PDF, PowerPoint, Word or text) above to begin. "
            "Tell the app what you know about the exam in the sidebar.")


# ================================================================ dashboard tab
def show_priority(result):
    """Last-minute revision list."""
    st.markdown(panel_title_html("🔥 Study these first"), unsafe_allow_html=True)
    ranked = priority_list(result["topics"], result["contents"], result["mentions"],
                           result["focus_hit"])
    for number, (topic, count, defined, focus) in enumerate(ranked[:5], 1):
        if focus:
            reason = "⭐ you said this is important"
        elif defined:
            reason = "clearly defined in your files"
        else:
            reason = "mentioned often"
        st.markdown(f"{number}. **{topic}**: {reason} ({count} mentions)")
    st.caption("Ranked by: your important topics first, then topics with a definition, then the most mentioned. "
               "This is a guide, not a prediction of the real paper.")


def show_dashboard(result):
    topics = result["topics"]
    show_priority(result)
    st.write("")

    left, right = st.columns(2)
    with left:
        st.markdown(panel_title_html("📈 Topic importance (mentions in your files)"),
                    unsafe_allow_html=True)
        st.altair_chart(importance_chart(topics, result["mentions"]))
    with right:
        st.markdown(panel_title_html("🕸️ Concept map (topics that appear on the same page)"),
                    unsafe_allow_html=True)
        dot = concept_map_dot(topics, result["pairs"])
        if dot:
            st.graphviz_chart(dot)
        else:
            st.info("These topics rarely share a page, so there is no map to draw.")

    st.markdown(panel_title_html("☁️ Key-term cloud"), unsafe_allow_html=True)
    st.markdown(cloud_html(result["terms"]), unsafe_allow_html=True)
    st.write("")

    table = coverage_table(topics, result["contents"])
    counts = {name: sum(1 for t in topics if table[t][name] == "✅") for name, _ in SECTIONS}
    for topic in topics:                                   # add a "Pages" column to the table
        pages = result["topic_pages"][topic]
        table[topic]["Pages"] = ", ".join(page_label(result, p) for p in pages) if pages else "—"

    left, right = st.columns([3, 2])
    with left:
        st.markdown(panel_title_html("🧩 Content coverage and where to find it in your files"),
                    unsafe_allow_html=True)
        st.dataframe(pd.DataFrame(table).T)
    with right:
        st.markdown(panel_title_html("📊 Which sections are best covered?"),
                    unsafe_allow_html=True)
        st.altair_chart(coverage_chart(counts, len(topics)))
    st.caption("— means the files had no matching text. AI mode fills most of these gaps.")


# ================================================================ notes tab
def show_one_page(column, topic, page, result):
    """Show one page in a column: its image and a download button (PDF files only)."""
    source = result["page_sources"][page - 1]
    file_bytes = result["files"][source["file"]][1]

    if source["kind"] != "pdf":                              # only PDFs can be drawn as images
        column.info(f"{page_label(result, page)} comes from a {source['kind']} file. "
                    "Export it as PDF to see the slide image.")
        return

    image = get_page_image(file_bytes, source["page"])
    if image:
        column.image(image, caption=page_label(result, page))
    else:
        column.info("Install PyMuPDF to see page images:  pip install pymupdf")
    column.download_button("📄 Open this page as PDF", get_page_pdf(file_bytes, source["page"]),
                           file_name=f"page_{source['page']}.pdf", mime="application/pdf",
                           key=f"page_{topic}_{page}", use_container_width=True)


def show_topic_pages(topic, result):
    """Show where the topic is in the files: page images, plus the text found on those pages."""
    pages = result["topic_pages"].get(topic, [])
    if not pages:
        return
    st.caption("📍 Found on: " + ", ".join(page_label(result, p) for p in pages))
    if not result["config"]["show_pages"]:
        return

    figure_pages = [p for p in pages if is_figure_page(result["page_texts"], p)]
    to_show = (figure_pages or pages)[:2]                  # prefer slides that are mostly a figure

    st.markdown("**🖼️ From your files** (hover over an image and click the arrows to enlarge it)")
    columns = st.columns(len(to_show))
    for column, page in zip(columns, to_show):
        show_one_page(column, topic, page, result)
    for page in to_show:                                   # the slide's own text often holds the diagram labels
        words = " ".join(result["page_texts"][page - 1].split())
        st.caption(f"📝 Text on {page_label(result, page)}: {shorten(words, 400)}")


def show_notes(notes, result):
    st.markdown("#### 🔭 Overview")
    for line in notes["overview"]:
        st.markdown(f"- {line}")

    st.markdown("#### 📚 Topic notes")
    for number, item in enumerate(notes["topics"]):
        star = "⭐ " if item["topic"] in result["focus_hit"] else ""
        size = f"{item['marks']} marks" if item["marks"] else "full notes"
        with st.expander(f"{star}📌 {item['topic']} · {size}", expanded=(number == 0)):
            st.markdown(section_cards_html(item["sections"]), unsafe_allow_html=True)
            show_topic_pages(item["topic"], result)

    left, right = st.columns(2)
    with left:
        with st.expander("🔑 Key points"):
            for line in notes["key_points"]:
                st.markdown(f"- {line}")
    with right:
        with st.expander("🎯 Exam focus"):
            for line in notes["exam_focus"]:
                st.markdown(f"- {line}")


# ================================================================ flashcards tab
def move_card(step, total):
    """Go to the next (+1) or previous (-1) card; always show the question side."""
    st.session_state["card"] = (st.session_state.get("card", 0) + step) % total
    st.session_state["flipped"] = False


def flip_card():
    st.session_state["flipped"] = not st.session_state.get("flipped", False)


def mark_card(kind, total):
    """Remember this card as 'known' or 'review', then move on."""
    number = st.session_state.get("card", 0)
    other = "review" if kind == "known" else "known"
    st.session_state.setdefault(kind, set()).add(number)
    st.session_state.setdefault(other, set()).discard(number)   # a card is in only one list
    move_card(1, total)


def show_study_mode(cards):
    known = st.session_state.setdefault("known", set())
    review = st.session_state.setdefault("review", set())
    c1, c2, c3 = st.columns(3)
    c1.metric("✅ Known", len(known))
    c2.metric("🔁 Need review", len(review))
    c3.metric("⏳ Remaining", len(cards) - len(known | review))

    number = st.session_state.get("card", 0) % len(cards)
    card = cards[number]
    st.progress((number + 1) / len(cards), text=f"Card {number + 1} of {len(cards)}")
    if st.session_state.get("flipped", False):
        st.markdown(big_card_html("back", card["answer"]), unsafe_allow_html=True)
    else:
        st.markdown(big_card_html("front", card["question"]), unsafe_allow_html=True)

    b1, b2, b3 = st.columns(3)
    b1.button("⬅️ Previous", on_click=move_card, args=(-1, len(cards)), use_container_width=True)
    b2.button("🔄 Flip card", on_click=flip_card, type="primary", use_container_width=True)
    b3.button("Next ➡️", on_click=move_card, args=(1, len(cards)), use_container_width=True)
    k1, k2 = st.columns(2)
    k1.button("🔁 Need review", on_click=mark_card, args=("review", len(cards)),
              use_container_width=True)
    k2.button("✅ Got it", on_click=mark_card, args=("known", len(cards)),
              use_container_width=True)
    if len(known) == len(cards):
        st.success("🎉 You know every card in this deck!")


def show_grid_mode(cards):
    columns = st.columns(2)
    for number, card in enumerate(cards):
        with columns[number % 2]:
            st.markdown(question_card_html(f"Q{number + 1}", card["question"]),
                        unsafe_allow_html=True)
            with st.expander("Show answer"):
                st.write(card["answer"])


def show_flashcards(cards):
    if not cards:
        st.info("No flashcards could be made from these files.")
        return
    mode = st.radio("View", ["🎴 Study mode", "🧩 Grid view"], horizontal=True,
                    label_visibility="collapsed")
    if mode.startswith("🎴"):
        show_study_mode(cards)
    else:
        show_grid_mode(cards)


# ================================================================ quiz tab
def show_quiz(quiz, config):
    total = sum(q["marks"] for q in quiz)
    if config["pattern"] == MIXED_PATTERN:
        labels = {"MCQ": "MCQs", "Define": "definitions", "Short": "short notes", "Long": "theory questions"}
        parts = [f"{sum(1 for q in quiz if q['type'] == kind)} {name}" for kind, name in labels.items()
                 if any(q["type"] == kind for q in quiz)]
        st.info(f"📝 Mock paper of **{total} marks**: " + ", ".join(parts))
        if total != config["paper"]["total"]:
            st.caption(f"Your numbers add up to {total} marks, not {config['paper']['total']}. "
                       "Set a type to 0 to let the app fit the total.")
    else:
        st.caption(f"Total marks in this quiz: {total}")

    mcqs = [(n, q) for n, q in enumerate(quiz, 1) if q["type"] == "MCQ"]
    if mcqs:
        answered = [(n, q) for n, q in mcqs if st.session_state.get(f"quiz_{n}")]
        right = sum(1 for n, q in answered if st.session_state[f"quiz_{n}"] == q["answer"])
        st.markdown(score_card_html(right, len(mcqs), len(answered)), unsafe_allow_html=True)
        st.progress(len(answered) / len(mcqs))
        if right == len(mcqs) and not st.session_state.get("quiz_done"):
            st.session_state["quiz_done"] = True            # celebrate only once
            st.balloons()

    for number, q in enumerate(quiz, 1):
        st.markdown(question_card_html(f"{q['type']} · {q['marks']}m", f"Q{number}. {q['question']}"),
                    unsafe_allow_html=True)
        if q["type"] == "MCQ":
            choice = st.radio("Choose one", q["options"], index=None,
                              key=f"quiz_{number}", label_visibility="collapsed")
            if choice == q["answer"]:
                st.success("✅ Correct!")
            elif choice:
                st.error(f"❌ Not quite. Correct answer: {q['answer']}")
        else:
            with st.expander("Show model answer"):
                st.markdown(q["answer"])


# ================================================================ results page
def show_downloads(result):
    notes_md = notes_to_md(result["notes"]) if "notes" in result else ""
    cards_md = flashcards_to_md(result["cards"]) if "cards" in result else ""
    quiz_md = quiz_to_md(result["quiz"]) if "quiz" in result else ""
    full_md = build_markdown("FlashGenius Study Pack", notes_md, cards_md, quiz_md)

    st.markdown("##### 💾 Take it with you")
    d1, d2 = st.columns(2)
    d1.download_button("⬇️ Download Markdown", full_md, "flashgenius.md", use_container_width=True)
    pdf_bytes = markdown_to_pdf(full_md)
    if pdf_bytes:
        d2.download_button("⬇️ Download PDF", pdf_bytes, "flashgenius.pdf",
                           "application/pdf", use_container_width=True)


def show_results(result):
    if result["missing_focus"]:
        st.warning("These topics were not found in your files (check the spelling or the page range): "
                   + ", ".join(result["missing_focus"]))
    if result["focus_hit"]:
        st.success("⭐ Your important topics come first in the notes, quiz and revision list.")

    weak = sum(1 for c in result["contents"].values() if not c["has_definition"])
    if weak > len(result["contents"]) / 2 and not result["config"]["use_ai"]:
        st.warning("These files have few clear definitions, so rule-based output may be weak. "
                   "AI mode gives much better results.")

    stats = [("📌", len(result["topics"]), "Topics")]       # only show cards for what was created
    if "cards" in result:
        stats.append(("🃏", len(result["cards"]), "Flashcards"))
    if "quiz" in result:
        stats.append(("🎯", len(result["quiz"]), "Quiz questions"))
    stats += [("📄", result["pages"], "Pages / slides"),
              ("⏱️", f"{result['minutes']} min", "Reading time")]
    st.markdown(stat_cards_html(stats), unsafe_allow_html=True)
    st.markdown("##### 🏷️ Key topics")
    st.markdown(chips_html(result["topics"]), unsafe_allow_html=True)
    st.write("")

    names = ["📊 Dashboard"]                                # build the tab list
    for label, key in [("📖 Notes", "notes"), ("🃏 Flashcards", "cards"), ("🎯 Quiz", "quiz")]:
        if key in result:
            names.append(label)
    tabs = st.tabs(names)

    with tabs[0]:
        show_dashboard(result)
    position = 1
    if "notes" in result:
        with tabs[position]:
            show_notes(result["notes"], result)
        position += 1
    if "cards" in result:
        with tabs[position]:
            show_flashcards(result["cards"])
        position += 1
    if "quiz" in result:
        with tabs[position]:
            show_quiz(result["quiz"], result["config"])

    st.divider()
    show_downloads(result)


# ================================================================ main flow
config = sidebar()
uploaded_files = st.file_uploader(
    "📄 Upload your study files: PDF, PowerPoint, Word or text (you can select several)",
    type=SUPPORTED_TYPES + ["ppt"], accept_multiple_files=True)
if not uploaded_files:
    show_landing()
    st.stop()

files = tuple((f.name, f.getvalue()) for f in uploaded_files)       # (name, bytes) for every file
bad_files = unsupported_files(files)
if bad_files:
    st.warning("These files cannot be read: " + ", ".join(bad_files) +
               ". Old .ppt files must be saved as .pptx or PDF first (PowerPoint: File > Save As).")

raw_text, page_texts, page_sources, graphics = load_documents(files)
page_texts = [clean_symbols(page) for page in page_texts]   # remove broken bullet symbols

# "Only use these pages": blank out the other pages (page numbers stay the same)
if config["pages_text"].strip():
    keep = parse_page_ranges(config["pages_text"], len(page_texts))
    if keep:
        page_texts = [t if number in keep else "" for number, t in enumerate(page_texts, 1)]
        st.info(f"📑 Using {len(keep)} of {len(page_texts)} pages: {config['pages_text']}")
    else:
        st.warning("Could not read the page numbers. Use a format like 1-20, 25. Using all pages.")

docs = {"page_texts": page_texts, "page_sources": page_sources, "graphics": graphics, "files": files}
text = clean_text("\n".join(page_texts))
if len(text) < 200:
    st.error("Very little text was found. These may be scanned files, or the page range is empty.")
    st.stop()

signature = [(name, len(data)) for name, data in files]
if st.session_state.get("signature") != signature:                 # different files: forget the old result
    st.session_state["signature"] = signature
    st.session_state.pop("result", None)

has_result = "result" in st.session_state
st.markdown(steps_html(3 if has_result else 2), unsafe_allow_html=True)
names = ", ".join(name for name, _ in files)
st.success(f"✅ {len(files)} file(s): {names} · {len(page_texts)} pages/slides · {len(text):,} characters")
st.caption(applied_summary(config))

if not config["resources"]:
    st.warning("Choose at least one thing to create (Notes, Flashcards or Quiz) in the sidebar.")
elif st.button("🚀 Generate Resources", type="primary", use_container_width=True):
    result = generate(text, docs, config)
    if result is None:
        st.error("No usable topics were found in these files.")
    else:
        for key in list(st.session_state):                  # forget old quiz answers and card position
            if key.startswith(("quiz_", "card", "flipped", "known", "review")):
                del st.session_state[key]
        st.session_state["result"] = result
        st.toast("🎉 Your study pack is ready!")
        st.rerun()                                          # redraw the page with the new result

if "result" in st.session_state:
    if st.session_state["result"].get("config_key") != config_key(config):
        st.info("⚙️ Settings changed since the last run. Press **Generate Resources** to apply them.")
    show_results(st.session_state["result"])