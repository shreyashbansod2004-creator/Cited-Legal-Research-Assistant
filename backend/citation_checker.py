
import re


def get_provision_type(provision):
    """Identify the type of retrieved legal provision."""

    number = str(provision.get("provision_number", "")).strip()
    document_title = str(provision.get("document_title", "")).lower()

    if number.lower().startswith("schedule"):
        return "Schedule"

    if number.lower().startswith("appendix"):
        return "Appendix"

    if "rule" in document_title:
        return "Rule"

    return "Section"


def normalize_reference(reference):
    """Normalize citation text while preserving letters and numbers."""

    reference = re.sub(r"\s+", " ", str(reference).strip())
    return reference.casefold()


def check_citations(answer, legal_provisions):
    """
    Validate citations against retrieved legal provisions.

    Supported formats:
    (Source 1, Section 8)
    (Source 2, Rule 6)
    (Source 3, Section 66A)
    (Source 4, Schedule 2)
    (Source 5, Appendix)

    This checks citation references, not whether each source
    substantively supports every claim.
    """

    if not isinstance(answer, str) or not answer.strip():
        return {
            "valid": False,
            "errors": ["Answer is empty."],
            "validated_citations": []
        }

    if not legal_provisions:
        return {
            "valid": False,
            "errors": ["No legal sources were retrieved."],
            "validated_citations": []
        }

    errors = []
    validated_citations = []
    seen_errors = set()
    seen_citations = set()

    def add_error(message):
        if message not in seen_errors:
            errors.append(message)
            seen_errors.add(message)

    pattern = re.compile(
        r"\(Source\s+(\d+)\s*,\s*([^)]+)\)",
        re.IGNORECASE
    )

    matches = pattern.findall(answer)

    if not matches:
        return {
            "valid": False,
            "errors": ["No verifiable source citations found."],
            "validated_citations": []
        }

    for source_id_text, cited_reference in matches:

        source_id = int(source_id_text)
        cited_reference = cited_reference.strip()

        if not (1 <= source_id <= len(legal_provisions)):
            add_error(
                f"Source ID {source_id} was not retrieved."
            )
            continue

        provision = legal_provisions[source_id - 1]

        actual_number = str(
            provision.get("provision_number", "")
        ).strip()

        actual_type = get_provision_type(provision)

        # Appendix is a standalone citation type.
        if actual_type == "Appendix":
            citation_match = re.fullmatch(
                r"Appendix",
                cited_reference,
                re.IGNORECASE
            )

            cited_number = "Appendix"
            cited_type = "Appendix"

        else:
            citation_match = re.fullmatch(
                r"(Section|Rule|Schedule)\s+(.+)",
                cited_reference,
                re.IGNORECASE
            )

            if not citation_match:
                add_error(
                    f"Invalid citation format: {cited_reference}"
                )
                continue

            cited_type = citation_match.group(1).capitalize()
            cited_number = citation_match.group(2).strip()

        if not citation_match:
            add_error(
                f"Invalid citation format: {cited_reference}"
            )
            continue

        # For schedules, the stored identifier is "Schedule 2",
        # while the citation number is simply "2".
        if actual_type == "Schedule":
            expected_number = re.sub(
                r"^Schedule\s+",
                "",
                actual_number,
                flags=re.IGNORECASE
            )
        else:
            expected_number = actual_number

        if normalize_reference(cited_number) != normalize_reference(
            expected_number
        ):
            add_error(
                f"Source {source_id}: cited provision "
                f"'{cited_number}', but retrieved provision "
                f"is '{actual_number}'."
            )
            continue

        if cited_type != actual_type:
            add_error(
                f"Source {source_id}: cited type "
                f"'{cited_type}', but retrieved record type "
                f"is '{actual_type}'."
            )
            continue

        citation_key = (
            source_id,
            normalize_reference(actual_number),
            actual_type
        )

        if citation_key in seen_citations:
            continue

        validated_citations.append({
            "source_id": source_id,
            "document": provision.get("document_title", ""),
            "provision_number": actual_number,
            "provision_type": actual_type,
            "page": provision.get("start_page")
        })

        seen_citations.add(citation_key)

    return {
        "valid": (
            len(errors) == 0
            and len(validated_citations) > 0
        ),
        "errors": errors,
        "validated_citations": validated_citations
    }
