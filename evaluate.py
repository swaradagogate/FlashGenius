import csv
import os
import time

from modules.pdf_processor import read_many
from modules.text_cleaner import clean_text, split_sentences
from modules.topic_extractor import find_topics
from modules.content_builder import build_content
from modules.quiz_generator import mcq_ready, content_size

CONFIG = {"use_ai": False, "difficulty": "Intermediate", "focus_topics": [], "skip_topics": []}
FOLDER = "samples"

file_rows, topic_rows = [], []
for name in sorted(os.listdir(FOLDER)):
    path = os.path.join(FOLDER, name)
    if not os.path.isfile(path):
        continue
    with open(path, "rb") as handle:
        data = handle.read()
    start = time.time()
    _, pages, _, _ = read_many([(name, data)])
    if not pages:
        print("skipped (cannot read):", name)
        continue
    text = clean_text("\n".join(pages))
    sentences = split_sentences(text)
    topics = find_topics(text, sentences, 10, False, pages, [], [])

    contents = {}
    for topic in topics:
        content = build_content(topic, sentences, CONFIG, pages)
        if content:
            contents[topic] = content
    seconds = round(time.time() - start, 1)

    defined = sum(1 for c in contents.values() if c["has_definition"])
    ready = sum(1 for t in contents if mcq_ready(t, contents))
    file_rows.append({"file": name, "pages": len(pages), "characters": len(text),
                      "topics_found": len(topics), "topics_with_content": len(contents),
                      "with_real_definition": defined, "mcq_ready": ready, "seconds": seconds})
    for topic, content in contents.items():
        topic_rows.append({"file": name, "topic": topic, "has_definition": content["has_definition"],
                           "content_items": content_size(content),
                           "relevant_1_or_0": ""})      # YOU fill this column by hand

if not file_rows or not topic_rows:
    raise SystemExit("No usable topics found. Put your test files (PDF, PPTX, DOCX or TXT) in the samples folder first.")

with open("evaluation_files.csv", "w", newline="", encoding="utf-8-sig") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(file_rows[0].keys()))
    writer.writeheader()
    writer.writerows(file_rows)
with open("evaluation_topics.csv", "w", newline="", encoding="utf-8-sig") as handle:
    writer = csv.DictWriter(handle, fieldnames=list(topic_rows[0].keys()))
    writer.writeheader()
    writer.writerows(topic_rows)

# A short summary in the terminal
print("\nfile | pages | topics | with real definition | MCQ-ready | seconds")
for row in file_rows:
    print(f"{row['file'][:28]} | {row['pages']} | {row['topics_with_content']} | "
          f"{row['with_real_definition']} | {row['mcq_ready']} | {row['seconds']}")
total_topics = sum(r["topics_with_content"] for r in file_rows)
total_defined = sum(r["with_real_definition"] for r in file_rows)
print(f"\nOverall: {total_defined} of {total_topics} topics have a real definition "
      f"({100 * total_defined / total_topics:.0f}%)")
print("Done: evaluation_files.csv and evaluation_topics.csv")