
from backend.citation_checker import verify_sources

retrieved_provisions = [
    {
        "document_title": "Digital Personal Data Protection Rules, 2025",
        "provision_number": "6",
        "start_page": 3
    }
]

answer_result = {
    "answer": "Companies must take reasonable security safeguards.",
    "used_sources": [
        {
            "document": "Digital Personal Data Protection Rules, 2025",
            "provision_number": "6",
            "page": 3
        }
    ]
}

result = verify_sources(answer_result, retrieved_provisions)

print("\nCITATION CHECK RESULT")
print(result)
