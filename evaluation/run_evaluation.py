import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.hybrid_search import (
    hybrid_search,
    has_sufficient_sources,
    is_within_supported_domain,
)

BASE_DIR = Path(__file__).resolve().parent
DATASET_PATH = BASE_DIR / "evaluation_dataset.json"
REPORT_PATH = BASE_DIR / "evaluation_report.json"


def main():
    dataset = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    results_report = []

    answerable_passed = 0
    unsupported_passed = 0

    print("\nStarting 40-question evaluation...")
    print("=" * 65)

    for item in dataset:
        question_id = item["id"]
        question = item["question"]
        expected = item["expected_outcome"]
        expected_document = item["expected_document"]

        print(
            f"\n[{question_id}/40] "
            f"Evaluating: {question}"
        )

        try:
            retrieved = hybrid_search(
                question,
                limit=5
            )

            domain_supported = is_within_supported_domain(
                question
            )

            sufficient = has_sufficient_sources(
                question,
                retrieved
            )

            retrieved_documents = list(dict.fromkeys(
                result["document_title"]
                for result in retrieved
            ))

            expected_document_found = (
                expected_document in retrieved_documents
                if expected_document
                else False
            )

            top_similarity = max(
                (
                    result.get("similarity", 0) or 0
                    for result in retrieved
                ),
                default=0
            )

            if expected == "answerable":
                passed = (
                    domain_supported
                    and sufficient
                    and expected_document_found
                )

                if passed:
                    answerable_passed += 1

            else:
                passed = not sufficient

                if passed:
                    unsupported_passed += 1

            record = {
                "id": question_id,
                "question": question,
                "expected_outcome": expected,
                "expected_document": expected_document,
                "passed": passed,
                "domain_supported": domain_supported,
                "sufficient_sources": sufficient,
                "expected_document_found": expected_document_found,
                "top_similarity": round(top_similarity, 4),
                "retrieved_documents": retrieved_documents,
            }

            results_report.append(record)

            print("Result:", "PASS" if passed else "FAIL")
            print("Domain supported:", domain_supported)
            print("Sufficient sources:", sufficient)
            print("Expected document found:", expected_document_found)
            print("Top similarity:", round(top_similarity, 4))

        except Exception as error:
            print("ERROR:", str(error))

            results_report.append({
                "id": question_id,
                "question": question,
                "expected_outcome": expected,
                "passed": False,
                "error": str(error),
            })

    total_answerable = sum(
        item["expected_outcome"] == "answerable"
        for item in dataset
    )

    total_unsupported = sum(
        item["expected_outcome"] == "unsupported"
        for item in dataset
    )

    successful = sum(
        item.get("passed", False)
        for item in results_report
    )

    report = {
        "total_questions": len(dataset),
        "total_passed": successful,
        "total_failed": len(dataset) - successful,
        "answerable_total": total_answerable,
        "answerable_passed": answerable_passed,
        "unsupported_total": total_unsupported,
        "unsupported_passed": unsupported_passed,
        "results": results_report,
    }

    REPORT_PATH.write_text(
        json.dumps(report, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print("\n" + "=" * 65)
    print("EVALUATION SUMMARY")
    print("=" * 65)
    print(f"Total questions: {len(dataset)}")
    print(f"Passed: {successful}")
    print(f"Failed: {len(dataset) - successful}")
    print(
        f"Answerable retrieval: "
        f"{answerable_passed}/{total_answerable}"
    )
    print(
        f"Unsupported rejection: "
        f"{unsupported_passed}/{total_unsupported}"
    )
    print(f"\nDetailed report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
