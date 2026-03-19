# 🦜 LangChain RAG Tutorial — Project Template

Based on [pixegami/langchain-rag-tutorial](https://github.com/pixegami/langchain-rag-tutorial).

A local Retrieval-Augmented Generation (RAG) application using **LangChain**, **ChromaDB**, and **OpenAI**. It loads Markdown documents, splits them into chunks, stores them in a Chroma vector database, and lets you query them in natural language.

---

## Project Structure

```
Rag_Project/
├── data/
│   └── books/          ← Put your .md documents here
├── chroma/             ← Auto-generated ChromaDB (gitignored)
├── create_database.py  ← Ingests docs → splits → saves to Chroma
├── query_data.py       ← CLI to query the Chroma DB with an LLM
├── compare_embeddings.py ← Utility: compare word embeddings
├── requirements.txt
└── .env                ← Your OpenAI API key (not committed)
```

---

## Setup

### 1. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

> **macOS** — install `onnxruntime` via conda first (chromadb dependency):
> ```bash
> conda install onnxruntime -c conda-forge
> ```
> **Windows** — install [Microsoft C++ Build Tools](https://github.com/bycloudai/InstallVSBuildToolsWindows?tab=readme-ov-file) first, then install `onnxruntime`.

```bash
pip install -r requirements.txt
pip install "unstructured[md]"
```

### 3. Add your OpenAI API key

```bash
cp .env.example .env
# open .env and set your OPENAI_API_KEY
```

---

## Usage

### Step 1 — Add documents

Place your `.md` files inside `data/books/`.

### Step 2 — Create the database

```bash
python create_database.py
```

This will:
- Load all `.md` files from `data/books/`
- Split them into chunks (size: 300, overlap: 100)
- Embed and persist them to the `chroma/` directory

### Step 3 — Query the database

```bash
python query_data.py "How does Alice meet the Mad Hatter?"
```

The script will:
1. Embed your query
2. Retrieve the top 3 most similar chunks from ChromaDB
3. Pass them as context to `ChatOpenAI` and print the response + sources

### (Optional) Compare embeddings

```bash
python compare_embeddings.py
```

Prints the embedding vector for the word "apple" and the cosine distance between "apple" and "iphone".

---

## How It Works

```
[.md files]
    │
    ▼
DirectoryLoader → RecursiveCharacterTextSplitter
    │  (chunk_size=300, chunk_overlap=100)
    ▼
OpenAIEmbeddings → ChromaDB (persisted locally)
    │
    ▼  (at query time)
similarity_search (k=3, score ≥ 0.7)
    │
    ▼
ChatPromptTemplate → ChatOpenAI → Response + Sources
```

---

## References

- 📺 [YouTube Tutorial — RAG+LangChain Python Project](https://www.youtube.com/watch?v=tcqEUSNCn8I)
- 🐙 [Original Repo — pixegami/langchain-rag-tutorial](https://github.com/pixegami/langchain-rag-tutorial)
- 📖 [LangChain Docs](https://python.langchain.com/)
- 🗄️ [ChromaDB Docs](https://docs.trychroma.com/)
