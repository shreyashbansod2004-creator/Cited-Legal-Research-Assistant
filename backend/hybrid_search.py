
from backend.retrieval import search_provisions
from backend.semantic_search import semantic_search


def is_within_supported_domain(query):
    """
    Check whether the question relates to the supported
    Indian data protection and IT law corpus.
    """

    if not query or not query.strip():
        return False

    query = query.lower()

    supported_topics = [
        # General data protection topics
        "personal data",
        "data protection",
        "data privacy",
        "privacy",
        "consent",
        "data fiduciary",
        "data principal",
        "personal information",
        "data breach",
        "security safeguard",
        "cyber security",
        "cybersecurity",
        "data processing",
        "processing of personal data",
        "data processor",
        "data protection board",
        "significant data fiduciary",
        "significant data fiduciaries",
        "children's data",
        "children data",
        "grievance",
        "retention of personal data",
        "reasonable security",

        # DPDP Act and Rules
        "dpdp",
        "digital personal data",
        "consent manager",
        "verifiable parental consent",

        # Information Technology Act
        "information technology",
        "it act",
        "computer system",
        "computer resource",
        "unauthorised access",
        "unauthorized access",
        "identity theft",
        "cheating by personation",
        "obscene material",
        "electronic record",
        "electronic signature",
        "intermediary liability",
        "safe harbour",
        "safe harbor",
        "interception",
        "monitoring information",

        # SPDI Rules
        "spdi",
        "sensitive personal data",
        "body corporate",
        "privacy policy",
        "security practices",

        # Intermediary Rules
        "intermediary",
        "grievance officer",
        "significant social media intermediary",
        "significant social media intermediaries",
        "due diligence",
        "social media intermediary",
    ]

    return any(
        topic in query
        for topic in supported_topics
    )


def hybrid_search(query, limit=5):

    if not query or not query.strip():
        return []

    keyword_results = search_provisions(query, limit=20)
    semantic_results = semantic_search(query, limit=20)

    combined = {}

    # Add keyword search results.
    for rank, result in enumerate(keyword_results, start=1):

        provision_id = result["id"]

        combined[provision_id] = result.copy()

        combined[provision_id]["keyword_rank"] = rank
        combined[provision_id]["semantic_rank"] = None

        combined[provision_id]["hybrid_score"] = (
            1 / (60 + rank)
        )

    # Add semantic search results.
    for rank, result in enumerate(semantic_results, start=1):

        provision_id = result["id"]

        if provision_id not in combined:

            combined[provision_id] = result.copy()

            combined[provision_id]["keyword_rank"] = None
            combined[provision_id]["hybrid_score"] = 0

        combined[provision_id]["semantic_rank"] = rank

        combined[provision_id]["similarity"] = (
            result["similarity"]
        )

        combined[provision_id]["hybrid_score"] += (
            1 / (60 + rank)
        )

    # Sort using the combined ranking score.
    results = sorted(
        combined.values(),
        key=lambda item: item["hybrid_score"],
        reverse=True
    )

    return results[:limit]


def has_sufficient_sources(
    query,
    results,
    minimum_similarity=0.70
):
    """
    Check whether retrieved sources provide sufficient
    initial relevance evidence.

    This is a retrieval filter, not proof that the
    sources substantively support the answer.
    """

    if not is_within_supported_domain(query):
        return False

    if not results:
        return False

    # Find the highest semantic similarity.
    top_similarity = max(
        (
            result.get("similarity", 0) or 0
            for result in results
        ),
        default=0
    )

    return top_similarity >= minimum_similarity


if __name__ == "__main__":

    questions = [
        "Who won the FIFA World Cup in 2018?",
        "What penalties can companies face for violating GDPR in the European Union?",
        "How should companies protect personal data?"
    ]

    for question in questions:

        results = hybrid_search(question, limit=5)

        sufficient = has_sufficient_sources(
            question,
            results
        )

        print("\n" + "=" * 65)
        print("QUESTION:", question)
        print("RETRIEVED SOURCES:", len(results))
        print("SUFFICIENT SOURCES:", sufficient)

        for result in results:

            print("\nDocument:", result["document_title"])
            print("Provision:", result["provision_number"])
            print(
                "Similarity:",
                result.get("similarity")
            )
            print(
                "Hybrid score:",
                round(result["hybrid_score"], 5)
            )
