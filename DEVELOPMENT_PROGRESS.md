# Development Progress — HireSense AI

## Completed in Initial One-Pass MVP

- [x] Workspace inspection & runtime verification (Python 3.10.0, Node v24.11.1, Git 2.49.0)
- [x] Full monorepo structure (`backend/`, `frontend/`, `data/`, `uploads/`, `docs/`, `scripts/`, `.github/workflows/`)
- [x] FastAPI backend with versioned `/api/v1` routes, Pydantic schemas, JSON logging, CORS, and error handling
- [x] PostgreSQL-compatible SQLAlchemy 2.0 ORM models + SQLite persistence (`jobs`, `resumes`, `candidates`, `candidate_skills`, `match_results`, `resume_recommendations`, `interview_questions`)
- [x] Secure PDF (PyMuPDF in-memory stream) & DOCX (`python-docx`) parsing with SHA-256 deduplication and strict validation
- [x] Configurable 80+ skill taxonomy with word-boundary matching, aliases, RapidFuzz fuzzy matching, explicit vs. inferred tagging, and evidence snippets
- [x] Job description auto-extractor distinguishing required vs. preferred skills, experience, responsibilities, and education
- [x] Explainable weighted matching engine with PII stripping, neutral missing-field handling, lazy `sentence-transformers` support, and TF-IDF cosine fallback
- [x] Optional OpenAI-compatible LLM provider with explicit consent check + clearly labeled deterministic template fallback
- [x] Synthetic demo data seeder running through the real parsing & matching pipeline
- [x] React + Vite + TypeScript + Tailwind CSS SaaS UI with dark/light mode, persistent sidebar, 12 views, Recharts analytics, loading/empty/error states, toasts, and confirmation dialogs
- [x] Automated backend (`pytest`) and frontend (`Vitest`) tests + production build verification
- [x] Dockerfiles, `docker-compose.yml`, GitHub Actions CI workflow, `.env.example`, `.gitignore`, and `README.md` with Mermaid diagram
