import fitz
from deep_translator import GoogleTranslator
from langdetect import detect

LANGS = {
    "english": "en",
    "hindi": "hi",
    "french": "fr",
    "german": "de",
    "spanish": "es"
}

MAX_CHARS = 4500


def extract_text_from_pdf(path):
    with fitz.open(path) as doc:
        return "\n".join(page.get_text() for page in doc)


def chunk_text(text):
    words, chunks, current = text.split(), [], ""
    for w in words:
        if len(current) + len(w) < MAX_CHARS:
            current += w + " "
        else:
            chunks.append(current.strip())
            current = w + " "
    if current:
        chunks.append(current.strip())
    return chunks


def translate_long_pdf(path, target_language):
    if target_language not in LANGS:
        return "Unsupported language."

    text = extract_text_from_pdf(path)
    source_lang = detect(text[:1000])

    if source_lang == LANGS[target_language]:
        return "Document is already in selected language."

    translator = GoogleTranslator(source=source_lang, target=LANGS[target_language])
    translated = [translator.translate(chunk) for chunk in chunk_text(text)]
    return " ".join(translated)
