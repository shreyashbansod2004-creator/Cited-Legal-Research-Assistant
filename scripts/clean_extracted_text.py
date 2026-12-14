
# Clean repeated Gazette headers from extracted legal documents.
# Original extracted files are never modified.

import json
import re
from pathlib import Path

INPUT_DIR = Path("data/extracted")
OUTPUT_DIR = Path("data/cleaned")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

DOCUMENTS = [
    "DPDT_11082024.json",
    "DPDP_Rules_2025_English_only.json"
]


def is_repeated_header(line, line_index):
    cleaned_line = line.strip()

    # Remove known English Gazette headers.
    if cleaned_line == "THE GAZETTE OF INDIA EXTRAORDINARY":
        return True

    if cleaned_line == "THE GAZETTE OF INDIA : EXTRAORDINARY":
        return True

    # Remove known Hindi Gazette headers.
    if cleaned_line.startswith("[भाग") and "3(i)" in cleaned_line:
        return True

    if cleaned_line.startswith("भारत का") and "असाधारण" in cleaned_line:
        return True

    # Remove Gazette section headings.
    if re.fullmatch(r"SEC\.\s*1\]", cleaned_line):
        return True

    if cleaned_line.startswith("[PART II"):
        return True

    # Remove standalone page numbers near the top of a page.
    if line_index < 4 and re.fullmatch(r"\d{1,3}", cleaned_line):
        return True

    return False


def clean_pages(pages):
    cleaned_pages = []

    for page in pages:
        lines = page["text"].splitlines()
        cleaned_lines = []

        for index, line in enumerate(lines):
            if not is_repeated_header(line, index):
                cleaned_lines.append(line)

        cleaned_pages.append({
            "page": page["page"],
            "text": "\n".join(cleaned_lines)
        })

    return cleaned_pages


def main():
    for filename in DOCUMENTS:
        input_path = INPUT_DIR / filename
        output_path = OUTPUT_DIR / f"{input_path.stem}_cleaned.json"

        with input_path.open("r", encoding="utf-8") as file:
            pages = json.load(file)

        cleaned_pages = clean_pages(pages)

        with output_path.open("w", encoding="utf-8") as file:
            json.dump(
                cleaned_pages,
                file,
                ensure_ascii=False,
                indent=2
            )

        original_chars = sum(len(p["text"]) for p in pages)
        cleaned_chars = sum(len(p["text"]) for p in cleaned_pages)

        print(f"\nDocument: {filename}")
        print("Pages processed:", len(pages))
        print("Original characters:", original_chars)
        print("Cleaned characters:", cleaned_chars)
        print("Characters removed:", original_chars - cleaned_chars)
        print("Saved to:", output_path)

    print("\nCleaning completed!")


if __name__ == "__main__":
    main()
