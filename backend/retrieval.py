
# Legal document search and retrieval helpers.

import re
import sqlite3
from pathlib import Path

DATABASE_PATH = Path("data/database/legal_research.db")


def prepare_fts_query(query):
    """Convert ordinary text into a safe FTS5 search expression."""

    words = re.findall(r"[A-Za-z0-9_]+", query)

    if not words:
        return ""

    # Search for any of the individual words.
    return " OR ".join(f'"{word}"' for word in words)


def search_provisions(query, limit=5):
    """
    Search legal provisions using SQLite FTS5.
    Returns matching provisions with source citations.
    """

    if not query or not query.strip():
        return []

    fts_query = prepare_fts_query(query)

    if not fts_query:
        return []

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        results = connection.execute(
            """
            SELECT
                provisions.id,
                documents.title AS document_title,
                documents.source_type,
                provisions.provision_number,
                provisions.title AS provision_title,
                provisions.content,
                provisions.start_page,
                provisions.end_page,
                bm25(provisions_fts) AS relevance
            FROM provisions_fts
            JOIN provisions
                ON provisions.id = provisions_fts.rowid
            JOIN documents
                ON documents.id = provisions.document_id
            WHERE provisions_fts MATCH ?
            ORDER BY relevance
            LIMIT ?
            """,
            (fts_query, limit)
        ).fetchall()

        return [dict(row) for row in results]

    finally:
        connection.close()


def format_citation(result):
    """Format a source citation for a retrieved provision."""

    number = result["provision_number"]
    source_type = result["source_type"]

    if source_type == "Act":
        provision_label = f"Section {number}"
    elif source_type == "Rules":
        provision_label = f"Rule {number}"
    else:
        provision_label = f"Provision {number}"

    citation = (
        f"{result['document_title']} — "
        f"{provision_label} — "
        f"Pages {result['start_page']}"
    )

    if result["end_page"] != result["start_page"]:
        citation += f"–{result['end_page']}"

    return citation


if __name__ == "__main__":
    matches = search_provisions(
        "How should companies protect personal data?",
        limit=5
    )

    for match in matches:
        print("\n" + "=" * 60)
        print("Legal text:")
        print(match["content"][:400])
        print("\nCitation:")
        print(format_citation(match))
