def build_markdown(title, notes_md="", cards_md="", quiz_md=""):
    """Join notes, flashcards and quiz into one Markdown document."""
    parts = [f"# {title}", ""]
    if notes_md:
        parts += ["## Study Notes", "", notes_md]
    if cards_md:
        parts += ["## Flashcards", "", cards_md]
    if quiz_md:
        parts += ["## Quiz", "", quiz_md]
    return "\n".join(parts)


def markdown_to_pdf(md):
    """Turn the Markdown text into PDF bytes (returns None if fpdf2 is missing)."""
    try:
        from fpdf import FPDF
        pdf = FPDF()
        pdf.set_auto_page_break(True, 15)
        pdf.add_page()
        for raw in md.split("\n"):
            line = (raw.replace("…", "...").replace("→", "->").replace("–", "-")
                    .replace("—", "-").replace("’", "'").replace("“", '"').replace("”", '"'))
            line = line.encode("latin-1", "replace").decode("latin-1")   # PDF font limit
            style, size = "", 10
            if line.startswith("### "):
                line, style, size = line[4:], "B", 12
            elif line.startswith("## "):
                line, style, size = line[3:], "B", 14
            elif line.startswith("# "):
                line, style, size = line[2:], "B", 17
            elif line.startswith("**") and line.endswith("**"):
                style = "B"
            line = line.replace("**", "")
            pdf.set_font("Helvetica", style, size)
            pdf.multi_cell(0, 6, line or " ", new_x="LMARGIN", new_y="NEXT")
        return bytes(pdf.output())
    except Exception:
        return None
