import warnings
warnings.filterwarnings("ignore")

import streamlit as st
import os
import re
import subprocess
from dotenv import load_dotenv
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

# ── Config ────────────────────────────────────────────────
CHROMA_PATH = "chroma"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
MODEL = "gemini-3-flash-preview"

PROMPT_TEMPLATE = """
Answer the question based only on the following context:

{context}

---

Answer the question based on the above context: {question}
"""

# ── Page setup ────────────────────────────────────────────
st.set_page_config(
    page_title="RAG Knowledge Assistant",
    page_icon="📚",
    layout="wide",
)

st.markdown("""
<style>
    .main-title { font-size: 2rem; font-weight: 700; margin-bottom: 0.25rem; }
    .subtitle   { color: #888; margin-bottom: 1.5rem; }
    .source-tag {
        display: inline-block; background: #1e3a5f; color: #7ec8e3;
        border-radius: 6px; padding: 2px 10px; font-size: 0.8rem;
        margin-top: 6px;
    }
    .stChatMessage { border-radius: 12px; }
</style>
""", unsafe_allow_html=True)

# ── Helpers ───────────────────────────────────────────────

def strip_markdown(text: str) -> str:
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'`(.*?)`', r'\1', text)
    return text.strip()


@st.cache_resource(show_spinner="Loading embedding model...")
def load_db():
    emb = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    return Chroma(persist_directory=CHROMA_PATH, embedding_function=emb)


def query_rag(question: str):
    db = load_db()
    results = db.similarity_search_with_relevance_scores(question, k=3)
    if not results:
        return "No relevant content found in the database.", []

    context = "\n\n---\n\n".join([doc.page_content for doc, _ in results])
    prompt = ChatPromptTemplate.from_template(PROMPT_TEMPLATE).format(
        context=context, question=question
    )

    llm = ChatGoogleGenerativeAI(
        model=MODEL,
        google_api_key=os.environ.get("GOOGLE_API_KEY", ""),
    )
    response = llm.invoke(prompt)

    if isinstance(response.content, list):
        text = " ".join(
            p.get("text", "") for p in response.content
            if isinstance(p, dict) and p.get("type") == "text"
        )
    else:
        text = response.content

    sources = list(set(doc.metadata.get("source", "unknown") for doc, _ in results))
    return text, sources


# ── Sidebar ───────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📚 RAG Assistant")
    st.markdown("---")

    # Database info
    db_exists = os.path.exists(CHROMA_PATH)
    if db_exists:
        st.success("✅ Database loaded")
        docs = [f for f in os.listdir("data/books") if f.endswith(".md")] if os.path.exists("data/books") else []
        if docs:
            st.markdown("**Indexed documents:**")
            for doc in docs:
                st.markdown(f"• `{doc}`")
    else:
        st.warning("⚠️ No database found")

    st.markdown("---")

    # Rebuild button
    if st.button("🔄 Rebuild Database", use_container_width=True):
        with st.spinner("Building database... this may take a minute."):
            result = subprocess.run(
                ["python", "create_database.py"],
                capture_output=True, text=True, cwd=os.getcwd()
            )
            if result.returncode == 0:
                st.success("Database rebuilt successfully!")
                st.cache_resource.clear()
                st.rerun()
            else:
                st.error("Build failed. Check terminal for details.")
                st.code(result.stderr[-1000:])

    st.markdown("---")
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    st.markdown("<small>Model: **Gemini 3 Flash** · Embeddings: **MiniLM-L6-v2** (local)</small>", unsafe_allow_html=True)

# ── Main chat area ────────────────────────────────────────
st.markdown('<div class="main-title">📚 RAG Knowledge Assistant</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Ask anything about your documents</div>', unsafe_allow_html=True)

if not db_exists:
    st.info("👈 Click **Rebuild Database** in the sidebar to index your documents first.")

# Init chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Show history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            for src in msg["sources"]:
                st.markdown(f'<span class="source-tag">📄 {os.path.basename(src)}</span>', unsafe_allow_html=True)

# Chat input
if prompt := st.chat_input("Ask a question about your documents..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            answer, sources = query_rag(prompt)
        st.markdown(answer)
        if sources:
            for src in sources:
                st.markdown(f'<span class="source-tag">📄 {os.path.basename(src)}</span>', unsafe_allow_html=True)

    st.session_state.messages.append({
        "role": "assistant",
        "content": answer,
        "sources": sources,
    })
