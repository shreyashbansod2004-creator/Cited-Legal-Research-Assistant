
# Cited Legal Research Assistant
# FastAPI application entry point.

import json
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.retrieval import search_provisions, format_citation


# --------------------------------------------------
# 1. Application configuration
# --------------------------------------------------

app = FastAPI(
    title="Cited Legal Research Assistant",
    description=(
        "Research Indian IT and data protection law "
        "using legal documents, AI search, and citations."
    ),
    version="1.3.0"
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "data" / "database" / "legal_research.db"

FRONTEND_DIR = BASE_DIR / "frontend"
TEMPLATE_DIR = FRONTEND_DIR / "templates"
STATIC_DIR = FRONTEND_DIR / "static"

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)


# --------------------------------------------------
# 2. Database connection
# --------------------------------------------------

def get_database_connection():
    """Create a connection to the legal research database."""

    if not DATABASE_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail="Legal research database was not found."
        )

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# --------------------------------------------------
# 3. Request models
# --------------------------------------------------

class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=500)
    limit: int = Field(default=5, ge=1, le=10)


class CreateThreadRequest(BaseModel):
    title: str = Field(default="New research thread", min_length=1, max_length=150)


class SaveMessageRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    answer: str = Field(min_length=1, max_length=20000)
    used_sources: list[dict] = Field(default_factory=list)
    citation_verification: dict = Field(default_factory=dict)


class PinProvisionRequest(BaseModel):
    provision_id: int = Field(gt=0)


# --------------------------------------------------
# 4. Home, frontend and health
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Cited Legal Research Assistant API is running.",
        "status": "healthy"
    }


@app.get("/app", include_in_schema=False)
def frontend_application():
    index_file = TEMPLATE_DIR / "index.html"

    if not index_file.exists():
        raise HTTPException(
            status_code=500,
            detail="Frontend application file was not found."
        )

    return FileResponse(index_file)


@app.get("/health")
def health_check():
    return {"status": "healthy"}


# --------------------------------------------------
# 5. Legal document library
# --------------------------------------------------

@app.get("/library/documents")
def list_legal_documents():

    connection = get_database_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                documents.id,
                documents.title,
                documents.source_type,
                COUNT(provisions.id) AS provision_count
            FROM documents
            LEFT JOIN provisions
                ON documents.id = provisions.document_id
            GROUP BY
                documents.id,
                documents.title,
                documents.source_type
            ORDER BY documents.id
            """
        ).fetchall()

        return {
            "total_documents": len(rows),
            "documents": [dict(row) for row in rows]
        }

    finally:
        connection.close()


@app.get("/library/documents/{document_id}/provisions")
def list_document_provisions(document_id: int):

    connection = get_database_connection()

    try:
        document = connection.execute(
            """
            SELECT id, title, source_type
            FROM documents
            WHERE id = ?
            """,
            (document_id,)
        ).fetchone()

        if document is None:
            raise HTTPException(
                status_code=404,
                detail="Legal document not found."
            )

        rows = connection.execute(
            """
            SELECT
                id,
                provision_number,
                title AS provision_title,
                start_page,
                end_page
            FROM provisions
            WHERE document_id = ?
            ORDER BY id
            """,
            (document_id,)
        ).fetchall()

        return {
            "document": dict(document),
            "total_provisions": len(rows),
            "provisions": [dict(row) for row in rows]
        }

    finally:
        connection.close()


@app.get("/library/provisions/{provision_id}")
def get_legal_provision(provision_id: int):

    connection = get_database_connection()

    try:
        row = connection.execute(
            """
            SELECT
                provisions.id,
                documents.id AS document_id,
                documents.title AS document_title,
                documents.source_type,
                provisions.provision_number,
                provisions.title AS provision_title,
                provisions.content AS legal_text,
                provisions.start_page,
                provisions.end_page
            FROM provisions
            JOIN documents
                ON provisions.document_id = documents.id
            WHERE provisions.id = ?
            """,
            (provision_id,)
        ).fetchone()

        if row is None:
            raise HTTPException(
                status_code=404,
                detail="Legal provision not found."
            )

        return dict(row)

    finally:
        connection.close()


# --------------------------------------------------
# 6. Keyword search
# --------------------------------------------------

@app.post("/search")
def search_legal_documents(request: SearchRequest):

    try:
        results = search_provisions(
            request.query,
            limit=request.limit
        )

        return {
            "query": request.query,
            "total_results": len(results),
            "results": [
                {
                    "document": result["document_title"],
                    "provision_number": result["provision_number"],
                    "provision_title": result["provision_title"],
                    "legal_text": result["content"],
                    "citation": format_citation(result)
                }
                for result in results
            ]
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(error)}"
        )


# --------------------------------------------------
# 7. AI question answering
# --------------------------------------------------

@app.post("/ask")
def ask_legal_question(request: SearchRequest):

    from backend.hybrid_search import (
        hybrid_search,
        has_sufficient_sources
    )

    from backend.answer_generator import generate_answer
    from backend.citation_checker import check_citations

    try:
        sources = hybrid_search(
            request.query,
            limit=request.limit
        )

        if not has_sufficient_sources(request.query, sources):
            return {
                "query": request.query,
                "answer": (
                    "I could not find sufficient supporting "
                    "information in the available legal documents."
                ),
                "used_sources": [],
                "citation_verification": {
                    "verified": False,
                    "message": "Insufficient supporting sources."
                }
            }

        answer_result = generate_answer(
            request.query,
            sources
        )

        verification = check_citations(
            answer_result["answer"],
            sources
        )
        verification["verified"] = verification["valid"]

        return {
            "query": request.query,
            "answer": answer_result["answer"],
            "used_sources": answer_result["used_sources"],
            "citation_verification": verification
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Question answering failed: {str(error)}"
        )


# --------------------------------------------------
# 8. Research threads
# --------------------------------------------------

@app.post("/threads", status_code=201)
def create_research_thread(request: CreateThreadRequest):
    """Create a new research thread."""

    connection = get_database_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO research_threads (title)
            VALUES (?)
            """,
            (request.title.strip(),)
        )

        connection.commit()

        thread_id = cursor.lastrowid

        return {
            "id": thread_id,
            "title": request.title.strip(),
            "message": "Research thread created successfully."
        }

    finally:
        connection.close()


@app.get("/threads")
def list_research_threads():
    """List research threads, newest activity first."""

    connection = get_database_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                t.id,
                t.title,
                t.created_at,
                t.updated_at,
                COUNT(m.id) AS message_count
            FROM research_threads t
            LEFT JOIN research_messages m
                ON t.id = m.thread_id
            GROUP BY t.id
            ORDER BY t.updated_at DESC, t.id DESC
            """
        ).fetchall()

        return {
            "total_threads": len(rows),
            "threads": [dict(row) for row in rows]
        }

    finally:
        connection.close()


@app.get("/threads/{thread_id}")
def get_research_thread(thread_id: int):
    """Retrieve a thread with its saved messages and pinned provisions."""

    connection = get_database_connection()

    try:
        thread = connection.execute(
            """
            SELECT id, title, created_at, updated_at
            FROM research_threads
            WHERE id = ?
            """,
            (thread_id,)
        ).fetchone()

        if thread is None:
            raise HTTPException(
                status_code=404,
                detail="Research thread not found."
            )

        messages = connection.execute(
            """
            SELECT
                id,
                question,
                answer,
                used_sources_json,
                citation_verification_json,
                created_at
            FROM research_messages
            WHERE thread_id = ?
            ORDER BY id
            """,
            (thread_id,)
        ).fetchall()

        pins = connection.execute(
            """
            SELECT
                pp.id,
                pp.provision_id,
                pp.created_at,
                p.provision_number,
                p.title AS provision_title,
                d.title AS document_title
            FROM pinned_provisions pp
            JOIN provisions p
                ON pp.provision_id = p.id
            JOIN documents d
                ON p.document_id = d.id
            WHERE pp.thread_id = ?
            ORDER BY pp.id DESC
            """,
            (thread_id,)
        ).fetchall()

        formatted_messages = []

        for message in messages:
            item = dict(message)

            item["used_sources"] = json.loads(
                item.pop("used_sources_json")
            )

            item["citation_verification"] = json.loads(
                item.pop("citation_verification_json")
            )

            formatted_messages.append(item)

        return {
            "thread": dict(thread),
            "messages": formatted_messages,
            "pinned_provisions": [dict(pin) for pin in pins]
        }

    finally:
        connection.close()


@app.post("/threads/{thread_id}/messages", status_code=201)
def save_research_message(
    thread_id: int,
    request: SaveMessageRequest
):
    """Save a question, answer, sources and citation verification."""

    connection = get_database_connection()

    try:
        thread = connection.execute(
            """
            SELECT id
            FROM research_threads
            WHERE id = ?
            """,
            (thread_id,)
        ).fetchone()

        if thread is None:
            raise HTTPException(
                status_code=404,
                detail="Research thread not found."
            )

        cursor = connection.execute(
            """
            INSERT INTO research_messages (
                thread_id,
                question,
                answer,
                used_sources_json,
                citation_verification_json
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                thread_id,
                request.question.strip(),
                request.answer,
                json.dumps(request.used_sources),
                json.dumps(request.citation_verification)
            )
        )

        connection.execute(
            """
            UPDATE research_threads
            SET updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (thread_id,)
        )

        connection.commit()

        return {
            "message_id": cursor.lastrowid,
            "thread_id": thread_id,
            "message": "Research message saved successfully."
        }

    finally:
        connection.close()


# --------------------------------------------------
# 9. Pin and unpin legal provisions
# --------------------------------------------------

@app.post("/threads/{thread_id}/pins", status_code=201)
def pin_legal_provision(
    thread_id: int,
    request: PinProvisionRequest
):
    """Pin a legal provision to a research thread."""

    connection = get_database_connection()

    try:
        thread = connection.execute(
            "SELECT id FROM research_threads WHERE id = ?",
            (thread_id,)
        ).fetchone()

        if thread is None:
            raise HTTPException(
                status_code=404,
                detail="Research thread not found."
            )

        provision = connection.execute(
            "SELECT id FROM provisions WHERE id = ?",
            (request.provision_id,)
        ).fetchone()

        if provision is None:
            raise HTTPException(
                status_code=404,
                detail="Legal provision not found."
            )

        try:
            cursor = connection.execute(
                """
                INSERT INTO pinned_provisions (
                    thread_id,
                    provision_id
                )
                VALUES (?, ?)
                """,
                (thread_id, request.provision_id)
            )

            connection.commit()

        except sqlite3.IntegrityError:
            connection.rollback()
            raise HTTPException(
                status_code=409,
                detail="This provision is already pinned to the thread."
            )

        return {
            "pin_id": cursor.lastrowid,
            "thread_id": thread_id,
            "provision_id": request.provision_id,
            "message": "Legal provision pinned successfully."
        }

    finally:
        connection.close()


@app.delete("/threads/{thread_id}/pins/{provision_id}")
def unpin_legal_provision(
    thread_id: int,
    provision_id: int
):
    """Remove a pinned provision from a research thread."""

    connection = get_database_connection()

    try:
        cursor = connection.execute(
            """
            DELETE FROM pinned_provisions
            WHERE thread_id = ?
              AND provision_id = ?
            """,
            (thread_id, provision_id)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Pinned provision was not found."
            )

        connection.commit()

        return {
            "thread_id": thread_id,
            "provision_id": provision_id,
            "message": "Pinned provision removed successfully."
        }

    finally:
        connection.close()
