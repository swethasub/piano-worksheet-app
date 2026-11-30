# RAG tool backed by Postgres + pgvector.
# Ingestion writes paragraphs and their embeddings into knowledge_chunks.
# Retrieval runs a SQL similarity search and returns the closest rows.

import os

import psycopg
from pgvector.psycopg import register_vector
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_core.messages import SystemMessage, HumanMessage

# Load .env first (DATABASE_URL and OPENAI_API_KEY)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

KNOWLEDGE_FILE = os.path.join(PROJECT_ROOT, "knowledge", "piano_notes.txt")
SOURCE_NAME = "piano_notes.txt"
EMBEDDING_MODEL = "text-embedding-3-small"
TOP_K = 3
MIN_SCORE = 0.3  # starting guess; tune by measuring scores

embedder = OpenAIEmbeddings(model=EMBEDDING_MODEL)
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)


def _connect():
    # One connection per call keeps the example simple; a production app would use a pool
    conn = psycopg.connect(os.environ["DATABASE_URL"])
    register_vector(conn)  # teaches psycopg how to send and receive vectors
    return conn


def load_notes():
    # Ingestion: replace this source's rows with fresh embeddings from the notes file
    with open(KNOWLEDGE_FILE) as f:
        chunks = [p.strip() for p in f.read().split("\n\n") if p.strip()]
    vectors = embedder.embed_documents(chunks)

    with _connect() as conn:
        with conn.cursor() as cur:
            # Delete old rows for this source, so re-running never creates duplicates
            cur.execute("DELETE FROM knowledge_chunks WHERE source = %s", (SOURCE_NAME,))
            for text, vec in zip(chunks, vectors):
                cur.execute(
                    "INSERT INTO knowledge_chunks (source, content, embedding, embedding_model) "
                    "VALUES (%s, %s, %s::vector, %s)",
                    (SOURCE_NAME, text, vec, EMBEDDING_MODEL),
                )
        conn.commit()
    return len(chunks)


def _ensure_loaded():
    # Load the notes only if the table has no rows for this source yet
    with _connect() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM knowledge_chunks WHERE source = %s AND embedding_model = %s",
            (SOURCE_NAME, EMBEDDING_MODEL),
        ).fetchone()[0]
    if count == 0:
        load_notes()


def retrieve(question, k=TOP_K):
    # Search: the <=> operator is pgvector's cosine distance (smaller = more similar)
    # ::vector tells Postgres to treat the Python list as a pgvector value
    _ensure_loaded()
    q_vec = embedder.embed_query(question)
    with _connect() as conn:
        rows = conn.execute(
            "SELECT content, 1 - (embedding <=> %s::vector) AS score "
            "FROM knowledge_chunks "
            "WHERE embedding_model = %s "
            "ORDER BY embedding <=> %s::vector "
            "LIMIT %s",
            (q_vec, EMBEDDING_MODEL, q_vec, k),
        ).fetchall()
    return rows  # list of (content, score) tuples, best first


def answer_piano_question(question):
    # Same public function as before, so server.py and app.py need no changes
    top = retrieve(question)
    if not top or top[0][1] < MIN_SCORE:
        return {"answer": "I don't know. The teaching notes don't cover that question.", "sources": []}

    chunks = [content for content, _ in top]
    context = "\n\n".join(chunks)
    response = llm.invoke([
        SystemMessage(content="Answer using ONLY the context. If the context does not contain the answer, say you don't know."),
        HumanMessage(content="Context:\n" + context + "\n\nQuestion: " + question),
    ])
    return {"answer": response.content, "sources": chunks}

