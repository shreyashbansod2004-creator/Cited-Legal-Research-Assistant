
# Import the validated Indian IT and data-protection legal corpus into SQLite.
#
# Includes:
# 1. Digital Personal Data Protection Act, 2023
# 2. Digital Personal Data Protection Rules, 2025
# 3. DPDP Rules schedules
# 4. Information Technology Act, 2000 (validated version)
# 5. SPDI Rules, 2011
# 6. Intermediary Rules, 2021
# 7. Intermediary Rules schedule and appendix
# 8. Intermediary Rules 2022 Amendment
#
# The older duplicate IT Act JSON is intentionally excluded.

import json
import sqlite3
from pathlib import Path


DATABASE_PATH = Path("data/database/legal_research.db")
PROCESSED_DIR = Path("data/processed")


# --------------------------------------------------
# 1. Legal document configuration
# --------------------------------------------------

DOCUMENTS = [
    {
        "filename": "DPDT_11082024.pdf",
        "title": "Digital Personal Data Protection Act, 2023",
        "source_type": "Act",
        "files": [
            {
                "json_file": "DPDT_11082024_provisions.json",
                "kind": "provisions",
            }
        ],
    },
    {
        "filename": "DPDP_Rules_2025_English_only.pdf",
        "title": "Digital Personal Data Protection Rules, 2025",
        "source_type": "Rules",
        "files": [
            {
                "json_file": "DPDP_Rules_2025_English_only_provisions.json",
                "kind": "provisions",
            },
            {
                "json_file": "DPDP_Rules_2025_English_only_schedules.json",
                "kind": "schedules",
            },
        ],
    },
    {
        "filename": "in212en_1.pdf",
        "title": "Information Technology Act, 2000",
        "source_type": "Act",
        "files": [
            {
                "json_file": "in212en_1_provisions.json",
                "kind": "provisions",
            }
        ],
    },
    {
        "filename": "in098en.pdf",
        "title": (
            "Information Technology (Reasonable Security Practices "
            "and Procedures and Sensitive Personal Data or Information) "
            "Rules, 2011"
        ),
        "source_type": "Rules",
        "files": [
            {
                "json_file": "in098en_provisions.json",
                "kind": "provisions",
            }
        ],
    },
    {
        "filename": (
            "IT(Intermediary Guidelines and Digital Media Ethics Code) "
            "Rules, 2021.pdf"
        ),
        "title": (
            "Information Technology (Intermediary Guidelines and "
            "Digital Media Ethics Code) Rules, 2021"
        ),
        "source_type": "Rules",
        "files": [
            {
                "json_file": (
                    "IT(Intermediary Guidelines and Digital Media Ethics Code) "
                    "Rules, 2021_provisions.json"
                ),
                "kind": "provisions",
            },
            {
                "json_file": (
                    "IT(Intermediary Guidelines and Digital Media Ethics Code) "
                    "Rules, 2021_schedules.json"
                ),
                "kind": "schedules",
            },
            {
                "json_file": (
                    "IT(Intermediary Guidelines and Digital Media Ethics Code) "
                    "Rules, 2021_appendix.json"
                ),
                "kind": "appendices",
            },
        ],
    },
    {
        "filename": "IT_Intermediary_Rules_2022_Amendment.pdf",
        "title": (
            "Information Technology (Intermediary Guidelines and "
            "Digital Media Ethics Code) Amendment Rules, 2022"
        ),
        "source_type": "Amendment",
        "files": [
            {
                "json_file": (
                    "IT(Intermediary Guidelines and Digital Media Ethics Code) "
                    "Rules, 2021_2022_amendment.json"
                ),
                "kind": "provisions",
            }
        ],
    },
]


# --------------------------------------------------
# 2. Load processed JSON files
# --------------------------------------------------

def load_json_records(json_file):
    json_path = PROCESSED_DIR / json_file

    if not json_path.exists():
        raise FileNotFoundError(
            f"Processed JSON file not found: {json_path}"
        )

    with json_path.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError(
            f"Expected a JSON list in {json_file}"
        )

    if not records:
        raise ValueError(
            f"No records found in {json_file}"
        )

    return records


# --------------------------------------------------
# 3. Prepare provisions, schedules and appendices
# --------------------------------------------------

def prepare_records(file_config, records):
    prepared = []
    kind = file_config["kind"]

    for index, record in enumerate(records, start=1):

        if not isinstance(record, dict):
            raise ValueError(
                f"Invalid record in {file_config['json_file']}"
            )

        if kind == "provisions":
            number = str(record.get("number", "")).strip()
            title = str(record.get("title", "")).strip()
            content = str(record.get("text", "")).strip()

        elif kind == "schedules":
            name = str(record.get("name", "")).strip()
            number = f"Schedule {index}"
            title = name
            content = str(record.get("text", "")).strip()

        elif kind == "appendices":
            name = str(record.get("name", "")).strip()
            number = "Appendix"
            title = name
            content = str(record.get("text", "")).strip()

        else:
            raise ValueError(
                f"Unknown record kind: {kind}"
            )

        if not number or not title or not content:
            raise ValueError(
                f"Missing number, title, or text in "
                f"{file_config['json_file']} record {index}"
            )

        prepared.append({
            "number": number,
            "title": title,
            "content": content,
            "start_page": record.get("start_page"),
            "end_page": record.get("end_page"),
        })

    return prepared


# --------------------------------------------------
# 4. Import one legal document
# --------------------------------------------------

def import_one_document(connection, document):

    all_records = []

    # Load and validate all JSON files before modifying this document.
    for file_config in document["files"]:

        records = load_json_records(
            file_config["json_file"]
        )

        prepared = prepare_records(
            file_config,
            records
        )

        all_records.extend(prepared)

        print(
            f"  Loaded {len(prepared)} records from "
            f"{file_config['json_file']}"
        )

    # Insert or update document metadata.
    connection.execute(
        """
        INSERT INTO documents (
            filename,
            title,
            source_type
        )
        VALUES (?, ?, ?)
        ON CONFLICT(filename) DO UPDATE SET
            title = excluded.title,
            source_type = excluded.source_type
        """,
        (
            document["filename"],
            document["title"],
            document["source_type"],
        ),
    )

    document_id = connection.execute(
        """
        SELECT id
        FROM documents
        WHERE filename = ?
        """,
        (document["filename"],),
    ).fetchone()[0]

    # Delete old embeddings before deleting their provisions.
    connection.execute(
        """
        DELETE FROM provision_embeddings
        WHERE provision_id IN (
            SELECT id
            FROM provisions
            WHERE document_id = ?
        )
        """,
        (document_id,),
    )

    # Delete old provisions for this document.
    connection.execute(
        """
        DELETE FROM provisions
        WHERE document_id = ?
        """,
        (document_id,),
    )

    # Insert new provisions and supplementary records.
    connection.executemany(
        """
        INSERT INTO provisions (
            document_id,
            provision_number,
            title,
            content,
            start_page,
            end_page
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        [
            (
                document_id,
                record["number"],
                record["title"],
                record["content"],
                record["start_page"],
                record["end_page"],
            )
            for record in all_records
        ],
    )

    print(
        f"Imported {len(all_records)} records: "
        f"{document['title']}"
    )

    return len(all_records)


# --------------------------------------------------
# 5. Import complete legal corpus
# --------------------------------------------------

def import_documents():

    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DATABASE_PATH}"
        )

    connection = sqlite3.connect(DATABASE_PATH)

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    try:
        total_records = 0

        # The transaction rolls back all changes if any import fails.
        with connection:

            print("Starting legal document import...\n")

            for document in DOCUMENTS:

                print(
                    f"\nDocument: {document['title']}"
                )

                imported_count = import_one_document(
                    connection,
                    document
                )

                total_records += imported_count

            # Rebuild the full-text search index.
            connection.execute(
                """
                INSERT INTO provisions_fts(provisions_fts)
                VALUES ('rebuild')
                """
            )

            print(
                "\nFull-text search index rebuilt."
            )

        print(
            "\nDocument import completed successfully!"
        )
        print(
            "Documents configured:",
            len(DOCUMENTS)
        )
        print(
            "Total provisions and supplementary records:",
            total_records
        )

    except Exception:

        connection.rollback()

        print(
            "\nIMPORT FAILED. Database transaction rolled back."
        )

        raise

    finally:
        connection.close()


if __name__ == "__main__":
    import_documents()
