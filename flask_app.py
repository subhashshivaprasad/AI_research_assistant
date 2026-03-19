import warnings
warnings.filterwarnings("ignore")

import os
import re
import json
import subprocess
import threading
from flask import Flask, render_template, request, jsonify, Response, stream_with_context
from dotenv import load_dotenv
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()

app = Flask(__name__)

CHROMA_PATH = "chroma"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
MODEL = "gemini-3-flash-preview"

PROMPT_TEMPLATE = """
Answer the question based only on the following context:

{context}

---

Answer the question based on the above context: {question}
"""

# Cache the embedding function (expensive to reload)
_embedding_fn = None
_db = None
_db_lock = threading.Lock()


def get_db():
    global _embedding_fn, _db
    with _db_lock:
        if _embedding_fn is None:
            _embedding_fn = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        if _db is None and os.path.exists(CHROMA_PATH):
            _db = Chroma(persist_directory=CHROMA_PATH, embedding_function=_embedding_fn)
    return _db


def reload_db():
    global _db
    with _db_lock:
        _db = None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    db_exists = os.path.exists(CHROMA_PATH)
    docs = []
    if os.path.exists("data/books"):
        docs = [f for f in os.listdir("data/books") if f.endswith(".md")]
    return jsonify({"db_exists": db_exists, "documents": docs})


@app.route("/api/query", methods=["POST"])
def query():
    data = request.get_json()
    question = data.get("question", "").strip()
    if not question:
        return jsonify({"error": "No question provided"}), 400

    db = get_db()
    if db is None:
        return jsonify({"error": "Database not found. Please rebuild the database first."}), 404

    results = db.similarity_search_with_relevance_scores(question, k=3)
    if not results:
        return jsonify({"answer": "No relevant content found.", "sources": []})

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
        answer = " ".join(
            p.get("text", "") for p in response.content
            if isinstance(p, dict) and p.get("type") == "text"
        )
    else:
        answer = response.content

    sources = list(set(
        os.path.basename(doc.metadata.get("source", "unknown"))
        for doc, _ in results
    ))

    return jsonify({"answer": answer, "sources": sources})


@app.route("/api/rebuild", methods=["POST"])
def rebuild():
    def generate():
        yield "data: {\"status\": \"starting\"}\n\n"
        proc = subprocess.Popen(
            ["python", "create_database.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=os.getcwd(),
        )
        for line in proc.stdout:
            line = line.strip()
            if line:
                yield f"data: {json.dumps({'log': line})}\n\n"
        proc.wait()
        reload_db()
        if proc.returncode == 0:
            yield "data: {\"status\": \"done\"}\n\n"
        else:
            yield "data: {\"status\": \"error\"}\n\n"

    return Response(stream_with_context(generate()), mimetype="text/event-stream")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
