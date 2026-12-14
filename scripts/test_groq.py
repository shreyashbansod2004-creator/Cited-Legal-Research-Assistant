
from backend.answer_generator import generate_answer

sample_provisions = [
    {
        "document_title": "Digital Personal Data Protection Rules, 2025",
        "provision_number": "6",
        "content": (
            "A Data Fiduciary shall protect personal data "
            "in its possession or under its control by taking "
            "reasonable security safeguards to prevent "
            "personal data breach."
        ),
        "start_page": 3
    }
]

question = "How should companies protect personal data?"

result = generate_answer(question, sample_provisions)

print("\nGENERATED ANSWER")
print(result["answer"])

print("\nSOURCES")
for source in result["used_sources"]:
    print(source)
