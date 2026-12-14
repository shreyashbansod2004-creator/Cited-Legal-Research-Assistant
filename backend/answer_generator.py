
# Answer generation using retrieved legal sources
# with retrieval relevance checking and citation validation.

import os
import json

from dotenv import load_dotenv
from groq import Groq

from backend.citation_checker import check_citations, get_provision_type
from backend.hybrid_search import has_sufficient_sources


# --------------------------------------------------
# 1. Load environment variables
# --------------------------------------------------

load_dotenv()

API_KEY = os.getenv("GROQ_API_KEY")

MODEL_NAME = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)

if not API_KEY:
    raise ValueError(
        "GROQ_API_KEY is missing. Check your .env file."
    )


# --------------------------------------------------
# 2. Initialize Groq client
# --------------------------------------------------

client = Groq(api_key=API_KEY)


# --------------------------------------------------
# 3. Generate answer
# --------------------------------------------------

def generate_answer(question, legal_provisions):

    """
    Generate a grounded legal answer.

    Validates:
    1. Retrieval relevance.
    2. JSON response structure.
    3. Citation source IDs.
    4. Citation provision numbers.
    5. Source-to-provision mapping.
    6. Duplicate source metadata.

    Source IDs are derived from answer citations
    and validated programmatically.
    """

    # --------------------------------------------------
    # A. Handle empty retrieval results
    # --------------------------------------------------

    if not legal_provisions:
        return {
            "answer": (
                "I could not find sufficient supporting information "
                "in the available legal documents."
            ),
            "used_sources": [],
            "insufficient_evidence": True,
            "citation_check": None
        }

    # --------------------------------------------------
    # B. Check retrieval relevance
    # --------------------------------------------------

    if not has_sufficient_sources(
        question,
        legal_provisions
    ):

        print("RETRIEVAL CHECK: Insufficient evidence")

        return {
            "answer": (
                "I could not find sufficient supporting information "
                "in the available legal documents to answer "
                "this question reliably."
            ),
            "used_sources": [],
            "insufficient_evidence": True,
            "citation_check": None
        }

    print("RETRIEVAL CHECK: Sufficient evidence")

    try:

        # --------------------------------------------------
        # C. Build explicit source mapping
        # --------------------------------------------------

        context_parts = []

        for index, provision in enumerate(
            legal_provisions,
            start=1
        ):

            document_title = provision["document_title"]

            provision_number = str(
                provision["provision_number"]
            ).strip()

            # Correctly identify Section, Rule, Schedule,
            # or Appendix using the shared helper.
            provision_type = get_provision_type(provision)

            exact_citation = (
                f"(Source {index}, "
                f"{provision_type} {provision_number})"
            )

            context_parts.append(
                f"""
==================================================
SOURCE ID: {index}

DOCUMENT: {document_title}

PROVISION TYPE: {provision_type}

PROVISION NUMBER: {provision_number}

EXACT REQUIRED CITATION: {exact_citation}

PROVISION TITLE:
{provision.get('provision_title', '')}

LEGAL TEXT:
{provision['content']}

CITATION INSTRUCTION:
Copy this exact citation if you use this source:
{exact_citation}

Do not change the source ID or provision number.
==================================================
"""
            )

        context = "\n".join(context_parts)

        # --------------------------------------------------
        # D. Prepare prompt
        # --------------------------------------------------

        prompt = f"""
You are an Indian data protection law research assistant.

Answer the question using ONLY the supplied retrieved
legal provisions.

QUESTION:
{question}

RETRIEVED LEGAL SOURCES:
{context}

STRICT RULES:

1. Use only the supplied legal documents.

2. Do not invent laws, sections, rules, or legal facts.

3. Every legal claim must have an appropriate citation.

4. Copy citations exactly as provided in the source mapping.

5. Source ID and provision number are different values.

6. Never assume Source 3 means Section 3.

7. Read the exact provision number before citing a source.

8. For example, if Source ID 3 is Section 8,
   cite it as (Source 3, Section 8).

9. Do not change Section 8 to Section 5 or another number.

10. Only cite sources that support the relevant claim.

11. Clearly distinguish legal requirements from practical
    recommendations.

12. If the retrieved information is insufficient,
    do not invent an answer.

13. Do not provide legal advice.

14. Do not include citations to sources that were not supplied.

OUTPUT FORMAT:

Return ONLY valid JSON in this structure:

{{
    "answer": "Your answer in Markdown format.",
    "insufficient_evidence": false
}}

If evidence is insufficient, return:

{{
    "answer": "Insufficient supporting evidence was found.",
    "insufficient_evidence": true
}}

IMPORTANT:
- Do not include a cited_source_ids field.
- Python will extract source IDs from your citations.
- Do not include Markdown code fences around the JSON.
"""

        # --------------------------------------------------
        # E. Call Groq
        # --------------------------------------------------

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a careful Indian legal research "
                        "assistant. Use only supplied legal sources. "
                        "Return valid JSON only."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.1,
            max_completion_tokens=4000,
            reasoning_effort="low",
            include_reasoning=False,
            stream=False
        )

        choice = response.choices[0]

        raw_answer = choice.message.content

        print("GROQ MODEL:", MODEL_NAME)
        print("GROQ FINISH REASON:", choice.finish_reason)

        if response.usage:
            print(
                "GROQ COMPLETION TOKENS:",
                response.usage.completion_tokens
            )

        # Temporary debugging output
        print("\n========== RAW GROQ RESPONSE ==========")
        print(raw_answer)
        print("=======================================\n")

        if not raw_answer or not raw_answer.strip():
            raise ValueError(
                "Groq returned an empty response."
            )

        # --------------------------------------------------
        # F. Parse JSON
        # --------------------------------------------------

        result = json.loads(raw_answer)

        answer = result.get("answer", "")

        insufficient_evidence = result.get(
            "insufficient_evidence",
            False
        )

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("Invalid answer format.")

        if not isinstance(insufficient_evidence, bool):
            raise ValueError("Invalid evidence status.")

        # --------------------------------------------------
        # G. Handle insufficient evidence
        # --------------------------------------------------

        if insufficient_evidence:

            return {
                "answer": (
                    "I could not find sufficient supporting "
                    "information in the available legal documents "
                    "to answer this question reliably."
                ),
                "used_sources": [],
                "insufficient_evidence": True,
                "citation_check": None
            }

        # --------------------------------------------------
        # H. Validate citations against retrieved provisions
        # --------------------------------------------------

        citation_result = check_citations(
            answer,
            legal_provisions
        )

        print(
            "CITATION VALID:",
            citation_result["valid"]
        )

        print(
            "CITATION ERRORS:",
            citation_result["errors"]
        )

        # Reject invalid or missing citations
        if not citation_result["valid"]:

            return {
                "answer": (
                    "The generated answer could not pass citation "
                    "validation. Please try again."
                ),
                "used_sources": [],
                "insufficient_evidence": True,
                "citation_check": citation_result
            }

        # --------------------------------------------------
        # I. Derive source IDs from validated citations
        # --------------------------------------------------

        unique_sources = {}

        for source in citation_result[
            "validated_citations"
        ]:

            source_id = source["source_id"]

            if source_id not in unique_sources:
                unique_sources[source_id] = source

        used_sources = list(
            unique_sources.values()
        )

        # Keep citation metadata consistent
        citation_result["validated_citations"] = used_sources

        print(
            "VERIFIED SOURCE IDS:",
            [source["source_id"] for source in used_sources]
        )

        print(
            "VERIFIED SOURCES:",
            len(used_sources)
        )

        # --------------------------------------------------
        # J. Return validated answer
        # --------------------------------------------------

        return {
            "answer": answer,
            "used_sources": used_sources,
            "insufficient_evidence": False,
            "citation_check": citation_result
        }

    except Exception as error:

        print("GROQ ERROR:", str(error))

        return {
            "answer": (
                "An error occurred while generating or validating "
                "the answer. Please try again."
            ),
            "used_sources": [],
            "insufficient_evidence": True,
            "citation_check": None
        }
