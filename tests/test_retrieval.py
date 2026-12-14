from backend.hybrid_search import has_sufficient_sources
from backend.retrieval import prepare_fts_query, search_provisions


def test_prepare_fts_query():
    result = prepare_fts_query("personal data protection")

    assert result == '"personal" OR "data" OR "protection"'


def test_prepare_fts_query_empty_input():
    result = prepare_fts_query("")

    assert result == ""


def test_search_provisions_empty_query():
    result = search_provisions("")

    assert result == []


def test_search_provisions_returns_results():
    results = search_provisions(
        "personal data protection",
        limit=3
    )

    assert isinstance(results, list)
    assert len(results) <= 3

    if results:
        assert "document_title" in results[0]
        assert "provision_number" in results[0]
        assert "content" in results[0]
# Tests for legal document retrieval.
def test_refuses_unsupported_domain():
    results = [
        {"similarity": 0.95}
    ]

    assert has_sufficient_sources(
        "What is the legal procedure for filing a divorce in India?",
        results
    ) is False


def test_refuses_when_no_sources_found():
    assert has_sufficient_sources(
        "How should companies protect personal data?",
        []
    ) is False


def test_refuses_low_similarity_sources():
    results = [
        {"similarity": 0.65}
    ]

    assert has_sufficient_sources(
        "How should companies protect personal data?",
        results
    ) is False


def test_accepts_sufficient_similarity():
    results = [
        {"similarity": 0.85}
    ]

    assert has_sufficient_sources(
        "How should companies protect personal data?",
        results
    ) is True
