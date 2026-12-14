
# Cited Legal Research Assistant

An AI-powered legal research assistant for Indian information technology and data-protection law.

The application retrieves relevant legal provisions from a curated legal corpus, generates source-grounded answers, and provides citation-reference verification to help users conduct legal research.

## Features

- Hybrid legal search combining keyword and semantic retrieval.
- Semantic embeddings using FastEmbed and `BAAI/bge-small-en-v1.5`.
- AI-generated answers using the Groq API.
- Legal source references and citation validation.
- Refusal when retrieved evidence is insufficient.
- Legal document library with provision browsing and search.
- Exact provision text and source document information.
- Research threads with saved questions and answers.
- Pin and unpin legal provisions within research threads.
- Printable research notes containing answers, sources, verification status, and pinned provisions.
- SQLite database for legal documents, provisions, embeddings, and research history.
- 40-question retrieval evaluation dataset.

## Technology Stack

**Backend**
- Python
- FastAPI
- SQLite
- FastEmbed
- NumPy
- Groq API

**Frontend**
- HTML
- CSS
- JavaScript

**Search**
- SQLite FTS5
- Semantic vector search
- Reciprocal Rank Fusion (hybrid retrieval)

**Testing**
- Pytest
- Custom retrieval evaluation dataset

## Project Structure

```text
Cited-Legal-Research-Assistant/
│
├── backend/
│   ├── main.py
│   ├── retrieval.py
│   ├── semantic_search.py
│   ├── hybrid_search.py
│   ├── answer_generator.py
│   └── citation_checker.py
│
├── frontend/
│   ├── templates/
│   │   └── index.html
│   └── static/
│       ├── css/
│       └── js/
│
├── data/
│   ├── processed/
│   └── database/
│
├── scripts/
│   ├── create_database.py
│   ├── import_documents.py
│   ├── create_embeddings.py
│   ├── extract_pdfs.py
│   ├── parse_documents.py
│   ├── clean_extracted_text.py
│   └── check_database.py
│
├── evaluation/
│   ├── evaluation_dataset.json
│   ├── run_evaluation.py
│   └── evaluation_report.json
│
├── tests/
├── references/
├── docs/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Legal Corpus

The project includes processed legal provisions from:

1. Digital Personal Data Protection Act, 2023.
2. Digital Personal Data Protection Rules, 2025.
3. Information Technology Act, 2000.
4. Information Technology (Reasonable Security Practices and Procedures and Sensitive Personal Data or Information) Rules, 2011.
5. Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Rules, 2021.
6. Information Technology (Intermediary Guidelines and Digital Media Ethics Code) Amendment Rules, 2022.

The application uses processed JSON records stored in `data/processed/` to populate its database.

## Installation

### Requirements

- Python 3.10 or later.
- pip.
- A Groq API key for AI-generated answers.
- Internet access for installing dependencies and downloading the embedding model on first use.

### 1. Clone the repository

```bash
git clone YOUR_REPOSITORY_URL
cd Cited-Legal-Research-Assistant
```

Replace `YOUR_REPOSITORY_URL` with the actual repository URL.

### 2. Create a virtual environment

Windows:

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```cmd
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure environment variables

```cmd
copy .env.example .env
```

Open `.env` and add your Groq API key:

```text
APP_ENV=development
GROQ_API_KEY=your_groq_api_key
```

Do not commit `.env` or publish API keys.

### 5. Initialize the database

Run these commands in the project root, in this exact order:

```cmd
python scripts/create_database.py
python scripts/import_documents.py
python scripts/create_embeddings.py
```

These commands:

1. Create the database tables.
2. Import processed legal documents and rebuild the full-text search index.
3. Generate and store semantic embeddings.

The embedding model may be downloaded during its first execution.

**Important:** The document import script replaces provisions for configured documents. Use this sequence for a fresh database, not as a routine command against a database containing research history and pinned provisions.

### 6. Start the application

```cmd
python -m uvicorn backend.main:app --reload
```

Open the application:

http://127.0.0.1:8000/app

API documentation:

http://127.0.0.1:8000/docs

Health check:

http://127.0.0.1:8000/health

## How It Works

1. The user submits a legal research question.
2. Keyword retrieval searches the SQLite FTS5 index.
3. Semantic retrieval searches provision embeddings.
4. Hybrid retrieval combines the search results.
5. The application checks whether sufficient relevant sources are available.
6. The Groq API generates an answer using retrieved legal material.
7. The citation checker validates referenced source identifiers and provision references.
8. The question, answer, sources, and verification information can be saved in a research thread.
9. Users can pin relevant provisions and print research notes.

## Evaluation

The project includes a 40-question evaluation dataset:

- 32 answerable questions.
- 8 unsupported questions.

Run the evaluation:

```cmd
python evaluation/run_evaluation.py
```

The latest recorded evaluation result was:

- 40/40 tests passed.
- Answerable retrieval: 32/32.
- Unsupported-question rejection: 8/8.

The evaluation measures retrieval and unsupported-question rejection. It does not establish that every generated legal claim is independently correct.

## Run Automated Tests

```cmd
pytest tests/ -q
```

The latest recorded test result was 27 passed.

## Limitations

- Retrieval quality depends on the completeness and accuracy of the processed legal corpus.
- Citation validation checks source identifiers and provision references; it does not independently prove that every statement in an answer is legally supported.
- The evaluation dataset is a project-level test set, not a comprehensive legal benchmark.
- AI-generated responses may contain errors or omit relevant legal context.
- The application is a research aid, not a substitute for qualified legal advice.

## Disclaimer

This application is intended for educational and legal research purposes. Users should verify statutory provisions against authoritative legal publications and consult qualified legal professionals before relying on legal conclusions.

## Author

Shreyash Bansod
