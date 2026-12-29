import streamlit as st
from dotenv import load_dotenv

from agent import SYSTEM_PROMPT, run_agent
from rag.retrieval import build_index

load_dotenv()
st.set_page_config(page_title="UniGuide", page_icon="🎓")
st.title("🎓 UniGuide — Emma, your Academic Advisor")
state = st.session_state
state.setdefault("history", [])   # sent to the model
state.setdefault("chat", [])      # shown on screen
state.setdefault("index", [])

with st.sidebar:
    if st.button("New Conversation"):
        state.history, state.chat = [], []
    upload = st.file_uploader("University document", type="docx")
    if upload and state.get("file_id") != upload.file_id:
        try:
            with st.spinner("Indexing..."):
                state.index = build_index(upload, upload.name)
            state.file_id = upload.file_id
        except Exception as error:
            state.index = []
            st.error(f"Indexing failed: {error}")
    st.caption(f"{len(state.index)} chunks indexed")
    prompt = st.text_area("System prompt", SYSTEM_PROMPT, height=250)
    temperature = st.slider("Temperature", 0.0, 1.5, 0.2, 0.1)
    max_tokens = st.slider("Maximum output tokens", 100, 2000, 600, 50)


def show(message):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            st.caption("Sources searched:  \n" + "  \n".join(message["sources"]))


for item in state.chat:
    show(item)

if question := st.chat_input("Ask Emma..."):
    state.chat.append({"role": "user", "content": question})
    show(state.chat[-1])
    history = state.history + [{"role": "user", "content": question}]
    try:
        with st.spinner("Thinking..."):
            answer, sources = run_agent(history, prompt, state.index, temperature, max_tokens)
        state.history = history
        state.chat.append({"role": "assistant", "content": answer, "sources": sources})
        show(state.chat[-1])
    except Exception as error:
        st.error(f"Model request failed: {error}")
