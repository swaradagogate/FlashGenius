tests = []


def test(name):
    def wrap(function):
        tests.append((name, function))
        return function
    return wrap


@test("text_cleaner.shorten removes a trailing comma")
def _():
    from modules.text_cleaner import shorten
    return shorten("good convergence,", 50) == "good convergence"


@test("text_cleaner.clean_symbols removes broken bullets")
def _():
    from modules.text_cleaner import clean_symbols
    return "\ufffd" not in clean_symbols("a \ufffd b") and "\ue000" not in clean_symbols("a \ue000 b")


@test("text_cleaner.is_noise_line drops formulas")
def _():
    from modules.text_cleaner import is_noise_line
    return is_noise_line("{I}O = [W]T {O}H n x 1 n x m m x 1")


@test("content_builder.fix_subject puts the topic name back")
def _():
    from modules.content_builder import fix_subject
    return fix_subject("Stochastic Gradient", "is a variant of Gradient Descent").startswith("Stochastic Gradient is")


@test("content_builder.pick_definition returns 3 values")
def _():
    from modules.content_builder import pick_definition
    return len(pick_definition("SGD", ["SGD is a method that updates weights one example at a time."])) == 3


@test("quiz_generator has mcq_ready (strict MCQs)")
def _():
    from modules.quiz_generator import mcq_ready
    contents = {"X": {"definition": "LR? Momentum Key Advantage Key Drawback.", "has_definition": False}}
    return mcq_ready("X", contents) is False


@test("pdf_processor cleans symbols when reading files")
def _():
    from modules.pdf_processor import read_many
    data = ("Hello \ufffd world this is a long enough test line. " * 5).encode("utf-8")
    page_texts = read_many([("a.txt", data)])[1]
    return len(page_texts) > 0 and all("\ufffd" not in page for page in page_texts)


@test("flashcard_generator skips weak definitions")
def _():
    from modules.flashcard_generator import make_flashcards
    contents = {"X": {"definition": "LR? Momentum Key Advantage Key Drawback.", "has_definition": False,
                      "explanation": [], "applications": [], "advantages": [], "example": []}}
    return make_flashcards(["X"], contents, {"pattern": "University Exam", "num_cards": 5}) == []


@test("matching: 'API' does not match inside 'rapid'")
def _():
    from modules.matching import contains_term, blank_term
    return (not contains_term("rapid development", "API")
            and contains_term("the API gateway", "API")
            and blank_term("rapid API use", "API") == "rapid _____ use")


@test("text_cleaner.shorten removes broken symbols of every kind")
def _():
    from modules.text_cleaner import shorten
    return shorten("\ufffd Optimizer \ue000 works \u0001 well", 60) == "Optimizer works well"


@test("content_builder: 'Specifically, it scales the learning rate...' is not a definition of Learning Rate")
def _():
    from modules.content_builder import pick_definition
    context = ["Specifically, it scales the learning rate of each parameter based on the historical gradients."]
    return pick_definition("Learning Rate", context)[1] is False


@test("content_builder: 'SGD aims to ...' is a definition of SGD")
def _():
    from modules.content_builder import pick_definition
    context = ["SGD aims to minimise the cost function by using only a single training example at a time."]
    return pick_definition("SGD", context)[1] is True


@test("quiz_generator: a mock paper has no repeated questions")


def _():
    from modules.quiz_generator import make_quiz
    contents = {}
    for name in ["Alpha One", "Beta Two", "Gamma Three"]:
        contents[name] = {"definition": f"{name} is a method used for testing the quiz code.",
                          "has_definition": True, "explanation": ["one explanation sentence for testing"],
                          "steps": [], "example": [], "applications": [], "advantages": [],
                          "disadvantages": []}
    config = {"pattern": "Mock paper (I know some details)", "manual_mix": None, "num_quiz": 8,
              "focus_topics": [], "marks_each": {"mcq": 1, "define": 2, "short": 3, "long": 5},
              "paper": {"total": 10, "types": ["define", "long"], "counts": {"define": 3, "long": 0}}}
    quiz = make_quiz(list(contents), contents, config)
    questions = [q["question"] for q in quiz]
    return len(questions) == len(set(questions))

@test("content_builder: the RMSprop sentence defines RMSProp but not Adaptive Learning")
def _():
    from modules.content_builder import pick_definition
    context = ["RMSprop (Root Mean Square Propagation) is an adaptive learning rate optimisation algorithm designed to address"]
    return (pick_definition("Adaptive Learning", context)[1] is False
            and pick_definition("RMSProp", context)[1] is True)

@test("quiz_generator: definition questions still appear when MCQs use the same topics")
def _():
    from modules.quiz_generator import make_quiz
    contents = {}
    for name in ["Alpha One", "Beta Two", "Gamma Three", "Delta Four", "Epsilon Five"]:
        contents[name] = {"definition": f"{name} is a method used for testing the quiz code.",
                          "has_definition": True, "explanation": ["one explanation sentence for testing"],
                          "steps": [], "example": [], "applications": [], "advantages": [],
                          "disadvantages": []}
    config = {"pattern": "Mock paper (I know some details)", "manual_mix": None, "num_quiz": 8,
              "focus_topics": [], "marks_each": {"mcq": 1, "define": 2, "short": 3, "long": 5},
              "paper": {"total": 6, "types": ["mcq", "define"], "counts": {"mcq": 4, "define": 1}}}
    quiz = make_quiz(list(contents), contents, config)
    return sum(1 for q in quiz if q["type"] == "Define") == 1

for name, function in tests:
    try:
        ok = bool(function())
    except Exception as error:
        ok = False
        name += f"  ({type(error).__name__}: {error})"
    print("✅" if ok else "❌", name)