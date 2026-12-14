
from backend.hybrid_search import hybrid_search

questions = [
    "How should companies protect personal data?",
    "What is the legal procedure for filing a divorce in India?"
]

for question in questions:
    results = hybrid_search(question, limit=5)

    print("\n" + "=" * 70)
    print("QUESTION:", question)

    for result in results:
        print("\nDocument:", result["document_title"])
        print("Provision:", result["provision_number"])
        print("Title:", result["provision_title"])
        print("Keyword rank:", result["keyword_rank"])
        print("Semantic rank:", result["semantic_rank"])
        print("Semantic similarity:", result.get("similarity"))
        print("Hybrid score:", round(result["hybrid_score"], 5))
