
"""
TrustRAG SQLite Database Module

Supports:
- Windows development
- Linux deployment
- Configurable database storage
- Existing document and chunk operations
"""

import sqlite3
from pathlib import Path

from config import settings


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DB_PATH = settings.data_dir / "trustrag.db"


def ensure_database_directory():
    """
    Create the database directory if needed.

    The location is configured through
    TRUSTRAG_DATA_DIR.
    """
    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():
    """
    Create a SQLite connection.

    Uses a configurable database location
    compatible with Windows and Linux.
    """

    ensure_database_directory()

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    connection.execute(
        "PRAGMA busy_timeout = 30000"
    )

    return connection


# ==========================================
# DATABASE INITIALIZATION
# ==========================================

def initialize_database():
    """
    Create database tables if they do not exist.

    Existing tables and data are preserved.
    """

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

                PRIMARY KEY (
                    document_id,
                    chunk_id
                ),

                FOREIGN KEY (document_id)
                    REFERENCES documents(document_id)
                    ON DELETE CASCADE
            )
        """)


# ==========================================
# SAVE DOCUMENT
# ==========================================

def save_document(
    document_id,
    filename,
    pages,
    chunks
):
    """
    Store document metadata and chunks.
    """

    with get_connection() as connection:

        connection.execute(
            """
            INSERT INTO documents
            (
                document_id,
                filename,
                total_pages,
                total_chunks
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                document_id,
                filename,
                len(pages),
                len(chunks)
            )
        )

        connection.executemany(
            """
            INSERT INTO chunks
            (
                document_id,
                chunk_id,
                page_number,
                text
            )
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


# ==========================================
# GET DOCUMENT CHUNKS
# ==========================================

def get_chunks(document_id):
    """
    Retrieve chunks belonging to a document.
    """

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT
                chunk_id,
                page_number,
                text
            FROM chunks
            WHERE document_id = ?
            ORDER BY chunk_id
            """,
            (document_id,)
        ).fetchall()

    return [
        dict(row)
        for row in rows
    ]


# ==========================================
# GET DOCUMENT METADATA
# ==========================================

def get_document(document_id):
    """
    Retrieve document metadata.
    """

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
