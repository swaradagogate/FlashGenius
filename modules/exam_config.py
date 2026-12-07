# The pattern for students who know some details about the paper
MIXED_PATTERN = "Mock paper (I know some details)"

# Name shown to the user -> short name used in the code
TYPE_NAMES = {"MCQ": "mcq", "Definition": "define",
              "Short note": "short", "Theory (long answer)": "long"}

# When the user does not say how many questions of a type, the app uses these weights
DEFAULT_WEIGHTS = {"mcq": 25, "define": 25, "short": 20, "long": 30}

# The two ways to write the notes
NOTES_FULL = "Full study notes"
NOTES_BY_MARKS = "Exam answer (by marks)"


def create_exam_config(difficulty, pattern, marks, resources, n_topics, num_cards,
                       num_quiz, manual_mix, marks_each, show_pages, use_ai,
                       paper, focus_topics, skip_topics, pages_text,
                       notes_style=NOTES_FULL):
    """Collect every sidebar choice in one dictionary that all modules can read."""
    return {
        "difficulty": difficulty,          # Beginner / Intermediate / Advanced (used in AI mode)
        "pattern": pattern,                # Mock paper / University / MCQ / Interview / Custom
        "marks": marks,                    # marks per answer in 'by marks' notes (2, 5 or 10)
        "resources": resources,            # which of Notes / Flashcards / Quiz to make
        "n_topics": n_topics,
        "num_cards": num_cards,
        "num_quiz": num_quiz,
        "manual_mix": manual_mix,          # None, or (mcq, short, long) typed by the user
        "marks_each": marks_each,          # {"mcq": 1, "define": 2, "short": 3, "long": 5}
        "show_pages": show_pages,          # show the PDF's own pages next to the notes?
        "use_ai": use_ai,
        "paper": paper,                    # Mock paper: {"total": 20, "types": [...], "counts": {...}}
        "focus_topics": focus_topics,      # topics the teacher said are important
        "skip_topics": skip_topics,        # topics to leave out
        "pages_text": pages_text,          # e.g. "1-20, 25" (empty = all pages)
        "notes_style": notes_style,        # full study notes, or exam answers shaped by marks
    }
