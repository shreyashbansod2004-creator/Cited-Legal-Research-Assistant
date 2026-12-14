
from pathlib import Path
import json
import pymupdf

CORPUS_DIR = Path("data/corpus")
OUTPUT_DIR = Path("data/extracted")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

for pdf_path in sorted(CORPUS_DIR.glob("*.pdf")):
    print(f"\nProcessing: {pdf_path.name}")

    with pymupdf.open(pdf_path) as document:
        pages = []

        for page_number, page in enumerate(document, start=1):
            pages.append({
                "page": page_number,
                "text": page.get_text("text")
            })

    output_path = OUTPUT_DIR / f"{pdf_path.stem}.json"

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(pages, file, ensure_ascii=False, indent=2)

    total_chars = sum(len(page["text"]) for page in pages)

    print(f"Pages extracted: {len(pages)}")
    print(f"Characters extracted: {total_chars}")
    print(f"Saved to: {output_path}")

print("\nPDF extraction completed!")
