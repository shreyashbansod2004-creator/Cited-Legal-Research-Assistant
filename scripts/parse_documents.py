
# Parse extracted legal documents into structured provisions,
# schedules, appendices, and amendment documents.

from pathlib import Path
import json
import re


# --------------------------------------------------
# 1. Directories and configuration
# --------------------------------------------------

INPUT_DIR = Path("data/extracted")
OUTPUT_DIR = Path("data/processed")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

IT_ACT_FILES = {"in212en_1", "IT Act, 2000"}
IT_ACT_TOC_PAGES = 4

SPDI_FILE = "in098en"

INTERMEDIARY_FILE = (
    "IT(Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021"
)


# --------------------------------------------------
# 2. Regular expressions
# --------------------------------------------------

HEADING_PATTERN = re.compile(
    r"^\s*(?:\d{1,3}\[)?(\d{1,3}[A-Z]?)\.\s*(.+?)\s*$"
)

OCR_66A_PATTERN = re.compile(
    r"^\s*2(66A)\.\s*(.+?)\s*$",
    re.IGNORECASE
)

FOOTNOTE_PATTERN = re.compile(
    r"^\s*\d{1,3}\.\s*"
    r"(?:"
    r"Subs\.|Sub\.|Ins\.|"
    r"Omitted\b|"
    r"Clause\b|Clauses\b|Cl\.\b|"
    r"Added\b|Inserted\b|Substituted\b|"
    r"The word\b|The words\b|Words omitted\b|"
    r"Section\s+\d+[A-Z]?\s+has been struck down\b|"
    r"\d{1,2}(?:st|nd|rd|th)\s+[A-Za-z]+\b"
    r")",
    re.IGNORECASE
)

SCHEDULE_PATTERN = re.compile(
    r"^(?:(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH|SEVENTH)\s+SCHEDULE|THE\s+SCHEDULE)(?:\s+\[.*\])?$",
    re.IGNORECASE
)

STANDALONE_RULE_PATTERN = re.compile(
    r"^\s*(\d{1,2})\.\s*$"
)


# --------------------------------------------------
# 3. JSON helper
# --------------------------------------------------

def save_json(path, data):
    """Save data to a UTF-8 JSON file."""

    with path.open("w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )


# --------------------------------------------------
# 4. Heading detection and normalization
# --------------------------------------------------

def is_heading(line):
    """Identify legal provision headings."""

    if FOOTNOTE_PATTERN.match(line):
        return None

    # Correct OCR error: 266A. -> 66A.
    special_match = OCR_66A_PATTERN.match(line)

    if special_match:
        return (
            special_match.group(1),
            special_match.group(2).strip()
        )

    match = HEADING_PATTERN.match(line)

    if match:
        number = match.group(1).strip()
        title = match.group(2).strip()

        if title:
            return number, title

    return None


def normalize_heading_text(number, title):
    """Build a clean, normalized heading line."""

    return f"{number}. {title}".strip()


def clean_spdi_heading(number, title, original_line):
    """
    Clean SPDI rule titles without losing the beginning
    of the legal provision text.

    SPDI source lines sometimes contain both the heading
    and the opening words of the provision.

    The original heading line is preserved in the text field.
    """

    # Find the separator between the rule title and its
    # opening provision text.
    separator = re.search(
        r"\s*(?:—|–|-)\s*(?="
        r"\(\d+\)|"
        r"A body corporate\b|"
        r"Sensitive personal data\b|"
        r"The body corporate\b"
        r")",
        title,
        re.IGNORECASE
    )

    if separator:
        clean_title = title[:separator.start()].strip()

    else:
        # Fallback: retain the complete detected title.
        clean_title = title.strip()

    # Remove trailing punctuation left before the separator.
    clean_title = clean_title.rstrip(" .-")

    # Normalize OCR whitespace.
    clean_title = " ".join(clean_title.split())

    # Safety fallback if the extracted title is empty.
    if not clean_title:
        clean_title = " ".join(title.strip().split())

    # Keep the complete original heading line as legal text.
    return clean_title, original_line


# --------------------------------------------------
# 5. Gazette page-header cleanup
# --------------------------------------------------

def is_dpdp_schedule_page_header(line):
    """
    Identify Gazette page headers and standalone page numbers
    found in the English DPDP Rules schedules.
    """

    value = line.strip()

    if not value:
        return False

    if value.startswith("[भाग"):
        return True

    if value.startswith("भारत का"):
        return True

    if re.fullmatch(
        r"THE GAZETTE OF INDIA\s*:\s*EXTRAORDINARY",
        value,
        re.IGNORECASE
    ):
        return True

    if re.fullmatch(
        r"\[PART\s+II\s*[—–-]\s*SEC\.\s*3\(i\)\]",
        value,
        re.IGNORECASE
    ):
        return True

    if re.fullmatch(r"\d{1,3}", value):
        return True

    return False


def is_page_header(line):
    """
    Identify Gazette page furniture in the Intermediary document.

    Preserve actual headings such as PART II and references to
    Part II inside legal text.
    """

    value = line.strip()

    if not value:
        return False

    if re.fullmatch(r"\d{1,3}", value):
        return True

    if value.startswith("[भाग"):
        return True

    if "भारत का राजपत्र" in value:
        return True

    if re.fullmatch(
        r"THE GAZETTE OF INDIA\s*:\s*EXTRAORDINARY",
        value,
        re.IGNORECASE
    ):
        return True

    if re.fullmatch(
        r"\[PART\s+II\s*[—–-]\s*SEC\.\s*3\(i\)\]",
        value,
        re.IGNORECASE
    ):
        return True

    return False


# --------------------------------------------------
# 6. General legal document parser
# --------------------------------------------------

def format_dpdp_penalty_schedule(text):
    """Format the seven DPDP Act penalty entries for better retrieval."""

    entries = [
        (
            "Breach in observing the obligation of Data Fiduciary to take reasonable security safeguards to prevent personal data breach under sub-section (5) of section 8.",
            "May extend to two hundred and fifty crore rupees."
        ),
        (
            "Breach in observing the obligation to give the Board or affected Data Principal notice of a personal data breach under sub-section (6) of section 8.",
            "May extend to two hundred crore rupees."
        ),
        (
            "Breach in observance of additional obligations in relation to children under section 9.",
            "May extend to two hundred crore rupees."
        ),
        (
            "Breach in observance of additional obligations of Significant Data Fiduciary under section 10.",
            "May extend to one hundred and fifty crore rupees."
        ),
        (
            "Breach in observance of the duties under section 15.",
            "May extend to ten thousand rupees."
        ),
        (
            "Breach of any term of voluntary undertaking accepted by the Board under section 32.",
            "Up to the extent applicable for the breach in respect of which the proceedings under section 28 were instituted."
        ),
        (
            "Breach of any other provision of this Act or the rules made thereunder.",
            "May extend to fifty crore rupees."
        )
    ]

    source = " ".join(text.split())
    if not all(phrase in source for pair in entries for phrase in pair):
        raise ValueError("DPDP penalty Schedule validation failed.")

    return "\n".join(
        f"{i}. {breach}\n   Penalty: {penalty}"
        for i, (breach, penalty) in enumerate(entries, 1)
    )


def parse_document(json_path):
    """Parse a normal legal document."""

    with json_path.open("r", encoding="utf-8") as file:
        pages = json.load(file)

    provisions = []
    schedules = []

    current = None
    current_schedule = None
    in_schedule = False

    is_it_act = json_path.stem in IT_ACT_FILES
    is_spdi = json_path.stem == SPDI_FILE
    is_dpdp_act = json_path.stem == "DPDT_11082024"

    for page_data in pages:

        page_number = page_data["page"]
        page_text = page_data["text"]

        # Skip IT Act table of contents.
        if is_it_act and page_number <= IT_ACT_TOC_PAGES:
            continue

        skip_page_tail = False

        for raw_line in page_text.splitlines():

            line = raw_line.strip()

            if not line:
                continue

            if skip_page_tail:
                continue

            if FOOTNOTE_PATTERN.match(line):
                skip_page_tail = True
                continue

            schedule_match = SCHEDULE_PATTERN.fullmatch(line)

            if schedule_match:

                # Keep the extracted DPDP Act heading in the existing
                # penalty Schedule instead of starting a second record.
                if is_dpdp_act and in_schedule and current_schedule:
                    current_schedule["text"] += chr(10) + line
                    current_schedule["end_page"] = page_number
                    continue

                if current:
                    provisions.append(current)
                    current = None

                if current_schedule:
                    schedules.append(current_schedule)

                schedule_name = schedule_match.group(1)

                current_schedule = {
                    "name": f"{schedule_name.title()} Schedule" if schedule_name else "Schedule",
                    "text": line,
                    "start_page": page_number,
                    "end_page": page_number
                }

                in_schedule = True
                continue

            # The DPDP Act PDF extracts the penalty table before
            # the "THE SCHEDULE" heading.
            if (
                is_dpdp_act
                and not in_schedule
                and " ".join(line.split()) == "Breach of provisions of this Act or rules made thereunder"
            ):
                if current:
                    provisions.append(current)
                    current = None

                current_schedule = {
                    "name": "Schedule",
                    "text": line,
                    "start_page": page_number,
                    "end_page": page_number
                }
                in_schedule = True
                continue

            if in_schedule:

                # Stop at the separator so Gazette footer details
                # are not included in the Schedule record.
                if is_dpdp_act and line.strip("—–-") == "":
                    schedules.append(current_schedule)
                    current_schedule = None
                    in_schedule = False
                    continue

                if is_dpdp_schedule_page_header(line):
                    continue

                current_schedule["text"] += "\n" + line
                current_schedule["end_page"] = page_number
                continue

            heading = is_heading(line)

            if heading:

                if current:
                    provisions.append(current)

                number, title = heading

                if is_spdi:

                    title, clean_heading = clean_spdi_heading(
                        number,
                        title,
                        line
                    )

                else:

                    clean_heading = normalize_heading_text(
                        number,
                        title
                    )

                current = {
                    "number": number,
                    "title": title,
                    "text": clean_heading,
                    "start_page": page_number,
                    "end_page": page_number
                }

            elif current:

                current["text"] += "\n" + line
                current["end_page"] = page_number

    if current:
        provisions.append(current)

    if current_schedule:
        schedules.append(current_schedule)

    if is_dpdp_act:
        for schedule in schedules:
            schedule["text"] = format_dpdp_penalty_schedule(
                schedule["text"]
            )

    return provisions, schedules


# --------------------------------------------------
# 7. Intermediary Rules special parser
# --------------------------------------------------

def parse_intermediary_document(json_path):
    """
    Separate the combined source into:

    1. Original 2021 Rules: pages 1-13
    2. Appendix and Schedule: pages 14-16
    3. English 2022 Amendment: pages 17-19
    """

    with json_path.open("r", encoding="utf-8") as file:
        pages = json.load(file)

    original_pages = [
        page for page in pages
        if page["page"] <= 13
    ]

    appendix_pages = [
        page for page in pages
        if 14 <= page["page"] <= 16
    ]

    amendment_pages = [
        page for page in pages
        if page["page"] >= 17
    ]

    provisions = []
    current = None

    # Extract original Rules 1-19.

    for page_data in original_pages:

        page_number = page_data["page"]

        for raw_line in page_data["text"].splitlines():

            line = raw_line.strip()

            if not line:
                continue

            if is_page_header(line):
                continue

            rule_match = STANDALONE_RULE_PATTERN.fullmatch(line)

            if rule_match:

                rule_number = int(rule_match.group(1))

                if 1 <= rule_number <= 19:

                    if current:
                        provisions.append(current)

                    current = {
                        "number": str(rule_number),
                        "title": "",
                        "text": "",
                        "start_page": page_number,
                        "end_page": page_number
                    }

                    continue

            if current:

                if not current["title"]:

                    current["title"] = line

                    current["text"] = (
                        current["number"] + ". " + line
                    )

                else:

                    current["text"] += "\n" + line

                current["end_page"] = page_number

    if current:
        provisions.append(current)

    # Extract Appendix separately and remove page furniture.

    appendix = []

    if appendix_pages:

        appendix_lines = []

        for page in appendix_pages:

            for line in page["text"].splitlines():

                cleaned = line.strip()

                if not cleaned:
                    appendix_lines.append("")
                    continue

                if is_page_header(cleaned):
                    continue

                appendix_lines.append(line)

        appendix_text = "\n".join(appendix_lines).strip()

        appendix.append({
            "name": "Appendix - Code of Ethics",
            "text": appendix_text,
            "start_page": 14,
            "end_page": 16
        })

    # Extract Schedule separately.

    schedules = []

    schedule_lines = []
    schedule_start_page = None
    schedule_end_page = None
    schedule_started = False

    for page_data in appendix_pages:

        page_number = page_data["page"]

        for raw_line in page_data["text"].splitlines():

            line = raw_line.strip()

            if not line:
                continue

            if is_page_header(line):
                continue

            if line.upper() == "SCHEDULE":

                schedule_started = True
                schedule_start_page = page_number

                schedule_lines.append(line)
                schedule_end_page = page_number

                continue

            if schedule_started:

                schedule_lines.append(line)
                schedule_end_page = page_number

    if schedule_lines:

        schedules.append({
            "name": "Schedule - Code of Ethics",
            "text": "\n".join(schedule_lines),
            "start_page": schedule_start_page,
            "end_page": schedule_end_page
        })

    # Extract English 2022 Amendment separately.

    amendment = []

    if amendment_pages:

        full_amendment_text = "\n".join(
            page["text"]
            for page in amendment_pages
        )

        english_marker = (
            "MINISTRY OF ELECTRONICS AND INFORMATION TECHNOLOGY"
        )

        english_start = full_amendment_text.find(english_marker)

        if english_start == -1:
            raise ValueError(
                "English 2022 Amendment notification not found."
            )

        amendment_text = full_amendment_text[english_start:]

        amendment_text = "\n".join(
            line
            for line in amendment_text.splitlines()
            if not (
                "भारत का राजपत्र" in line
                or "[भाग" in line
            )
        )

        amendment.append({
            "number": "2022",
            "title": (
                "Information Technology (Intermediary Guidelines "
                "and Digital Media Ethics Code) Amendment Rules, 2022"
            ),
            "text": amendment_text,
            "start_page": 17,
            "end_page": 19
        })

    return provisions, schedules, appendix, amendment


# --------------------------------------------------
# 8. Main processing function
# --------------------------------------------------

def main():

    if not INPUT_DIR.exists():
        raise FileNotFoundError(
            f"Input directory not found: {INPUT_DIR}"
        )

    json_files = sorted(INPUT_DIR.glob("*.json"))

    if not json_files:
        raise FileNotFoundError(
            f"No extracted JSON files found in {INPUT_DIR}"
        )

    for json_path in json_files:

        print(f"\nParsing: {json_path.name}")

        if json_path.stem == INTERMEDIARY_FILE:

            (
                provisions,
                schedules,
                appendix,
                amendment
            ) = parse_intermediary_document(json_path)

            provisions_path = (
                OUTPUT_DIR /
                f"{json_path.stem}_provisions.json"
            )

            save_json(provisions_path, provisions)

            print(
                f"Original rules detected: {len(provisions)}"
            )
            print(f"Saved to: {provisions_path}")

            schedules_path = (
                OUTPUT_DIR /
                f"{json_path.stem}_schedules.json"
            )

            save_json(schedules_path, schedules)

            print(
                f"Schedules detected: {len(schedules)}"
            )
            print(f"Saved to: {schedules_path}")

            appendix_path = (
                OUTPUT_DIR /
                f"{json_path.stem}_appendix.json"
            )

            save_json(appendix_path, appendix)

            print(
                f"Appendix documents detected: {len(appendix)}"
            )
            print(f"Saved to: {appendix_path}")

            amendment_path = (
                OUTPUT_DIR /
                f"{json_path.stem}_2022_amendment.json"
            )

            save_json(amendment_path, amendment)

            print(
                f"Amendment documents detected: {len(amendment)}"
            )
            print(f"Saved to: {amendment_path}")

            continue

        provisions, schedules = parse_document(json_path)

        provisions_path = (
            OUTPUT_DIR /
            f"{json_path.stem}_provisions.json"
        )

        save_json(provisions_path, provisions)

        print(f"Provisions detected: {len(provisions)}")
        print(f"Saved to: {provisions_path}")

        if schedules:

            schedules_path = (
                OUTPUT_DIR /
                f"{json_path.stem}_schedules.json"
            )

            save_json(schedules_path, schedules)

            print(f"Schedules detected: {len(schedules)}")
            print(f"Saved to: {schedules_path}")

        numbers = [
            item["number"]
            for item in provisions
        ]

        duplicates = sorted({
            number
            for number in numbers
            if numbers.count(number) > 1
        })

        if duplicates:

            print(
                "WARNING: Duplicate provision numbers:",
                duplicates
            )

    print("\nParsing completed.")


# --------------------------------------------------
# 9. Entry point
# --------------------------------------------------

if __name__ == "__main__":
    main()
