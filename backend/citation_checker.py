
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

    Multiple citations are supported:
    (Source 3, Section 10; Source 1, Rule 13)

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

    # Extract parenthesized citation groups.
    groups = re.findall(r"\(([^()]*)\)", answer)

    citation_parts = []

    for group in groups:
        # Split multiple citations inside the same parentheses.
        parts = group.split(";")

        for part in parts:
            part = part.strip()

            if re.match(r"Source\s+\d+", part, re.IGNORECASE):
                citation_parts.append(part)

    if not citation_parts:
        return {
            "valid": False,
            "errors": ["No verifiable source citations found."],
            "validated_citations": []
        }

    for cited_reference in citation_parts:

        # Match Section, Rule, or Schedule citations.
        citation_match = re.fullmatch(
            r"Source\s+(\d+)\s*,\s*"
            r"(Section|Rule|Schedule)\s+(.+)",
            cited_reference,
            re.IGNORECASE
        )

        # Match standalone Appendix citations.
        appendix_match = re.fullmatch(
            r"Source\s+(\d+)\s*,\s*Appendix",
            cited_reference,
            re.IGNORECASE
        )

        if citation_match:
            source_id = int(citation_match.group(1))
            cited_type = citation_match.group(2).capitalize()
            cited_number = citation_match.group(3).strip()

        elif appendix_match:
            source_id = int(appendix_match.group(1))
            cited_type = "Appendix"
            cited_number = "Appendix"

        else:
            add_error(
                f"Invalid citation format: {cited_reference}"
            )
            continue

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

        # For schedules, the stored identifier is "Schedule 2",
        # while the citation may use only "2".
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

        # Avoid duplicate validated citations.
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
