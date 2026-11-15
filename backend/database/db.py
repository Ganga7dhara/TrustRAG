
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DB_PATH = BASE_DIR / "data" / "trustrag.db"

DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def get_connection():
    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                document_id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                total_pages INTEGER NOT NULL,
                total_chunks INTEGER NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS chunks (
                document_id TEXT NOT NULL,
                chunk_id INTEGER NOT NULL,
                page_number INTEGER NOT NULL,
                text TEXT NOT NULL,
                PRIMARY KEY (document_id, chunk_id),
                FOREIGN KEY (document_id)
                    REFERENCES documents(document_id)
                    ON DELETE CASCADE
            )
        """)


def save_document(document_id, filename, pages, chunks):
    with get_connection() as connection:
        connection.execute(
            """
            INSERT INTO documents
            (document_id, filename, total_pages, total_chunks)
            VALUES (?, ?, ?, ?)
            """,
            (document_id, filename, len(pages), len(chunks))
        )

        connection.executemany(
            """
            INSERT INTO chunks
            (document_id, chunk_id, page_number, text)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    document_id,
                    chunk["chunk_id"],
                    chunk["page_number"],
                    chunk["text"]
                )
                for chunk in chunks
            ]
        )


def get_chunks(document_id):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT chunk_id, page_number, text
            FROM chunks
            WHERE document_id = ?
            ORDER BY chunk_id
            """,
            (document_id,)
        ).fetchall()

    return [dict(row) for row in rows]


def get_document(document_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM documents
            WHERE document_id = ?
            """,
            (document_id,)
        ).fetchone()

    return dict(row) if row else None
