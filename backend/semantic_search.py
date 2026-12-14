
# Semantic search for legal provisions using embeddings.

import json
import sqlite3
import numpy as np
from pathlib import Path
from fastembed import TextEmbedding

DATABASE_PATH = Path("data/database/legal_research.db")
MODEL_NAME = "BAAI/bge-small-en-v1.5"

# Load the embedding model once when this module is imported.
model = TextEmbedding(MODEL_NAME)


def cosine_similarity(vector_a, vector_b):
    """Calculate how similar two vectors are."""

    vector_a = np.array(vector_a)
    vector_b = np.array(vector_b)

    similarity = np.dot(vector_a, vector_b) / (
        np.linalg.norm(vector_a) * np.linalg.norm(vector_b)
    )

    return float(similarity)


def semantic_search(query, limit=5):
    """Find legal provisions with meanings similar to the query."""

    if not query or not query.strip():
        return []

    # Convert the user's question into an embedding.
    query_vector = list(model.query_embed(query))[0]

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute("""
            SELECT
                provisions.id,
                documents.title AS document_title,
                documents.source_type,
                provisions.provision_number,
                provisions.title AS provision_title,
                provisions.content,
                provisions.start_page,
                provisions.end_page,
                provision_embeddings.embedding
            FROM provisions
            JOIN documents
                ON documents.id = provisions.document_id
            JOIN provision_embeddings
                ON provisions.id = provision_embeddings.provision_id
        """).fetchall()

        results = []

        for row in rows:
            stored_vector = json.loads(row["embedding"])

            score = cosine_similarity(
                query_vector,
                stored_vector
            )

            result = dict(row)
            result.pop("embedding")

            result["similarity"] = score

            results.append(result)

        # Highest similarity first.
        results.sort(
            key=lambda item: item["similarity"],
            reverse=True
        )

        return results[:limit]

    finally:
        connection.close()


if __name__ == "__main__":
    question = "How should companies protect personal data?"

    matches = semantic_search(question, limit=5)

    print("\nQuestion:", question)

    for match in matches:
        print("\n" + "=" * 60)
        print("Document:", match["document_title"])
        print("Provision:", match["provision_number"])
        print("Title:", match["provision_title"])
        print("Similarity:", round(match["similarity"], 4))
        print("Legal text:", match["content"][:350])
        print(
            "Pages:",
            match["start_page"],
            "-",
            match["end_page"]
        )
