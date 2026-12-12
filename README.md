# CampusDesk AI

CampusDesk AI is a Flask student-support assistant with an FAQ-grounded chat UI, PDF study tools, image analysis, browser voice features, and a small installable PWA shell.

The bundled FAQ at `data/faq.json` is **sample data**. Its college policies and figures are not verified institutional guidance and should be replaced before any student-facing use. No software license is supplied in the source archive; none is inferred here.

## Run locally

Requirements: Python 3.10 or newer.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Add a Gemini API key to `.env` if you want live AI responses. The app shell and tests do not require a real key. Start the server from the project directory:

```powershell
python app.py
```

Open <http://127.0.0.1:5000>.

Run the included baseline checks from the project root. A GitHub Actions check also runs them on pushes and pull requests:

```powershell
python tests/test_core_logic.py
```

## Included capabilities

- FAQ-grounded student-support chat
- PDF extraction, TF-IDF retrieval, summaries, MCQs, exam preparation, and key points
- Image uploads and AI image analysis
- Browser speech input and speech synthesis
- Suggested questions, theme toggle, copy controls, responsive UI, and PWA shell

The initial application stores attachment state in process memory and the sidebar history only in the browser. These are known limitations addressed by the implementation stages in `IMPLEMENTATION_STATUS.md`.

## Repository notes

- Keep API keys in environment variables; `.env` is ignored by Git.
- Do not add real student documents or uploaded files to the repository.
- The project contains no license file. Confirm licensing before redistributing it.
- See `IMPLEMENTATION_STATUS.md` for the staged implementation checklist and verification record.

