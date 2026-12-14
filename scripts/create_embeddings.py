
# Generate and store embeddings for legal provisions.

import json
import sqlite3
from pathlib import Path
from fastembed import TextEmbedding

DATABASE_PATH = Path("data/database/legal_research.db")

MODEL_NAME = "BAAI/bge-small-en-v1.5"


def create_embeddings():
    print("Loading embedding model...")

    model = TextEmbedding(MODEL_NAME)

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS provision_embeddings (
                provision_id INTEGER PRIMARY KEY,
                embedding TEXT NOT NULL,
                model_name TEXT NOT NULL,
                FOREIGN KEY (provision_id)
                    REFERENCES provisions(id)
            )
        """)

        rows = connection.execute("""
            SELECT
                provisions.id,
                documents.title,
                provisions.provision_number,
                provisions.title,
                provisions.content
            FROM provisions
            JOIN documents
                ON documents.id = provisions.document_id
            ORDER BY provisions.id
        """).fetchall()

        print("Legal provisions found:", len(rows))

        texts = []

        for row in rows:
            document_title = row[1]
            provision_number = row[2]
            provision_title = row[3]
            content = row[4]

            text = (
                f"{document_title}. "
                f"Provision {provision_number}. "
                f"{provision_title}. "
                f"{content}"
            )

            texts.append(text)

        print("Generating embeddings...")

        vectors = list(model.embed(texts))

        # Replace old embeddings when regenerating.
        connection.execute(
            "DELETE FROM provision_embeddings"
        )

        for row, vector in zip(rows, vectors):
            connection.execute(
                """
                INSERT INTO provision_embeddings (
                    provision_id,
                    embedding,
                    model_name
                )
                VALUES (?, ?, ?)
                """,
                (
                    row[0],
                    json.dumps(vector.tolist()),
                    MODEL_NAME
                )
            )

        connection.commit()

        print("\nEmbedding generation completed!")
        print("Embeddings saved:", len(vectors))
        print("Vector dimensions:", len(vectors[0]))

    finally:
        connection.close()


if __name__ == "__main__":
    create_embeddings()
