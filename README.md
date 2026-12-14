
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
│   ├── processed/        # Processed legal-document records
│   └── database/
│
├── install.bat           # Creates the environment and prepares the database
├── run.bat               # Starts the local application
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

## Installation Guide (Windows)

The application runs locally on your Windows computer; no hosted demo is required. The included batch files prepare and launch the application.

### Requirements

- Windows.
- Python 3.10 or later, with Python available on `PATH`.
- Internet access to install Python dependencies and download the embedding model on first use.
- A Groq API key for AI-generated answers. Basic legal document browsing does not require the key.

### 1. Download and extract the project

1. Open the [public GitHub repository](https://github.com/shreyashbansod2004-creator/Cited-Legal-Research-Assistant).
2. Select **Code** → **Download ZIP**.
3. Extract the downloaded ZIP file.
4. Open the extracted `Cited-Legal-Research-Assistant` project folder. The `install.bat` and `run.bat` files should be visible in this folder.

### 2. Install the application

Double-click `install.bat` and wait for it to finish. On a fresh installation, it creates a Python virtual environment, installs the dependencies, creates `.env` from `.env.example` if `.env` does not already exist, initializes the database, imports the legal documents, and generates search embeddings. The embedding model may need to download the first time.

If a database already exists, the installer reuses it and skips database initialization, document import, and embedding generation to protect existing data. The installer displays an error and pauses if a step fails; resolve the displayed issue and run `install.bat` again.

### 3. Add your Groq API key

> **Required for AI-generated answers:** Create and save your key before launching the application. You can still browse and search legal documents without a Groq key.

1. [Sign in to Groq Console](https://console.groq.com/) or create a Groq account.
2. Open the [Groq API Keys page](https://console.groq.com/keys).
3. Create a new API key and copy it.
4. In the project folder, open the `.env` file created by `install.bat` in a text editor.
5. Set `GROQ_API_KEY` to your actual key, keeping the `APP_ENV` line:

   ```text
   APP_ENV=development
   GROQ_API_KEY=paste_your_actual_groq_api_key_here
   ```

6. Replace `paste_your_actual_groq_api_key_here` with the key you copied, then save `.env` before launching the application.

**Keep your API key private:**

- Never publish your API key.
- Never commit your `.env` file.
- Never share screenshots that show your API key.
- `.env.example` is only a template; put your key in `.env`, not in `.env.example`.

The repository's `.gitignore` excludes `.env` so secrets are not accidentally committed. Do not remove that protection.

### 4. Launch the application

Double-click `run.bat`. It starts the application at `http://127.0.0.1:8000` and attempts to open the app in your browser. Keep the command window open while using the application; press **Ctrl+C** in that window to stop the server.

If the browser does not open automatically, visit [http://127.0.0.1:8000/app](http://127.0.0.1:8000/app).

Other local endpoints:

- API documentation: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Health check: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

### Troubleshooting

- **“Python is not recognized”:** Install Python 3.10 or later and enable the option to add Python to `PATH` during installation. Reopen the project folder (or restart the terminal) and try `install.bat` again.
- **Installation errors:** Check the error shown in the installer window and confirm you have an internet connection. If dependency installation or embedding-model download was interrupted, resolve the connection or reported issue and run `install.bat` again. Ensure you are running it from the extracted project folder.
- **Missing or invalid Groq API key:** Confirm that `.env` is in the project folder, that `GROQ_API_KEY` contains the key you created (without placeholder text), and that the file was saved. Close and restart the application after updating it. Basic document browsing does not need this key.
- **Port 8000 is already in use:** Stop the other application using port 8000, or close another running instance of this app, then run `run.bat` again. The included launcher uses port 8000.
- **Application does not open:** Keep the `run.bat` window open and check it for startup errors. If the browser did not open, navigate to [http://127.0.0.1:8000/app](http://127.0.0.1:8000/app) manually. If installation was not completed, run `install.bat` first.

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

- 40/40 evaluation cases passed.
- Answerable retrieval: 32/32.
- Unsupported-question rejection: 8/8.

The evaluation measures retrieval and unsupported-question rejection. It does not establish that every generated legal claim is independently correct.

## Run Automated Tests

```cmd
pytest tests/ -q
```

The latest known automated test result was **37 passed**.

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
