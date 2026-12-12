# CampusDesk AI

CampusDesk AI is a Flask student-support assistant with an FAQ-grounded chat UI, PDF study actions, image analysis, browser voice features, and an installable PWA shell. The code now uses an application factory, explicit environment configuration, a provider interface, and per-session temporary attachment state. Account-owned persistence and document storage are scheduled in the later stages listed in [`IMPLEMENTATION_STATUS.md`](IMPLEMENTATION_STATUS.md).

The bundled FAQ at `data/faq.json` is **sample data**. Its college policies and figures are not verified institutional guidance and should be replaced with approved institution content before student-facing use. The source archive supplied no license; none is inferred here.

## Requirements

- Python 3.11 or newer
- An API key is optional for starting the app and running tests. Live AI responses require a Gemini API key.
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
python app.py
```

Open <http://127.0.0.1:5000>. Paths are resolved relative to the application, so the app can also be imported from another working directory.

Run the no-live-provider test suite:

```powershell
python tests/test_core_logic.py
```

GitHub Actions runs the same tests on pushes and pull requests. The AI provider is mocked in tests; no real Gemini credentials are needed. The Stage 1 run passed dependency installation and the test suite. A live Gemini request still requires a user-provided key and has not been run.

## Included capabilities

- FAQ-grounded chat and recent-turn context
- PDF upload, text extraction, TF-IDF retrieval, summary, MCQ, exam-prep, and key-point actions
- Image uploads and multimodal analysis
- Browser speech input and speech synthesis
- Suggested questions, theme toggle, copy controls, responsive UI, and a PWA shell

## Current limitations

- Attachments are temporarily held in app memory under a signed-session key. They are isolated by session but are lost on restart and do not yet have durable account ownership. The next stages add accounts, database persistence, and private document storage.
- Browser-provided history is temporary context and is not a trusted or durable record. Persistent server-owned conversations are added in Stage 2.
- PDF extraction handles selectable text. OCR for scanned pages and citation display are added in a later stage.
- The included FAQ is sample content and must not be treated as official campus policy.

## Security and repository notes

- Keep API keys and session secrets in environment variables or an ignored `.env` file. Never commit the real `.env` or student uploads.
- The project contains no license file. Confirm licensing before redistribution.
- See `IMPLEMENTATION_STATUS.md` for stage progress, checks, and known gaps.

