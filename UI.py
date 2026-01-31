import streamlit as st
import tempfile
from Chatbot import chatbot_engine

st.set_page_config(page_title="Smart Document Assistant")
st.title("📄 Smart Document Assistant")

if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.state = "START"
    st.session_state.session = {}

if not st.session_state.messages:
    msg, st.session_state.state = chatbot_engine("", "START", st.session_state.session)
    st.session_state.messages.append({"role": "assistant", "content": msg})

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

if st.session_state.state == "WAITING_UPLOAD":
    uploaded_file = st.file_uploader("Upload PDF", type=["pdf"])
    if uploaded_file:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(uploaded_file.read())
            st.session_state.session["pdf_path"] = tmp.name

        reply, st.session_state.state = chatbot_engine("", "WAITING_UPLOAD", st.session_state.session)
        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.rerun()

if st.session_state.state == "PROCESSING":
    with st.spinner("Processing document..."):
        reply, st.session_state.state = chatbot_engine("", "PROCESSING", st.session_state.session)
    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.rerun()

if user_input := st.chat_input("Type your message"):
    st.session_state.messages.append({"role": "user", "content": user_input})
    reply, st.session_state.state = chatbot_engine(
        user_input,
        st.session_state.state,
        st.session_state.session
    )
    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.rerun()
