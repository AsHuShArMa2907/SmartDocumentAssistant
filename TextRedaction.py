# =========================================================
# TextRedaction.py
# Deterministic PII Redaction Module (Enterprise-safe)
# =========================================================

import fitz
import re

# =========================================================
# PII REGEX PATTERNS
# =========================================================

# Email addresses
EMAIL_PATTERN = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"

# Indian phone numbers:
# +91-98765-43210
# +91 9876543210
# 9876543210
PHONE_PATTERN = r"\b(?:\+91[-\s]?)?[6-9]\d{4}[-\s]?\d{5}\b"

# Dates (DOB):
# 14-08-1996
# 03/11/2025
DOB_PATTERN = r"\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b"

# IPv4 addresses
IP_PATTERN = r"\b(?:\d{1,3}\.){3}\d{1,3}\b"


# =========================================================
# PDF TEXT EXTRACTION
# =========================================================
def extract_text_from_pdf(pdf_path):
    with fitz.open(pdf_path) as doc:
        return " ".join(page.get_text() for page in doc)


# =========================================================
# CORE REDACTION LOGIC
# =========================================================
def redact_text(text):
    # Redact in safe order
    text = re.sub(EMAIL_PATTERN, "[REDACTED EMAIL]", text)
    text = re.sub(PHONE_PATTERN, "[REDACTED PHONE]", text)
    text = re.sub(DOB_PATTERN, "[REDACTED DOB]", text)
    text = re.sub(IP_PATTERN, "[REDACTED IP]", text)

    return text


# =========================================================
# PIPELINE ENTRY POINT
# =========================================================
def redact_long_pdf(pdf_path):
    raw_text = extract_text_from_pdf(pdf_path)
    return redact_text(raw_text)


# =========================================================
# STANDALONE TEST (OPTIONAL)
# =========================================================
if __name__ == "__main__":
    test_pdf = "sample.pdf"
    print(redact_long_pdf(test_pdf))
