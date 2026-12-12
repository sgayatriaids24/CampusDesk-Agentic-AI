# Implementation status

## Checklist

- [x] Stage 0 — Inspect source, seed project, record baseline, commit and verify remote push.
- [x] Stage 1 — Application foundation, configuration, logging, validation, and current Gemini SDK.
- [ ] Stage 2 — Accounts, database migrations, and persistent owned conversations.
- [ ] Stage 3 — Private persistent multi-document management and scoped image attachments.
- [ ] Stage 4 — Page-aware PDF parsing, improved layout extraction, and citations.
- [ ] Stage 5 — Durable hybrid semantic and lexical retrieval with ownership filters.
- [ ] Stage 6 — Bounded read-only tool orchestration with grounded answers.
- [ ] Stage 7 — Authenticated student UI, accessibility, and private-safe PWA behavior.
- [ ] Stage 8 — Deployment preparation, CI, security review, and final verification.

## Baseline (2026-12-12)

- Destination `sgayatriaids24/CampusDesk-Agentic-AI`: public repository, initially empty (`size: 0`), default branch `main`. The authenticated GitHub account is `sgayatriaids24`; `origin` points at the requested repository.
- Source inventory: Flask app, README, `.env.example`, `.gitignore`, FAQ sample JSON, screenshots/architecture image/icons, notebook, templates/static assets, and one standalone baseline test file. Original project structure and assets are present in the local workspace.
- No real `.env`, uploaded document, or license file is present. `.env.example` contains only the placeholder `your-gemini-api-key-here`; the actual `.env` is not copied. The FAQ includes unverified admissions, fee, scholarship, attendance, and date claims and is labeled sample data.
- License status: none supplied; no license has been invented.
- Baseline checks: FAQ and PWA manifest JSON parse; frontend JavaScript syntax check passes; `.env`, uploads, and task scratch paths are ignored; secret-pattern scan found no matches. The supplied Python test file passed in the GitHub Actions `baseline-checks` run for the seed commit; local Python is unavailable in this workspace.
- Stage 0 commit `de210b87cf7ed60050723345b32b43bf6365d0ec` was pushed to `main`. `git ls-remote origin refs/heads/main` matched local `HEAD`; GitHub Actions run 1 completed successfully.
- Known baseline risks: module-level PDF/image globals are shared across users; API accepts browser history; paths depend on the working directory; no authentication or durable storage; legacy Gemini SDK/model configuration; raw provider errors may leak to clients.

## Stage 1 — Application foundation (2026-12-12)

- Replaced the monolithic backend with a Flask application factory, configuration classes, route blueprint, and separate AI, FAQ, PDF retrieval, and attachment services. Kept `python app.py` as the local entry point and preserved the original student interactions.
- Added development, test, and production settings; startup validation; request and upload size limits; safe JSON error responses; and privacy-conscious server logging. Attachments are isolated by signed-session key in app-scoped temporary storage until Stage 3 adds durable ownership and files.
- Migrated provider integration to Google's maintained `google-genai` package and current Interactions API. `GEMINI_MODEL` is configurable; live calls require an environment key. The default model is configurable and is not called by tests.
- Verification: GitHub Actions `baseline-checks`, run 3 for `ddb916bb5a096ab1684e9de2ac46a7c26ab76383`, passed dependency installation and `python tests/test_core_logic.py`. Frontend JavaScript syntax, FAQ/manifest JSON, and ignored secret/storage paths also passed locally. A live Gemini request was not performed because no API key is configured.
- Stage 1 commit `ddb916bb5a096ab1684e9de2ac46a7c26ab76383` was pushed to `main`; `git ls-remote origin refs/heads/main` matched local `HEAD`.
- Remaining foundation gap: the existing browser conversation history is not authoritative or persistent. Stage 2 adds account-owned conversations and messages.
