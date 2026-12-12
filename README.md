# CampusDesk AI

CampusDesk AI is a Flask student-support assistant with account sign-in, saved conversations, FAQ-grounded chat, private PDF study tools, image analysis, browser voice features, and an installable PWA shell. It uses an application factory, database migrations, and owner-filtered conversation and document APIs. See [`IMPLEMENTATION_STATUS.md`](IMPLEMENTATION_STATUS.md) for staged delivery and remaining limitations.

The bundled FAQ at `data/faq.json` is **sample data**. Its college policies and figures are not verified institutional guidance and should be replaced with approved institution content before student-facing use. The source archive supplied no license; none is inferred here.

## Requirements

- Python 3.11 or newer
- An API key is optional for starting the app and running tests. Live AI responses require a Gemini API key.
- SQLite is the local database default. Set `DATABASE_URL` to a PostgreSQL URL for a PostgreSQL deployment; install dependencies from `requirements.txt` to get the psycopg 3 driver.
- Uploaded PDFs and short-lived chat images are stored outside `static/`. By default they live in the app's ignored `instance/private_documents/` directory. Set `DOCUMENT_STORAGE_PATH` to an absolute path on a private, durable volume for deployment; back up this volume together with the database.
- Production requires a random `SECRET_KEY` (at least 32 characters) and shared rate-limit storage, such as a configured Redis URL in `RATELIMIT_STORAGE_URI`.
- The default model is `gemini-4-hydrogen`, configurable through `GEMINI_MODEL`. Google model access and pricing depend on the account, region, and current provider terms; check Google AI Studio before using live requests.

## Local development

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and add your API key to `GEMINI_API_KEY` to enable live generation. The other example values are placeholders; use a random value of at least 32 characters for `SECRET_KEY` outside local development. Start the app:

```powershell
python -m flask --app app db upgrade
python app.py
```

Open <http://127.0.0.1:5000>. Paths are resolved relative to the application, so the app can also be imported from another working directory.

Run the no-live-provider test suite:

```powershell
python tests/test_core_logic.py
```

Create or promote an administrator from a trusted terminal. These commands prompt for confirmation or a new password and never use a bundled default password:

```powershell
python -m flask --app app create-admin admin@example.edu
python -m flask --app app promote-admin existing@example.edu
```

GitHub Actions runs the same tests and migration checks on pushes and pull requests. The AI provider is mocked in tests; no real Gemini credentials are needed. The Stage 2 run passed dependency installation, migration upgrade and consistency checks, and the Python test suite. A live Gemini request still requires a user-provided key and has not been run.

## Included capabilities

- FAQ-grounded chat and recent-turn context
- PDF upload, text extraction, TF-IDF retrieval, summary, MCQ, exam-prep, and key-point actions
- Multiple account-owned PDFs with persistent private storage, duplicate detection, inspection, download, and deletion
- Per-account document retrieval, with document ownership checked on uploads, chat, study actions, library access, and downloads
- Image files kept in private storage, tied to the authenticated upload session, and removed after a successful analysis or sign-out
- Image uploads and multimodal analysis
- Browser speech input and speech synthesis
- Suggested questions, theme toggle, copy controls, responsive UI, and a PWA shell
- Password-hashed accounts, CSRF-protected forms and APIs, and eight-hour signed sessions
- Database-backed conversation/message history with owner-filtered list, reopen, delete, and chat APIs

## Current limitations

- PDF text and chunks are stored in the configured database; original PDF files are stored under `DOCUMENT_STORAGE_PATH`, outside the public web root. Persist both across restarts and back up both together. In a multi-instance deployment, all app instances must use shared durable file storage or a future object-storage adapter.
- Images are stored privately for the next chat request and are removed after successful analysis, explicit clearing, or sign-out. An upload whose AI request fails remains available in that signed-in session for retry; clean up abandoned image files periodically if sessions may expire before cleanup.
- PDF extraction currently supports selectable text and basic layout extraction. Table-aware parsing, page-level citations, scanned-document OCR, and durable semantic/vector retrieval remain later-stage work.
- The current chat screen uses the conversation APIs for each active conversation; Stage 7 will add a full history manager for reopening and deleting saved threads in the UI.
- PDF extraction handles selectable text. OCR for scanned pages and citation display are added in a later stage.
- Production PostgreSQL and Redis endpoints must be provisioned and supplied through environment variables. No external service is provisioned by this repository.
- The included FAQ is sample content and must not be treated as official campus policy.

## Security and repository notes

- Keep API keys and session secrets in environment variables or an ignored `.env` file. Never commit the real `.env` or student uploads.
- The project contains no license file. Confirm licensing before redistribution.
- See `IMPLEMENTATION_STATUS.md` for stage progress, checks, and known gaps.

