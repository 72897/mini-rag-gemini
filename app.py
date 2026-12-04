import streamlit as st
from dotenv import load_dotenv
from google import genai
import hashlib
import os

from utils.loader import load_document
from utils.chunker import chunk_documents
from utils.embedder import get_embedding_model
from utils.vector_store import create_vector_store

# Load env
load_dotenv()

# Gemini Config
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

# Streamlit UI Config
st.set_page_config(page_title="Mini RAG App", layout="wide")

st.title("Mini RAG Application (Gemini)")
st.caption("RAG with Chat History + Context Memory")

if not GEMINI_API_KEY:
    st.error("GEMINI_API_KEY is not set. Add it to your .env file or app secrets.")
    st.stop()


client = genai.Client(api_key=GEMINI_API_KEY)
embedding_model = st.cache_resource(get_embedding_model, show_spinner=False)


@st.cache_resource(show_spinner=False, max_entries=5)
def build_vector_db(file_path, file_hash):
    # file_hash keeps a new file with the same name from reusing the old index
    chunks = chunk_documents(load_document(file_path))
    if not chunks:
        return None
    return create_vector_store(chunks, embedding_model())


# Initialize Chat History
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

uploaded_file = st.file_uploader("Upload PDF or TXT file", type=["pdf", "txt"])

if uploaded_file:

    os.makedirs("data", exist_ok=True)
    file_path = os.path.join("data", os.path.basename(uploaded_file.name))
    file_bytes = uploaded_file.getvalue()

    with open(file_path, "wb") as f:
        f.write(file_bytes)

    st.success("Document uploaded successfully")

    with st.spinner("Building vector database..."):
        db = build_vector_db(file_path, hashlib.sha256(file_bytes).hexdigest())

    if db is None:
        st.error("No readable text was found in this document.")
        st.stop()

    st.success("Vector database ready")

    # Chat UI
    st.subheader("Ask Questions From Document")

    user_question = st.text_input("Enter your question")

    if st.button("Ask") and user_question:

        # Retrieve relevant chunks
        with st.spinner("Retrieving relevant context..."):
            retrieved_docs = db.similarity_search(user_question, k=3)

        context_text = ""
        sources = []

        for i, doc in enumerate(retrieved_docs):
            context_text += f"\nSource {i+1}:\n{doc.page_content}\n"
            page = doc.metadata.get("page")
            name = os.path.basename(doc.metadata.get("source", "Uploaded document"))
            sources.append((name if page is None else f"{name}, page {page + 1}", doc.page_content))

        # Build chat history string
        history_text = ""
        for chat in st.session_state.chat_history[-6:]:
            history_text += f"User: {chat['question']}\nAssistant: {chat['answer']}\n"

        # Final RAG Prompt
        prompt = f"""
You are a helpful AI assistant.

Use BOTH:
1) Previous conversation history
2) Retrieved document context

Conversation History:
{history_text}

Document Context:
{context_text}

Question:
{user_question}

Rules:
- Answer ONLY from provided document context
- Use conversation history for continuity
- If answer not found say: "Not found in document"
- Mention source numbers in answer
"""

        # Gemini Response
        with st.spinner("Generating answer..."):
            try:
                response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
            except Exception as error:
                st.error(f"Gemini could not answer: {error}")
                st.stop()

        answer_text = response.text or "Gemini gave no answer. Try asking in another way."

        # Save to chat history
        st.session_state.chat_history.append({
            "question": user_question,
            "answer": answer_text
        })

        # Display Current Answer
        st.subheader("Answer")
        st.write(answer_text)

        # Display Sources
        st.subheader("Sources Used")
        for i, (name, passage) in enumerate(sources):
            with st.expander(f"Source {i + 1}: {name}"):
                st.write(passage)

    # Display Chat History
    if st.session_state.chat_history:
        st.subheader("Conversation History")

        left, right = st.columns(2)
        left.download_button(
            "Download as Markdown",
            "\n\n".join(f"**You:** {c['question']}\n\n{c['answer']}" for c in st.session_state.chat_history),
            file_name="conversation.md",
        )
        if right.button("Clear conversation"):
            st.session_state.chat_history = []
            st.rerun()

        for i, chat in enumerate(reversed(st.session_state.chat_history)):
            st.markdown(f"### User {len(st.session_state.chat_history)-i}")
            st.write(chat["question"])
            st.markdown("### Assistant")
            st.write(chat["answer"])
