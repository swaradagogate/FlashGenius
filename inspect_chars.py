import glob
from modules.pdf_processor import read_many

path = glob.glob("samples/Optimisers*")[0]
with open(path, "rb") as handle:
    pages = read_many([(path, handle.read())])[1]

odd = {}
for page in pages:
    for ch in page:
        if ord(ch) > 0x2000 or (ord(ch) < 32 and ch != "\n"):
            odd[ch] = odd.get(ch, 0) + 1
for ch, count in sorted(odd.items(), key=lambda item: -item[1])[:15]:
    print(hex(ord(ch)), ascii(ch), count)