import argparse
import warnings
import re
warnings.filterwarnings("ignore")  # Suppress deprecation warnings


def strip_markdown(text: str) -> str:
    """Remove common Markdown formatting for clean terminal output."""
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)   # **bold**
    text = re.sub(r'\*(.*?)\*', r'\1', text)         # *italic*
    text = re.sub(r'`(.*?)`', r'\1', text)           # `code`
    text = re.sub(r'^\s*\*\s+', '• ', text, flags=re.MULTILINE)  # * bullets
    return text.strip()


from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from dotenv import load_dotenv
import os

load_dotenv()

CHROMA_PATH = "chroma"
MODEL = "gemini-3-flash-preview"  # Gemini 3 Flash (correct API model ID)
EMBEDDING_MODEL = "all-MiniLM-L6-v2"  # Local embeddings — no API needed

PROMPT_TEMPLATE = """
Answer the question based only on the following context:

{context}

---

Answer the question based on the above context: {question}
"""


def main():
    # Create CLI.
    parser = argparse.ArgumentParser()
    parser.add_argument("query_text", type=str, help="The query text.")
    args = parser.parse_args()
    query_text = args.query_text

    # Prepare the DB with local embeddings.
    embedding_function = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    db = Chroma(persist_directory=CHROMA_PATH, embedding_function=embedding_function)

    # Search the DB.
    results = db.similarity_search_with_relevance_scores(query_text, k=3)
    if len(results) == 0:
        print(f"Unable to find matching results.")
        return

    context_text = "\n\n---\n\n".join([doc.page_content for doc, _score in results])
    prompt_template = ChatPromptTemplate.from_template(PROMPT_TEMPLATE)
    prompt = prompt_template.format(context=context_text, question=query_text)

    model = ChatGoogleGenerativeAI(
        model=MODEL,
        google_api_key=os.environ["GOOGLE_API_KEY"],
    )
    response = model.invoke(prompt)
    # Newer Gemini models return content as a list of dicts
    if isinstance(response.content, list):
        response_text = " ".join(
            part.get("text", "") for part in response.content
            if isinstance(part, dict) and part.get("type") == "text"
        )
    else:
        response_text = response.content

    sources = list(set(doc.metadata.get("source", "unknown") for doc, _score in results))
    print("\n" + "─" * 60)
    print(strip_markdown(response_text))
    print("\n📄 Sources:", ", ".join(sources))
    print("─" * 60)


if __name__ == "__main__":
    main()
