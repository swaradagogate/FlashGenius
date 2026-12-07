import sys
import importlib
import inspect

# module -> {function name: arguments it must accept}
EXPECTED = {
    "modules.text_cleaner": {"clean_text": ["text"], "split_sentences": ["text"],
                             "shorten": ["text"], "is_heading": ["line"],
                             "is_noise_line": ["line"], "ends_unfinished": ["line"]},
    "modules.ai_helper": {"ai_available": [], "ai_name": [], "ollama_running": [],
                          "ask_ai": ["prompt"], "ask_json": ["prompt"]},
    "modules.exam_config": {"create_exam_config": ["difficulty", "pattern", "marks", "resources",
                                                   "n_topics", "num_cards", "num_quiz", "manual_mix",
                                                   "marks_each", "show_pages", "use_ai", "paper",
                                                   "focus_topics", "skip_topics", "pages_text",
                                                   "notes_style"]},
    "modules.pdf_processor": {"read_pdf": ["file_bytes"], "pages_with_graphics": ["file_bytes"],
                              "read_many": ["files"], "read_document": ["name", "file_bytes"],
                              "unsupported_files": ["files"],
                              "render_page": ["file_bytes", "page_number"],
                              "extract_page_pdf": ["file_bytes", "page_number"]},
    "modules.page_finder": {"find_pages": ["topic", "page_texts", "graphics"],
                            "has_picture": ["graphics", "page_number"],
                            "parse_page_ranges": ["text", "total_pages"]},
    "modules.content_builder": {"build_content": ["topic", "sentences", "config", "page_texts"],
                                "find_related": ["topic", "sentences", "limit"]},
    "modules.topic_extractor": {"find_topics": ["text", "sentences", "count", "use_ai", "page_texts",
                                                "focus_topics", "skip_topics"],
                                "same_topic": ["first", "second"]},
    "modules.notes_generator": {"make_notes": ["topics", "contents", "config", "extras"],
                                "make_answer": ["topic", "content", "marks", "pattern"],
                                "notes_to_md": ["notes"], "sections_to_md": ["sections"]},
    "modules.flashcard_generator": {"make_flashcards": ["topics", "contents", "config"],
                                    "flashcards_to_md": ["cards"]},
    "modules.quiz_generator": {"make_quiz": ["topics", "contents", "config"],
                               "quiz_to_md": ["quiz"]},
    "modules.analytics": {"count_mentions": ["text", "topics"], "count_pairs": ["pieces", "topics"],
                          "top_terms": ["text"], "coverage_table": ["topics", "contents"],
                          "priority_list": ["topics", "contents", "mentions", "focus_topics"],
                          "reading_minutes": ["text"]},
    "modules.charts": {"importance_chart": ["topics", "mentions"],
                       "coverage_chart": ["counts", "total_topics"]},
    "modules.styles": {},
    "modules.ui_components": {"hero_html": [], "panel_title_html": ["text"], "steps_html": ["stage"],
                              "feature_cards_html": ["features"], "stat_cards_html": ["stats"],
                              "chips_html": ["topics"], "section_cards_html": ["sections"],
                              "question_card_html": ["tag", "text"], "big_card_html": ["side", "text"],
                              "score_card_html": ["right", "total", "answered"],
                              "cloud_html": ["terms"], "concept_map_dot": ["topics", "pairs"]},
    "modules.exports": {"build_markdown": ["title"], "markdown_to_pdf": ["md"]},
    "modules.matching": {"contains_term": ["text", "term"], "count_term": ["text", "term"],
                         "blank_term": ["text", "term"]},
}

# names (not functions) that other files import from a module
NAMES = {"modules.exam_config": ["MIXED_PATTERN", "TYPE_NAMES", "DEFAULT_WEIGHTS",
                                 "NOTES_FULL", "NOTES_BY_MARKS"],
         "modules.styles": ["CSS", "COLORS", "SECTION_STYLE"],
         "modules.analytics": ["SECTIONS"],
         "modules.pdf_processor": ["SUPPORTED_TYPES"]}

wanted = sys.argv[1:]                                  # e.g.  python check_files.py text_cleaner
for module_name, functions in EXPECTED.items():
    if wanted and module_name.split(".")[-1] not in wanted:
        continue                                       # not the module we were asked to check
    try:
        module = importlib.import_module(module_name)
    except Exception as error:                         # the file is missing or has an error
        print("❌", module_name, "->", error)
        continue
    problems = []
    for name, arguments in functions.items():
        if not hasattr(module, name):
            problems.append(f"missing function {name}")
            continue
        accepted = list(inspect.signature(getattr(module, name)).parameters)
        for argument in arguments:
            if argument not in accepted:
                problems.append(f"{name}() does not accept '{argument}'")
    for name in NAMES.get(module_name, []):
        if not hasattr(module, name):
            problems.append(f"missing {name}")
    print("❌" if problems else "✅", module_name, *problems)