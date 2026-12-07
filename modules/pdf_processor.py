import io
import hashlib
import unicodedata
from pypdf import PdfReader, PdfWriter
from modules.text_cleaner import clean_symbols

try:
    import pymupdf as fitz           # PyMuPDF (new name): draws PDF pages as images
except ImportError:
    try:
        import fitz                  # PyMuPDF (old name)
    except ImportError:
        fitz = None                  # the app still works without it, just without page images

try:
    from pptx import Presentation    # python-pptx: reads PowerPoint files
    from pptx.enum.shapes import MSO_SHAPE_TYPE
except ImportError:
    Presentation = None

# File types the app can read
SUPPORTED_TYPES = ["pdf", "pptx", "docx", "txt"]


def file_kind(name):
    """'Notes.PPTX' -> 'pptx'"""
    return name.lower().rsplit(".", 1)[-1] if "." in name else ""


def unsupported_files(files):
    """Names of uploaded files this app cannot read (for example old .ppt files)."""
    return [name for name, _ in files if file_kind(name) not in SUPPORTED_TYPES]


# ---------------------------------------------------------------- PDF
def read_pdf(file_bytes):
    """Return (all text, list with the text of each page) for ONE pdf."""
    reader = PdfReader(io.BytesIO(file_bytes))
    page_texts = []
    for page in reader.pages:
        text = page.extract_text() or ""
        page_texts.append(unicodedata.normalize("NFKC", text))   # fix ligatures such as 'ﬁ'
    return "\n".join(page_texts), page_texts


def pages_with_graphics(file_bytes):
    """For every page: True if it contains a picture or a drawing (likely a diagram)."""
    if fitz is None:
        return []
    document = fitz.open(stream=file_bytes, filetype="pdf")
    flags = []
    for page in document:
        has_picture = len(page.get_images()) > 0
        has_drawing = len(page.get_drawings()) > 15      # raise 15 if too many pages are flagged
        flags.append(has_picture or has_drawing)
    return flags


# ---------------------------------------------------------------- PowerPoint
def shape_kind(shape):
    """The type of a slide shape (picture, group, ...). Some shapes cannot tell: then None."""
    try:
        return shape.shape_type
    except Exception:
        return None


def shape_lines(shape):
    """All text lines inside one shape (text boxes, groups of shapes and tables)."""
    lines = []
    if shape_kind(shape) == MSO_SHAPE_TYPE.GROUP:
        for inner in shape.shapes:                       # a group contains more shapes
            lines += shape_lines(inner)
    elif shape.has_text_frame:
        for paragraph in shape.text_frame.paragraphs:
            text = paragraph.text.strip()
            if text:
                lines.append(text)
    elif getattr(shape, "has_table", False) and shape.has_table:
        for row in shape.table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                lines.append(" | ".join(cells))
    return lines


def is_graphic(shape):
    """True for pictures, charts and groups of drawn shapes (likely a diagram)."""
    if getattr(shape, "has_chart", False) and shape.has_chart:
        return True
    return shape_kind(shape) in (MSO_SHAPE_TYPE.PICTURE, MSO_SHAPE_TYPE.GROUP)


def read_pptx(file_bytes):
    """Return (list with the text of each slide, list of 'slide has a picture' flags)."""
    if Presentation is None:
        raise ImportError("python-pptx is not installed")
    presentation = Presentation(io.BytesIO(file_bytes))
    page_texts, flags = [], []
    for slide in presentation.slides:
        title = slide.shapes.title                        # the title goes first: it names the topic
        lines = shape_lines(title) if title is not None else []
        has_graphic = False
        for shape in slide.shapes:
            if title is not None and shape.shape_id == title.shape_id:
                continue                                  # the title was already added
            lines += shape_lines(shape)
            if is_graphic(shape):
                has_graphic = True
        if slide.has_notes_slide:                         # speaker notes often hold explanations
            notes = slide.notes_slide.notes_text_frame
            if notes is not None and notes.text.strip():
                lines.append(notes.text.strip())
        page_texts.append(unicodedata.normalize("NFKC", "\n".join(lines)))
        flags.append(has_graphic)
    return page_texts, flags


# ---------------------------------------------------------------- Word and text files
def chunk_lines(lines, size=35):
    """Documents have no pages, so every `size` lines count as one page."""
    pages = ["\n".join(lines[i:i + size]) for i in range(0, len(lines), size)]
    return pages, [False] * len(pages)


def read_docx(file_bytes):
    from docx import Document                              # python-docx: reads Word files
    document = Document(io.BytesIO(file_bytes))
    lines = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    return chunk_lines([unicodedata.normalize("NFKC", line) for line in lines])


def read_txt(file_bytes):
    text = unicodedata.normalize("NFKC", file_bytes.decode("utf-8", errors="ignore"))
    return chunk_lines([line.strip() for line in text.split("\n") if line.strip()])


# ---------------------------------------------------------------- all file types together
def read_document(name, file_bytes):
    """Read one file of any supported type. Returns (page texts, graphic flags, kind),
    or None if the file cannot be read."""
    kind = file_kind(name)
    try:
        if kind == "pdf":
            page_texts = read_pdf(file_bytes)[1]
            flags = pages_with_graphics(file_bytes)
        elif kind == "pptx":
            page_texts, flags = read_pptx(file_bytes)
        elif kind == "docx":
            page_texts, flags = read_docx(file_bytes)
        elif kind == "txt":
            page_texts, flags = read_txt(file_bytes)
        else:
            return None
    except Exception:
        return None                                       # a damaged or unreadable file is skipped
    return page_texts, flags, kind


def read_many(files):
    """Read several files and join them. `files` is a list of (name, bytes).
    Pages are numbered 1, 2, 3 ... across ALL files; page_sources remembers
    which file and which page of that file each number belongs to.
    A file whose content is identical to an earlier one is skipped.
    Broken bullet symbols are removed from every page."""
    all_text, page_texts, page_sources, graphics = [], [], [], []
    seen = set()                                          # fingerprints of the files already read
    for file_index, (name, file_bytes) in enumerate(files):
        fingerprint = hashlib.md5(file_bytes).hexdigest() # same content gives the same fingerprint
        if fingerprint in seen:
            continue                                      # an exact copy: do not count it twice
        seen.add(fingerprint)

        document = read_document(name, file_bytes)
        if document is None:
            continue                                      # unsupported or unreadable file
        pages, flags, kind = document
        pages = [clean_symbols(page) for page in pages]   # no '�' in notes or page text
        all_text.append("\n".join(pages))
        for local_number, page_text in enumerate(pages, 1):
            page_texts.append(page_text)
            page_sources.append({"file": file_index, "name": name,
                                 "page": local_number, "kind": kind})
            has_graphic = flags[local_number - 1] if local_number - 1 < len(flags) else False
            graphics.append(has_graphic)
    return "\n".join(all_text), page_texts, page_sources, graphics


# ---------------------------------------------------------------- page images (PDF only)
def render_page(file_bytes, page_number, zoom=1.3):
    """Draw one page (numbered from 1) as a PNG image. Returns None if PyMuPDF is missing."""
    if fitz is None:
        return None
    document = fitz.open(stream=file_bytes, filetype="pdf")
    page = document[page_number - 1]                      # PyMuPDF counts pages from 0
    picture = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom))
    return picture.tobytes("png")


def extract_page_pdf(file_bytes, page_number):
    """Make a new small PDF that contains only one page of the original."""
    reader = PdfReader(io.BytesIO(file_bytes))
    writer = PdfWriter()
    writer.add_page(reader.pages[page_number - 1])
    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()
