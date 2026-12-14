
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


# --------------------------------------------------
# 1. Existing application tests
# --------------------------------------------------

def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


def test_search_endpoint():
    response = client.post(
        "/search",
        json={
            "query": "personal data protection",
            "limit": 3
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["query"] == "personal data protection"
    assert "total_results" in data
    assert "results" in data


def test_search_rejects_empty_query():
    response = client.post(
        "/search",
        json={
            "query": "",
            "limit": 3
        }
    )

    assert response.status_code == 422


def test_search_rejects_invalid_limit():
    response = client.post(
        "/search",
        json={
            "query": "personal data",
            "limit": 20
        }
    )

    assert response.status_code == 422


# --------------------------------------------------
# 2. Legal document library tests
# --------------------------------------------------

def test_library_lists_all_documents():
    response = client.get("/library/documents")

    assert response.status_code == 200

    data = response.json()

    assert data["total_documents"] == 6
    assert len(data["documents"]) == 6

    titles = [
        document["title"]
        for document in data["documents"]
    ]

    assert "Digital Personal Data Protection Act, 2023" in titles
    assert "Information Technology Act, 2000" in titles


def test_library_document_has_provision_count():
    response = client.get("/library/documents")

    assert response.status_code == 200

    documents = response.json()["documents"]

    dpdp_act = next(
        document
        for document in documents
        if document["id"] == 1
    )

    assert dpdp_act["provision_count"] == 44


def test_library_lists_document_provisions():
    response = client.get(
        "/library/documents/1/provisions"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["document"]["title"] == (
        "Digital Personal Data Protection Act, 2023"
    )

    assert data["total_provisions"] == 44
    assert len(data["provisions"]) == 44

    first_provision = data["provisions"][0]

    assert "id" in first_provision
    assert "provision_number" in first_provision
    assert "provision_title" in first_provision


def test_library_rejects_invalid_document_id():
    response = client.get(
        "/library/documents/9999/provisions"
    )

    assert response.status_code == 404


def test_library_returns_complete_provision():
    list_response = client.get(
        "/library/documents/1/provisions"
    )

    assert list_response.status_code == 200

    provisions = list_response.json()["provisions"]
    provision_id = provisions[0]["id"]

    response = client.get(
        f"/library/provisions/{provision_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == provision_id
    assert data["document_id"] == 1
    assert data["document_title"] == (
        "Digital Personal Data Protection Act, 2023"
    )

    assert data["legal_text"]
    assert len(data["legal_text"]) > 50

    assert "provision_number" in data
    assert "provision_title" in data


def test_library_rejects_invalid_provision_id():
    response = client.get(
        "/library/provisions/999999"
    )

    assert response.status_code == 404
