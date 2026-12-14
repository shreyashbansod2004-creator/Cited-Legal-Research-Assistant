
import os
import json
from types import SimpleNamespace

# Allow tests to import the generator without a real API key.
os.environ.setdefault("GROQ_API_KEY", "test-key-for-mocked-tests")

from backend import answer_generator


def make_source():
    return {
        "document_title": "Digital Personal Data Protection Rules, 2025",
        "provision_number": "6",
        "provision_title": "Reasonable security safeguards",
        "content": (
            "A Data Fiduciary shall protect personal data "
            "by taking reasonable security safeguards."
        ),
        "start_page": 3
    }


def make_groq_response(answer, insufficient_evidence=False):
    raw_json = json.dumps({
        "answer": answer,
        "insufficient_evidence": insufficient_evidence
    })

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=raw_json),
                finish_reason="stop"
            )
        ],
        usage=None
    )


def mock_groq(monkeypatch, answer, insufficient_evidence=False):
    response = make_groq_response(answer, insufficient_evidence)

    monkeypatch.setattr(
        answer_generator.client.chat.completions,
        "create",
        lambda **kwargs: response
    )


def test_empty_sources_return_refusal():
    result = answer_generator.generate_answer(
        "How should companies protect personal data?",
        []
    )

    assert result["insufficient_evidence"] is True
    assert result["used_sources"] == []
    assert result["citation_check"] is None


def test_insufficient_retrieval_returns_refusal(monkeypatch):
    monkeypatch.setattr(
        answer_generator,
        "has_sufficient_sources",
        lambda question, provisions: False
    )

    result = answer_generator.generate_answer(
        "How should companies protect personal data?",
        [make_source()]
    )

    assert result["insufficient_evidence"] is True
    assert result["used_sources"] == []


def test_valid_generated_answer_passes_citation_validation(monkeypatch):
    monkeypatch.setattr(
        answer_generator,
        "has_sufficient_sources",
        lambda question, provisions: True
    )

    mock_groq(
        monkeypatch,
        "Companies must take reasonable security safeguards "
        "(Source 1, Rule 6)."
    )

    result = answer_generator.generate_answer(
        "How should companies protect personal data?",
        [make_source()]
    )

    assert result["insufficient_evidence"] is False
    assert result["citation_check"]["valid"] is True
    assert len(result["used_sources"]) == 1
    assert result["used_sources"][0]["provision_type"] == "Rule"


def test_invalid_generated_citation_is_rejected(monkeypatch):
    monkeypatch.setattr(
        answer_generator,
        "has_sufficient_sources",
        lambda question, provisions: True
    )

    mock_groq(
        monkeypatch,
        "Companies must take safeguards (Source 1, Section 8)."
    )

    result = answer_generator.generate_answer(
        "How should companies protect personal data?",
        [make_source()]
    )

    assert result["insufficient_evidence"] is True
    assert result["used_sources"] == []
    assert result["citation_check"]["valid"] is False
