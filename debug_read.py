import os
from modules.pdf_processor import read_pdf, read_pptx, pages_with_graphics, file_kind

FOLDER = "samples"
for name in sorted(os.listdir(FOLDER)):
    path = os.path.join(FOLDER, name)
    if not os.path.isfile(path):
        continue
    with open(path, "rb") as handle:
        data = handle.read()
    print("\n==", name, "| size in bytes:", len(data))
    try:
        kind = file_kind(name)
        if kind == "pdf":
            pages = read_pdf(data)[1]
            print("pdf pages:", len(pages))
            print("graphics flags:", len(pages_with_graphics(data)))
        elif kind == "pptx":
            pages, flags = read_pptx(data)
            print("pptx slides:", len(pages))
    except Exception as error:
        print("ERROR:", type(error).__name__, error)