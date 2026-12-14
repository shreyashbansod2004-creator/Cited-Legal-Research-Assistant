
# Create and initialize the complete SQLite database.

import sqlite3
from pathlib import Path

DATABASE_DIR = Path("data/database")
DATABASE_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATABASE_DIR / "legal_research.db"


def create_database():
    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        connection.executescript("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                source_type TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS provisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                provision_number TEXT,
                title TEXT,
                content TEXT NOT NULL,
                start_page INTEGER,
                end_page INTEGER,
                FOREIGN KEY (document_id)
                    REFERENCES documents(id)
            );

            CREATE TABLE IF NOT EXISTS provision_embeddings (
                provision_id INTEGER PRIMARY KEY,
                embedding TEXT NOT NULL,
                model_name TEXT NOT NULL,
                FOREIGN KEY (provision_id)
                    REFERENCES provisions(id)
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS provisions_fts
            USING fts5(
                title,
                content,
                content='provisions',
                content_rowid='id'
            );

            CREATE TABLE IF NOT EXISTS research_threads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS research_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                used_sources_json TEXT NOT NULL DEFAULT '[]',
                citation_verification_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (thread_id)
                    REFERENCES research_threads(id)
                    ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS pinned_provisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                thread_id INTEGER NOT NULL,
                provision_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(thread_id, provision_id),
                FOREIGN KEY (thread_id)
                    REFERENCES research_threads(id)
                    ON DELETE CASCADE,
                FOREIGN KEY (provision_id)
                    REFERENCES provisions(id)
                    ON DELETE CASCADE
            );
        """)

        connection.commit()

        print("Complete database initialized successfully!")
        print(f"Location: {DATABASE_PATH}")

    finally:
        connection.close()


if __name__ == "__main__":
    create_database()
