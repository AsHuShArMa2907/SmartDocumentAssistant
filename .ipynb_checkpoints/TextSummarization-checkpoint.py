import fitz
import re
import nltk
from nltk.tokenize import sent_tokenize

try:
    nltk.data.find("punkt")
except LookupError:
    nltk.download("punkt")


def extract_text_from_pdf(path):
    with fitz.open(path) as doc:
        return " ".join(page.get_text() for page in doc)


def preprocess(text):
    return re.sub(r"\s+", " ", text).strip()


PATTERNS = {
    "definition": ["is defined as", "refers to", "is a"],
    "process": ["involves", "consists of", "includes"],
    "impact": ["leads to", "results in", "affects"],
    "conclusion": ["in conclusion", "this study", "it can be concluded"]
}


def summarize_long_pdf(path):
    text = preprocess(extract_text_from_pdf(path))
    sentences = sent_tokenize(text)

    selected, used = [], set()

    for s in sentences:
        sl = s.lower()
        for role, keys in PATTERNS.items():
            if role not in used and any(k in sl for k in keys):
                selected.append(s)
                used.add(role)
        if len(selected) >= 4:
            break

    if len(selected) < 3:
        selected = sentences[:4]

    return ". ".join(s.rstrip(".") for s in selected) + "."
