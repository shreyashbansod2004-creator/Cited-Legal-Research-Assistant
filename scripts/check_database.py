# Check database contents and basic consistency.

import sqlite3
from pathlib import Path

DATABASE_PATH = Path("data/database/legal_research.db")

connection = sqlite3.connect(DATABASE_PATH)

print("\nDOCUMENTS")
print("-" * 50)

documents = connection.execute(
    "SELECT id, title, source_type FROM documents"
).fetchall()

for document in documents:
    print(document)

print("\nPROVISION COUNTS")
print("-" * 50)

counts = connection.execute("""
    SELECT documents.title, COUNT(provisions.id)
    FROM documents
    JOIN provisions ON documents.id = provisions.document_id
    GROUP BY documents.id
""").fetchall()

for title, count in counts:
    print(f"{title}: {count}")

print("\nSAMPLE LEGAL PROVISION")
print("-" * 50)

sample = connection.execute("""
    SELECT documents.title,
           provisions.provision_number,
           provisions.content,
           provisions.start_page,
           provisions.end_page
    FROM provisions
    JOIN documents ON provisions.document_id = documents.id
    WHERE documents.source_type = 'Act'
      AND provisions.provision_number = '3'
""").fetchone()

if sample:
    title, number, content, start_page, end_page = sample
    print("Document:", title)
    print("Section:", number)
    print("Pages:", start_page, "-", end_page)
    print("Content:", content[:300])
else:
    print("Sample provision not found.")

print("\nFULL-TEXT SEARCH TEST")
print("-" * 50)

results = connection.execute("""
    SELECT rowid, title
    FROM provisions_fts
    WHERE provisions_fts MATCH 'consent'
    LIMIT 5
""").fetchall()

for result in results:
    print(result)

connection.close()
