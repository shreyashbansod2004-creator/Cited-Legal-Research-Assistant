
from backend.citation_checker import check_citations, get_provision_type


def make_source(document_title, provision_number, start_page=1):
    return {
        "document_title": document_title,
        "provision_number": provision_number,
        "start_page": start_page
    }


def test_valid_citation():
    answer = "The Data Fiduciary must protect personal data. (Source 1, Section 8)"
    result = check_citations(answer, [
        make_source("Digital Personal Data Protection Act, 2023", "8", 7)
    ])
    assert result["valid"] is True
    assert len(result["validated_citations"]) == 1
    assert len(result["errors"]) == 0


def test_invalid_citation():
    answer = "The Data Fiduciary must protect personal data. (Source 1, Section 999)"
    result = check_citations(answer, [
        make_source("Digital Personal Data Protection Act, 2023", "8", 7)
    ])
    assert result["valid"] is False
    assert len(result["errors"]) > 0


def test_incomplete_citation():
    answer = "The Data Fiduciary must protect personal data. (Source 1)"
    result = check_citations(answer, [
        make_source("Digital Personal Data Protection Act, 2023", "8", 7)
    ])
    assert result["valid"] is False
    assert len(result["errors"]) > 0


def test_nonexistent_source():
    answer = "The law requires protection. (Source 2, Section 8)"
    result = check_citations(answer, [
        make_source("Digital Personal Data Protection Act, 2023", "8", 7)
    ])
    assert result["valid"] is False
    assert len(result["errors"]) > 0


def test_alphanumeric_section_66a():
    answer = "The provision is relevant. (Source 1, Section 66A)"
    result = check_citations(answer, [
        make_source("Information Technology Act, 2000", "66A", 19)
    ])
    assert result["valid"] is True
    assert result["validated_citations"][0]["provision_number"] == "66A"


def test_section_66_does_not_match_66a():
    answer = "The provision applies. (Source 1, Section 66)"
    result = check_citations(answer, [
        make_source("Information Technology Act, 2000", "66A", 19)
    ])
    assert result["valid"] is False


def test_alphanumeric_section_6a():
    answer = "The provision applies. (Source 1, Section 6A)"
    result = check_citations(answer, [
        make_source("Information Technology Act, 2000", "6A", 10)
    ])
    assert result["valid"] is True


def test_rule_citation():
    answer = "Security safeguards are required. (Source 1, Rule 6)"
    result = check_citations(answer, [
        make_source("Digital Personal Data Protection Rules, 2025", "6", 3)
    ])
    assert result["valid"] is True
    assert result["validated_citations"][0]["provision_type"] == "Rule"


def test_wrong_provision_type():
    answer = "The provision applies. (Source 1, Rule 8)"
    result = check_citations(answer, [
        make_source("Digital Personal Data Protection Act, 2023", "8", 7)
    ])
    assert result["valid"] is False


def test_duplicate_citations_are_removed():
    answer = (
        "The requirement applies (Source 1, Section 8). "
        "The same provision confirms it (Source 1, Section 8)."
    )
    result = check_citations(answer, [
        make_source("Digital Personal Data Protection Act, 2023", "8", 7)
    ])
    assert result["valid"] is True
    assert len(result["validated_citations"]) == 1


def test_schedule_citation():
    answer = "The standards are described here. (Source 1, Schedule 2)"
    result = check_citations(answer, [
        make_source("Digital Personal Data Protection Rules, 2025", "Schedule 2", 11)
    ])
    assert result["valid"] is True
    assert result["validated_citations"][0]["provision_number"] == "Schedule 2"
    assert result["validated_citations"][0]["provision_type"] == "Schedule"


def test_appendix_citation():
    answer = "The code is included here. (Source 1, Appendix)"
    result = check_citations(answer, [
        make_source(
            "Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021",
            "Appendix",
            20
        )
    ])
    assert result["valid"] is True
    assert result["validated_citations"][0]["provision_number"] == "Appendix"
    assert result["validated_citations"][0]["provision_type"] == "Appendix"


def test_provision_type_classification():
    assert get_provision_type(make_source("Digital Personal Data Protection Act, 2023", "8")) == "Section"
    assert get_provision_type(make_source("Digital Personal Data Protection Rules, 2025", "6")) == "Rule"
    assert get_provision_type(make_source("Digital Personal Data Protection Rules, 2025", "Schedule 2")) == "Schedule"
    assert get_provision_type(make_source("Information Technology Rules, 2021", "Appendix")) == "Appendix"


def test_multiple_sources_in_one_parenthesis():
    answer = (
        "Significant Data Fiduciaries have additional obligations. "
        "(Source 3, Section 10; Source 1, Rule 13)"
    )

    result = check_citations(answer, [
        make_source("Digital Personal Data Protection Rules, 2025", "13"),
        make_source("Digital Personal Data Protection Act, 2023", "10"),
        make_source("Digital Personal Data Protection Act, 2023", "10")
    ])

    assert result["valid"] is True
    assert len(result["validated_citations"]) == 2
    assert len(result["errors"]) == 0
