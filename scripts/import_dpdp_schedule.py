import json
import sqlite3
from pathlib import Path

from fastembed import TextEmbedding


DATABASE_PATH = Path("data/database/legal_research.db")
PROVISIONS_PATH = Path("data/processed/DPDT_11082024_provisions.json")
SCHEDULES_PATH = Path("data/processed/DPDT_11082024_schedules.json")

MODEL_NAME = "BAAI/bge-small-en-v1.5"


def main():
    provisions = json.loads(
        PROVISIONS_PATH.read_text(encoding="utf-8")
    )
    schedules = json.loads(
        SCHEDULES_PATH.read_text(encoding="utf-8")
    )

    section_44 = [
        item for item in provisions
        if str(item.get("number")) == "44"
    ]

    if len(section_44) != 1:
        raise ValueError("Expected exactly one parsed Section 44.")

    if len(schedules) != 1:
        raise ValueError("Expected exactly one DPDP Act Schedule.")

    section = section_44[0]
    schedule = schedules[0]

    print("Loading embedding model...")
    model = TextEmbedding(MODEL_NAME)

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        document = connection.execute(
            "SELECT id FROM documents WHERE filename = ?",
            ("DPDT_11082024.pdf",)
        ).fetchone()

        if not document:
            raise ValueError("DPDP Act document was not found.")

        document_id = document[0]

        existing_section = connection.execute(
            """
            SELECT id
            FROM provisions
            WHERE document_id = ?
              AND provision_number = '44'
            """,
            (document_id,)
        ).fetchone()

        if not existing_section:
            raise ValueError("Existing Section 44 was not found.")

        section_id = existing_section[0]

        existing_schedule = connection.execute(
            """
            SELECT id
            FROM provisions
            WHERE document_id = ?
              AND provision_number = 'Schedule 1'
            """,
            (document_id,)
        ).fetchone()

        if existing_schedule:
            raise ValueError(
                "Schedule 1 already exists. No changes were made."
            )

        section_text = section["text"].strip()
        schedule_text = schedule["text"].strip()

        section_embedding_text = (
            "Digital Personal Data Protection Act, 2023. "
            "Provision 44. "
            f"{section['title']}. "
            f"{section_text}"
        )

        schedule_embedding_text = (
            "Digital Personal Data Protection Act, 2023. "
            "Provision Schedule 1. "
            "Schedule — Penalties. "
            f"{schedule_text}"
        )

        print("Generating embeddings for Section 44 and Schedule...")
        vectors = list(
            model.embed([
                section_embedding_text,
                schedule_embedding_text
            ])
        )

        connection.execute("BEGIN IMMEDIATE")

        connection.execute(
            """
            UPDATE provisions
            SET title = ?,
                content = ?,
                start_page = ?,
                end_page = ?
            WHERE id = ?
              AND document_id = ?
            """,
            (
                section["title"],
                section_text,
                section["start_page"],
                section["end_page"],
                section_id,
                document_id
            )
        )

        cursor = connection.execute(
            """
            INSERT INTO provisions (
                document_id,
                provision_number,
                title,
                content,
                start_page,
                end_page
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                document_id,
                "Schedule 1",
                "Schedule — Penalties",
                schedule_text,
                schedule["start_page"],
                schedule["end_page"]
            )
        )

        schedule_id = cursor.lastrowid

        for provision_id, vector in zip(
            [section_id, schedule_id],
            vectors
        ):
            connection.execute(
                """
                INSERT INTO provision_embeddings (
                    provision_id,
                    embedding,
                    model_name
                )
                VALUES (?, ?, ?)
                ON CONFLICT(provision_id)
                DO UPDATE SET
                    embedding = excluded.embedding,
                    model_name = excluded.model_name
                """,
                (
                    provision_id,
                    json.dumps(vector.tolist()),
                    MODEL_NAME
                )
            )

        connection.execute(
            """
            INSERT INTO provisions_fts(provisions_fts)
            VALUES ('rebuild')
            """
        )

        connection.commit()

        print("\nSchedule import completed successfully.")
        print("Updated Section 44 ID:", section_id)
        print("New Schedule ID:", schedule_id)
        print("Embeddings generated:", len(vectors))
        print("Full-text search index rebuilt.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()