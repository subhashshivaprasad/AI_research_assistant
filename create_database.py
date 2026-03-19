from langchain_community.document_loaders import DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from dotenv import load_dotenv
import os
import shutil

# Load environment variables from .env file
load_dotenv()

CHROMA_PATH = "chroma"
DATA_PATH = "data/books"

# Local embedding model — runs on your Mac, no API calls, no rate limits
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


def main():
    generate_data_store()


def generate_data_store():
    documents = load_documents()
    chunks = split_text(documents)
    save_to_chroma(chunks)


def load_documents():
    loader = DirectoryLoader(DATA_PATH, glob="*.md")
    documents = loader.load()
    return documents


def split_text(documents: list[Document]):
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        length_function=len,
        add_start_index=True,
    )
    chunks = text_splitter.split_documents(documents)
    print(f"Split {len(documents)} documents into {len(chunks)} chunks.")

    document = chunks[10]
    print(document.page_content)
    print(document.metadata)

    return chunks


def save_to_chroma(chunks: list[Document]):
    # Clear out the database first.
    if os.path.exists(CHROMA_PATH):
        shutil.rmtree(CHROMA_PATH)

    # Local embeddings — free, fast, no rate limits
    print(f"\nLoading local embedding model '{EMBEDDING_MODEL}'...")
    embedding_function = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    print("Embedding all chunks locally (no API calls)...")
    db = Chroma.from_documents(
        chunks, embedding_function, persist_directory=CHROMA_PATH
    )
    db.persist()
    print(f"\n✅ Saved {len(chunks)} chunks to {CHROMA_PATH}/")


if __name__ == "__main__":
    main()
