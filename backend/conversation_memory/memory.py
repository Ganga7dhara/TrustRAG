
import re
from uuid import uuid4

from database.db import get_connection
from embeddings.encoder import generate_embeddings
import numpy as np


def initialize_memory_tables():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                conversation_id TEXT PRIMARY KEY,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (
                    role IN ('user', 'assistant')
                ),
                content TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(conversation_id)
                    ON DELETE CASCADE
            )
        """)


def create_conversation():
    conversation_id = str(uuid4())

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO conversations (conversation_id)
            VALUES (?)
            """,
            (conversation_id,)
        )

    return conversation_id


def save_message(conversation_id, role, content):
    if role not in ("user", "assistant"):
        raise ValueError("Invalid message role")

    if not content.strip():
        raise ValueError("Message cannot be empty")

    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO messages
            (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            (conversation_id, role, content)
        )


def get_history(conversation_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT message_id, role, content, created_at
            FROM messages
            WHERE conversation_id = ?
            ORDER BY message_id
            """,
            (conversation_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def clear_conversation(conversation_id):
    with get_connection() as connection:
        connection.execute(
            """
            DELETE FROM messages
            WHERE conversation_id = ?
            """,
            (conversation_id,)
        )


def get_relevant_memory(conversation_id, query, top_k=3):
    history = get_history(conversation_id)

    previous_questions = [
        message for message in history
        if message["role"] == "user"
    ]

    if not previous_questions:
        return []

    texts = [
        message["content"]
        for message in previous_questions
    ]

    embeddings = np.asarray(
        generate_embeddings([query] + texts),
        dtype=np.float32
    )

    # Normalize for cosine similarity
    norms = np.linalg.norm(
        embeddings,
        axis=1,
        keepdims=True
    )
    embeddings = embeddings / np.maximum(norms, 1e-12)

    query_vector = embeddings[0]
    memory_vectors = embeddings[1:]

    similarities = memory_vectors @ query_vector

    ranked = np.argsort(similarities)[::-1][:top_k]

    return [
        {
            "message_id": previous_questions[int(i)]["message_id"],
            "question": texts[int(i)],
            "similarity": round(float(similarities[i]), 4)
        }
        for i in ranked
    ]


def resolve_contextual_query(conversation_id, query):
    """
    Basic follow-up detection.
    This is a heuristic, not full coreference resolution.
    """

    history = get_history(conversation_id)

    previous_questions = [
        item["content"]
        for item in history
        if item["role"] == "user"
    ]

    if not previous_questions:
        return query

    is_followup = bool(
        re.search(
            r"\b(it|its|they|their|this|that)\b",
            query,
            flags=re.IGNORECASE
        )
    )

    if is_followup:
        return (
            f"Previous question: {previous_questions[-1]}\n"
            f"Current question: {query}"
        )

    return query
