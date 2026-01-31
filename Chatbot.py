# =========================================================
# Chatbot.py — FINAL VERSION (WITH RESTART SUPPORT)
# =========================================================

from TextSummarization import summarize_long_pdf
from TextTranslation import translate_long_pdf
from TextRedaction import redact_long_pdf

import json
import os
import streamlit as st

# Optional LLM (Groq)
try:
    from groq import Groq
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False


# =========================================================
# CONFIG
# =========================================================
SUPPORTED_LANGUAGES = ["english", "hindi", "spanish", "french", "german"]

STATE_START = "START"
STATE_WAITING_INTENT = "WAITING_INTENT"
STATE_WAITING_LANGUAGE = "WAITING_LANGUAGE"
STATE_WAITING_UPLOAD = "WAITING_UPLOAD"
STATE_PROCESSING = "PROCESSING"
STATE_NEXT_ACTION = "NEXT_ACTION"
STATE_CONTINUE = "WAITING_CONTINUE_ACTION"
STATE_DONE = "DONE"

TEXT_REQUIRED_STATES = {
    STATE_WAITING_INTENT,
    STATE_WAITING_LANGUAGE,
    STATE_NEXT_ACTION,
    STATE_CONTINUE,
    STATE_DONE
}


# =========================================================
# RULE-BASED FALLBACK
# =========================================================
INTENT_KEYWORDS = {
    "SUMMARIZE": ["summarize", "summary", "shorten", "brief"],
    "TRANSLATE": ["translate", "convert"],
    "REDACT": ["redact", "mask", "hide"],
    "CONTINUE": ["continue", "same"],
    "NEW_DOCUMENT": ["new document", "upload new", "new file"],
    "EXIT": ["exit", "quit", "close"]
}

RESTART_KEYWORDS = ["hi", "hello", "hey", "start", "restart"]


def rule_detect_intent(text):
    text = text.lower()
    for intent, keys in INTENT_KEYWORDS.items():
        if any(k in text for k in keys):
            return intent
    return None


def rule_extract_language(text):
    text = text.lower()
    for lang in SUPPORTED_LANGUAGES:
        if lang in text:
            return lang
    return None


# =========================================================
# LLM NLU (INTENT + LANGUAGE ONLY)
# =========================================================
def llm_detect_intent_and_language(user_input):
    api_key = os.getenv("GROQ_API_KEY") or st.secrets.get("GROQ_API_KEY")

    if not LLM_AVAILABLE or not api_key:
        return rule_detect_intent(user_input), rule_extract_language(user_input)

    try:
        client = Groq(api_key=api_key)
        prompt = f"""
        Extract intent and language only.

        Intents:
        SUMMARIZE, TRANSLATE, REDACT, CONTINUE, NEW_DOCUMENT, EXIT

        Languages:
        English, Hindi, French, German, Spanish

        Respond ONLY JSON:
        {{ "intent": "TRANSLATE", "language": "spanish" }}

        User: "{user_input}"
        """
        res = client.chat.completions.create(
            model="llama3-8b-8192",
            messages=[{"role": "user", "content": prompt}],
            temperature=0
        )
        data = json.loads(res.choices[0].message.content)
        return data.get("intent"), data.get("language")

    except Exception:
        return rule_detect_intent(user_input), rule_extract_language(user_input)


# =========================================================
# CHATBOT ENGINE
# =========================================================
def chatbot_engine(user_input, state, session):
    user_input = user_input.strip()

    if not user_input and state in TEXT_REQUIRED_STATES:
        return "Please enter a valid response.", state

    # -----------------------------------------------------
    # START
    # -----------------------------------------------------
    if state == STATE_START:
        return (
            "Hi...I’m your Smart Document Assistant.\n\n"
            "what can i do for you:\n"
            "• Summarize\n"
            "• Translate\n"
            "• Redact"
        ), STATE_WAITING_INTENT

    # -----------------------------------------------------
    # WAITING FOR INTENT
    # -----------------------------------------------------
    if state == STATE_WAITING_INTENT:
        intent, language = llm_detect_intent_and_language(user_input)
        session.setdefault("completed_actions", set())

        if not intent:
            return "Please choose an action.", STATE_WAITING_INTENT

        if intent == "TRANSLATE":
            session["intent"] = "TRANSLATE"

            if language and language.lower() in SUPPORTED_LANGUAGES:
                session["target_language"] = language.lower()
                if session.get("pdf_path"):
                    return "Processing…", STATE_PROCESSING
                return "Please upload your PDF.", STATE_WAITING_UPLOAD

            return "Which language?", STATE_WAITING_LANGUAGE

        if intent in ["SUMMARIZE", "REDACT"]:
            session["intent"] = intent
            if session.get("pdf_path"):
                return "Processing…", STATE_PROCESSING
            return "Please upload your PDF.", STATE_WAITING_UPLOAD

        if intent == "EXIT":
            return "Thank you :)", STATE_DONE

        return "Please choose a valid option.", STATE_WAITING_INTENT

    # -----------------------------------------------------
    # LANGUAGE SELECTION
    # -----------------------------------------------------
    if state == STATE_WAITING_LANGUAGE:
        lang = rule_extract_language(user_input)

        if not lang or lang not in SUPPORTED_LANGUAGES:
            return "Please choose a supported language.", STATE_WAITING_LANGUAGE

        session["target_language"] = lang

        if session.get("pdf_path"):
            return "Processing…", STATE_PROCESSING

        return "Please upload your PDF.", STATE_WAITING_UPLOAD

    # -----------------------------------------------------
    # FILE UPLOAD
    # -----------------------------------------------------
    if state == STATE_WAITING_UPLOAD:
        if session.get("awaiting_intent"):
            session.pop("awaiting_intent", None)
            return (
                "Document uploaded successfully \n\n"
                "What would you like to do?\n"
                "• Summarize\n"
                "• Translate\n"
                "• Redact"
            ), STATE_WAITING_INTENT

        return "...Analyzing the document…", STATE_PROCESSING

    # -----------------------------------------------------
    # PROCESSING
    # -----------------------------------------------------
    if state == STATE_PROCESSING:
        intent = session.get("intent")
        pdf_path = session.get("pdf_path")

        if intent == "SUMMARIZE":
            output = summarize_long_pdf(pdf_path)
            session["completed_actions"].add("SUMMARIZE")
            header = "📄 **Summary**\n\n"

        elif intent == "REDACT":
            output = redact_long_pdf(pdf_path)
            session["completed_actions"].add("REDACT")
            header = "**Redacted Document**\n\n"

        elif intent == "TRANSLATE":
            output = translate_long_pdf(pdf_path, session["target_language"])
            session["completed_actions"].add("TRANSLATE")
            header = "**Translation**\n\n"

        else:
            return "Invalid action.", STATE_WAITING_INTENT

        return (
            header + output +
            "\n\nWhat would you like to do next?\n"
            "• Continue\n"
            "• Upload new document\n"
            "• Exit"
        ), STATE_NEXT_ACTION

    # -----------------------------------------------------
    # NEXT ACTION
    # -----------------------------------------------------
    if state == STATE_NEXT_ACTION:
        intent = rule_detect_intent(user_input)

        if intent == "CONTINUE":
            return "What would you like to do next?", STATE_CONTINUE

        if intent == "NEW_DOCUMENT":
            session.clear()
            session["awaiting_intent"] = True
            return "Please upload a new document.", STATE_WAITING_UPLOAD

        if intent == "EXIT":
            return "Thank you :)", STATE_DONE

        return "Please choose a valid option.", STATE_NEXT_ACTION

    # -----------------------------------------------------
    # CONTINUE WITH SAME DOCUMENT
    # -----------------------------------------------------
    if state == STATE_CONTINUE:
        intent, language = llm_detect_intent_and_language(user_input)

        if intent == "NEW_DOCUMENT":
            session.clear()
            session["awaiting_intent"] = True
            return "Please upload a new document.", STATE_WAITING_UPLOAD

        if intent == "EXIT":
            return "Goodbye until next time ..", STATE_DONE

        if not intent:
            return "Please choose an available action.", STATE_CONTINUE

        if intent in session.get("completed_actions", set()):
            return "That action is already completed.", STATE_CONTINUE

        session["intent"] = intent

        if intent == "TRANSLATE":
            if language and language.lower() in SUPPORTED_LANGUAGES:
                session["target_language"] = language.lower()
                return "Processing…", STATE_PROCESSING
            return "Which language?", STATE_WAITING_LANGUAGE

        if intent in ["SUMMARIZE", "REDACT"]:
            return "Processing…", STATE_PROCESSING

        return "Please choose a valid option.", STATE_CONTINUE

    # -----------------------------------------------------
    # DONE (EXIT BUT ALLOW RESTART)
    # -----------------------------------------------------
    if state == STATE_DONE:
        text = user_input.lower()

        if any(k in text for k in RESTART_KEYWORDS):
            session.clear()
            return (
                "Hi... I’m your Smart Document Assistant.\n\n"
                "What can i do for you:\n"
                "• Summarize\n"
                "• Translate\n"
                "• Redact"
            ), STATE_WAITING_INTENT

        return (
            "Session ended \n\n"
            "Type **Hi**, **Hey**, or **Start** to begin again."
        ), STATE_DONE

    return "Please choose a valid option.", state
