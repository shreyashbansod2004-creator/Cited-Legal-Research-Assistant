
import json
import re
import sqlite3
from pathlib import Path

from fastembed import TextEmbedding


DATABASE_PATH = Path("data/database/legal_research.db")
SCHEDULES_PATH = Path(
    "data/processed/DPDT_11082024_schedules.json"
)

MODEL_NAME = "BAAI/bge-small-en-v1.5"
EXPECTED_SCHEDULE_ID = 297


def main():
    schedules = json.loads(
        SCHEDULES_PATH.read_text(encoding="utf-8")
    )

    if len(schedules) != 1:
        raise ValueError("Expected exactly one DPDP Act Schedule.")

    schedule = schedules[0]
    schedule_text = schedule["text"].strip()

    breach_count = len(
        re.findall(r"(?m)^\d+\. Breach\b", schedule_text)
    )
    penalty_count = schedule_text.count("Penalty:")

    if breach_count != 7 or penalty_count != 7:
        raise ValueError(
            "Schedule validation failed: expected 7 breaches "
            "and 7 penalties."
        )

    if "Breach: Breach" in schedule_text:
        raise ValueError("Duplicate Breach wording detected.")

    print("Schedule validation passed.")
    print("Breach entries:", breach_count)
    print("Penalty entries:", penalty_count)

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        document = connection.execute(
            "SELECT id FROM documents WHERE filename = ?",
            ("DPDT_11082024.pdf",)
        ).fetchone()

        if not document:
            raise ValueError("DPDP Act document not found.")

        document_id = document[0]

        existing = connection.execute(
            """
            SELECT id
            FROM provisions
            WHERE document_id = ?
              AND provision_number = ?
            """,
            (document_id, "Schedule 1")
        ).fetchall()

        if len(existing) != 1:
            raise ValueError(
                "Expected exactly one existing Schedule 1. "
                "No changes made."
            )

        schedule_id = existing[0][0]

        if schedule_id != EXPECTED_SCHEDULE_ID:
            raise ValueError(
                f"Unexpected Schedule ID: {schedule_id}. "
                "No changes made."
            )

        embedding_text = (
            "Digital Personal Data Protection Act, 2023. "
            "Schedule 1: Penalties and monetary penalties. "
            "Section 8(5): failure by a Data Fiduciary to take "
            "reasonable security safeguards to prevent personal data breaches. "
            "Penalty for breach of the obligation to take reasonable security "
            "safeguards under Section 8(5), as specified in the Schedule. "
            "Other penalties for breaches of obligations under the DPDP Act. "
            f"{schedule_text}"
        )

        print("Loading embedding model...")
        model = TextEmbedding(MODEL_NAME)

        print("Generating Schedule embedding...")
        vector = list(model.embed([embedding_text]))[0]

        connection.execute("BEGIN IMMEDIATE")

        cursor = connection.execute(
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
                "Schedule — Penalties",
                schedule_text,
                schedule["start_page"],
                schedule["end_page"],
                schedule_id,
                document_id
            )
        )

        if cursor.rowcount != 1:
            raise ValueError("Schedule update did not affect exactly one row.")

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
                schedule_id,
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

        print("\nSchedule updated successfully.")
        print("Existing Schedule ID preserved:", schedule_id)
        print("Breach entries:", breach_count)
        print("Penalty entries:", penalty_count)
        print("Only the Schedule embedding was regenerated.")
        print("Full-text search index rebuilt.")

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()
