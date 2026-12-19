# HireSense AI

**AI-Powered Resume Intelligence & Explainable Job Matching Platform**

[![Backend CI](https://img.shields.io/badge/Backend-FastAPI%20%7C%20Python%203.10%2B-009688?style=flat-square)](https://fastapi.tiangolo.com/)
[![Frontend CI](https://img.shields.io/badge/Frontend-React%2018%20%7C%20TypeScript%20%7C%20Tailwind-3b82f6?style=flat-square)](https://react.dev/)
[![Database](https://img.shields.io/badge/Database-SQLite%20%7C%20SQLAlchemy%202.0-7c3aed?style=flat-square)](https://www.sqlalchemy.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat-square)](./LICENSE)

HireSense AI is an end-to-end, portfolio-grade **full-stack AI engineering** application designed for two real-world recruitment workflows:

1. **Recruiter Workflow:** Create structured roles with auto-extracted requirements, bulk-upload PDF/DOCX resumes, extract candidate profiles & skills with verbatim evidence snippets, run explainable weighted job-fit scoring, compare up to three candidates side by side, track human review statuses, and export JSON job reports.
2. **Candidate Workflow:** Upload or select a resume against a target job description, inspect matched vs. unverified skills, review editable non-fabricating resume improvement recommendations, and practice tailored technical, project, and behavioural interview questions.

> **Decision-Support & Fairness Notice:** HireSense AI is an **AI-assisted decision-support tool**, *not* an automated hiring decision system. Scores are configurable job-fit indicators (never hiring probabilities), strip personal contact details prior to semantic scoring, exclude protected characteristics, and never automatically reject candidates.

> **Privacy Note on Screenshots:** All screenshots below were generated against an **isolated temporary database containing 100% synthetic demo data** (`Demo Candidate A/B/C` and demo roles). No personal resumes or private data are included anywhere in this repository.

---

## System Architecture

```mermaid
flowchart LR
    UI["React 18 + Vite + TypeScript\n(Tailwind CSS, Recharts, React Router)"]
    API["FastAPI Backend (/api/v1)\n(Pydantic v2, SQLAlchemy 2.0)"]
    Sec["Security & Validation Layer\n(Ext/MIME/Size, SHA-256 Dedup, UUID Storage)"]
    Parser["Document Parser\n(PyMuPDF in-memory stream / python-docx)"]
    NLP["Deterministic NLP & Skill Engine\n(80+ Taxonomy, Aliases, RapidFuzz, Evidence)"]
    Match["Explainable Matching Engine\n(Weighted Score + PII Stripping)"]
    Sim["Similarity Engine\n(all-MiniLM-L6-v2 Lazy / TF-IDF Fallback)"]
    LLM["Optional LLM Provider\n(OpenAI-Compatible + Consent / Template Fallback)"]
    DB[("SQLite Database\n(PostgreSQL-Compatible ORM)")]
    FS[("Local Upload Storage\n(Outside Public Web Dir)")]

    UI -->|Axios REST JSON & Multipart| API
    API --> Sec --> FS
    Sec --> Parser --> NLP --> DB
    API --> Match --> Sim
    Match --> DB
    API --> LLM --> DB
    API --> DB
```

---

## Use of AI in This Project

A core engineering goal of HireSense AI is **using the right level of AI for each problem** — avoiding unnecessary, expensive, hallucination-prone LLM calls where deterministic NLP or statistical similarity is faster, cheaper, auditable, and more reliable.

| Task / Pipeline Stage | Technique Used | Why This Approach Was Chosen | Model / Fallback Behavior |
| --- | --- | --- | --- |
| **Document Text Extraction** | `PyMuPDF` (in-memory byte stream) & `python-docx` (paragraphs + merged table deduplication) | 100% deterministic, zero token cost, preserves exact wording for evidence quotes, avoids Windows file-lock issues on invalid PDFs. | Rejects encrypted, empty, or image-only PDFs with clear `422` errors. |
| **Resume Field Parsing** | Section-aware regex & rule-based NLP (`resume_parser.py`) | Reliable extraction of email, phone, dates, experience duration (merging overlapping intervals!), projects, education, and certifications without hallucinating missing data. | Uncertain fields return `null` rather than guessing. |
| **Skill Extraction & Normalization** | Configurable 80+ skill taxonomy + word-boundary regex + alias dictionary + **RapidFuzz** fuzzy matching (`skill_extractor.py`) | Prevents classic substring false positives (e.g., matching `R` inside `regular` or `C` inside `creative`), resolves aliases (`sklearn → Scikit-learn`, `k8s → Kubernetes`, `postgres → PostgreSQL`), catches minor typos (ratio ≥ 88), and captures exact **evidence snippets**. | Separates **explicit** matches (`1.0`/`0.92` conf.) from **inferred** skills (`0.65` conf., e.g. `FastAPI → Python, REST APIs`). |
| **Job Requirement Extraction** | Section-classified NLP analyzer (`job_analyzer.py`) | Separates **Required** vs. **Preferred** skills based on headings and sentence markers instead of assuming every mentioned skill is mandatory. | Auto-extracted fields remain fully editable before matching runs. |
| **Semantic Similarity Matching** | **Dense Embeddings** (`sentence-transformers` / `all-MiniLM-L6-v2` with lazy loading & SHA-256 vector cache) + **TF-IDF Cosine Similarity** (`scikit-learn` 1–2 n-grams, sublinear TF) | Captures conceptual and lexical overlap between the job description and the candidate's **PII-stripped** professional resume text. Embedding vectors are cached in memory by SHA-256 hash to prevent redundant encoding. | Automatically falls back to `tfidf-cosine-fallback` if `sentence-transformers` is absent or offline — **transparently labeled** in every API response and UI badge. |
| **Explainable Job-Fit Scoring** | Configurable weighted composite engine (`engine.py`) | Deterministic, auditable, reproducible scoring: `Required (45%) + Preferred (15%) + Semantic (20%) + Experience (15%) + Projects (5%)`. Weights are user-adjustable at runtime. | Missing resume fields use neutral baselines (`50` for unverified experience, `45` for unparsed projects) rather than assuming `0`. |
| **Resume Improvement & Interview Questions** | **Optional OpenAI-Compatible LLM** (`provider.py`) with structured JSON mode + **Deterministic Template Engine** | Generative reasoning adds real value for tailored wording and nuanced interview questions — *only* when an API key is configured and the user explicitly checks the **consent** box. | Without `LLM_API_KEY` or consent, generates honest, skill/project-aware outputs from curated templates explicitly labeled `deterministic-template`. |

### Responsible AI & Fairness Safeguards
- **PII Stripping Before Matching:** Candidate name, email, phone number, and personal URLs are scrubbed before computing semantic similarity (`strip_pii_for_matching`).
- **No Protected Attributes:** Age, gender, caste, religion, ethnicity, disability, and photos are never extracted, stored, or weighted.
- **Data Minimization & Consent:** Optional LLM calls transmit only compact extracted metadata (skill names, target role, project titles, section counts) — never raw resumes — and require explicit opt-in consent.
- **Human-in-the-Loop:** Every match defaults to `pending_review`; recruiters manually mark candidates `reviewed`, `shortlisted`, or `hold`.
- **Radical Transparency:** Every score exposes component bars, weights, matching backend (`sentence-transformers` vs. `tfidf-cosine-fallback`), evidence snippets, and generation method (`llm:<model>` vs. `deterministic-template`).

---

## Segment-by-Segment Walkthrough (with Demo Screenshots)

### 1. Landing Page & Platform Overview
**What was built:** A clean, responsive SaaS entry page presenting both the Recruiter and Candidate workflows, key technical pillars (PDF/DOCX parsing, explainable scoring, side-by-side comparison, interview prep, live analytics, and fairness guardrails), and quick navigation into the dashboard, upload portal, and candidate analysis studio.

![Landing Page](docs/screenshots/01-landing-page.png)

---

### 2. Recruiter Dashboard & Live Analytics
**What was built:** Every KPI card (`Total Jobs`, `Total Resumes`, `Analysed Pairs`, `Avg Job-Fit Indicator`), Recharts **Job-Fit Score Distribution** bar chart, **Top Explicit Skills Across Resumes** horizontal bar chart, and recent activity feed is queried live from SQLite via `/api/v1/analytics/overview`. When empty, it renders a clean empty state (never fake metrics). Recruiters can toggle **Load Synthetic Demo Data** / **Clear Demo Data** to test the entire pipeline with real generated `.docx` resumes.

![Recruiter Dashboard](docs/screenshots/02-recruiter-dashboard.png)

---

### 3. Jobs & Matching Management
**What was built:** Full role directory with keyword search, demo record badges, average match indicators, required vs. preferred skill tags, one-click **Run Match** execution, direct navigation to ranked results, inline edit, and delete confirmation dialogs (which cascade-clean match results while preserving candidate resumes).

![Jobs and Matching List](docs/screenshots/03-jobs-list.png)

---

### 4. Create / Edit Job with Auto-Extracted Requirements
**What was built:** Structured job form (`POST /api/v1/jobs`, `PUT /api/v1/jobs/{id}`) with an **Auto-Extract Requirements** button calling `/api/v1/jobs/extract`. It parses the free-text description to distinguish **Required Skills** from **Preferred / Nice-to-Have Skills**, minimum years of experience, responsibilities, and education requirements — and renders interactive tag inputs so recruiters can add/remove skills manually before running matching.

![Create and Edit Job with Auto-Extraction](docs/screenshots/04-create-job-auto-extract.png)

---

### 5. Explainable Job Matching & Evidence Breakdown
**What was built:** Ranked candidate evaluation view (`POST /api/v1/matching/jobs/{id}/run`) displaying:
- Interactive **Configurable Scoring Weights** panel (sliders validated to sum to `100%`)
- 5-component horizontal progress bars (`Required`, `Preferred`, `Semantic`, `Experience`, `Projects`)
- Active scoring method label (`tfidf-cosine-fallback` or `sentence-transformers:all-MiniLM-L6-v2`)
- Expandable **Explain Score** drawer with natural-language rationale, matched skills, **missing or unverified** skills, and verbatim **evidence snippets** extracted straight from the resume
- Human-in-the-loop reviewer status dropdown (`Pending Review`, `Reviewed`, `Shortlisted`, `Hold`)
- Multi-select checkboxes to jump directly into side-by-side comparison + **Export Report** JSON download

![Explainable Job Matching Results](docs/screenshots/05-job-matching-explainable.png)

---

### 6. Bulk Resume Upload & Validation Pipeline
**What was built:** Drag-and-drop and click-to-browse uploader accepting single or multiple `.pdf` and `.docx` files (`POST /api/v1/resumes/bulk-upload`). Enforces extension, MIME type, empty-file, and 10 MB size checks; computes SHA-256 hashes for automatic duplicate detection; writes files under randomized UUID names outside public frontend directories; parses documents safely; and returns per-file status badges (`uploaded`, `duplicate`, `failed`) with direct profile links.

![Resume Upload Page](docs/screenshots/06-resume-upload.png)

---

### 7. Candidates Directory
**What was built:** Searchable, database-backed directory of all uploaded resumes and parsed candidate records showing candidate name, filename, file size, extracted top explicit skills, overflow count, estimated experience years, parse status (`parsed`/`warning`), demo badge, profile link, and safe delete confirmation (which deletes both the DB records and the stored file on disk).

![Candidates Directory](docs/screenshots/07-candidates-directory.png)

---

### 8. Structured Candidate Profile
**What was built:** Complete parsed profile view displaying contact details, extracted summary, **explicit vs. inferred technical skills** (with match type tags and hover tooltips showing the exact evidence snippet), parsed work experience entries with merged date periods, projects with auto-detected per-project technologies, education, certifications, and one-click actions to run **Resume Suggestions** or **Interview Questions** for that candidate.

![Candidate Profile Page](docs/screenshots/08-candidate-profile.png)

---

### 9. Side-by-Side Candidate Comparison
**What was built:** Interactive comparison workspace (`POST /api/v1/matching/compare`) allowing recruiters to pick any target job and up to **3 candidates** simultaneously. Renders a clean comparison matrix across overall score, required/preferred skill scores, semantic similarity (with active backend label), experience, project relevance, matched skills, missing/unverified skills, and evidence highlights.

![Candidate Comparison Matrix](docs/screenshots/09-candidate-comparison.png)

---

### 10. Resume Improvement Assistant (Candidate Workflow)
**What was built:** Candidate-facing studio (`POST /api/v1/analysis/resume/{resume_id}`) supporting either a saved job or a pasted target job description. Computes job-fit score, matched/missing skills, and prioritized (`high`/`medium`/`low`), **non-fabricating** editable suggestions covering missing target skills, summary strength, quantified achievement gaps, work experience formatting, and brief project descriptions — with editable rewrite templates and explicit `generation_method` attribution.

![Resume Improvement Analysis](docs/screenshots/10-resume-analysis.png)

---

### 11. Tailored Interview Question Generator
**What was built:** Generates categorized questions (`Programming`, `Technical Fundamentals`, `Databases`, `Machine Learning`, `NLP`, `Generative AI`, `Project Discussion`, `Behavioural`) tailored to the job's skills, the candidate's explicit stack, unverified gap skills, and actual parsed project titles. Each accordion item includes difficulty badge, topic, **Why ask** rationale, **Suggested Answer Points**, and explicit `generation_method` disclosure.

![Interview Question Generator](docs/screenshots/11-interview-prep.png)

---

### 12. Settings, Active AI Backends & Fairness Guardrails
**What was built:** Live system inspection page (`GET /api/v1/settings` + `/api/v1/health`) surfacing the active embedding/similarity backend, configured model name, canonical taxonomy count, optional LLM configuration status, default scoring weights, upload limits, DB/API health, and local single-recruiter workspace scope notice.

![Settings and System Info](docs/screenshots/12-settings-system-info.png)

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, Vite 6, TypeScript, Tailwind CSS, Lucide React, Recharts, React Router 6, Axios |
| **Backend** | Python 3.10+, FastAPI, Pydantic v2, SQLAlchemy 2.0, Uvicorn |
| **Database** | SQLite (local default; PostgreSQL-compatible SQLAlchemy ORM models) |
| **Document Processing** | PyMuPDF (`fitz` / in-memory byte stream), `python-docx` |
| **AI / NLP** | `scikit-learn` (TF-IDF cosine similarity), `RapidFuzz`, `NumPy`, `Pandas`, optional `sentence-transformers` (`all-MiniLM-L6-v2`) & `spaCy` |
| **Testing** | `pytest` (backend unit & E2E API tests), `Vitest` + React Testing Library (frontend) |
| **DevOps** | Docker, Docker Compose, Nginx, GitHub Actions CI |

---

## Database Schema

All models are defined in [`backend/app/models/models.py`](backend/app/models/models.py) with foreign keys, cascading deletes, timestamps, and indexes:

- `jobs` — Title, company, location, description, required/preferred skills (JSON), min experience years, responsibilities, education requirements, `is_demo`.
- `resumes` — Original filename, safe UUID `stored_filename`, unique SHA-256 `file_hash`, MIME/size, extracted raw text, char count, parse status/warnings, `is_demo`.
- `candidates` — 1:1 with `resumes`; parsed name, email, phone, summary, education, experience, projects, certifications, technologies, estimated years, `is_demo`.
- `candidate_skills` — Canonical skill name, category, `match_type` (`exact`/`alias`/`fuzzy`/`inferred`), `is_explicit`, confidence score, evidence snippet.
- `match_results` — Unique per `(job_id, candidate_id)`; overall & 5 component scores, matched/missing required & preferred skills, evidence JSON, explanation text, `scoring_method`, `weights_used`, `reviewer_status`, `reviewer_notes`.
- `resume_recommendations` — Saved improvement tips with category, priority, title, detail, optional rewrite template, `generation_method`.
- `interview_questions` — Generated questions with category, topic, difficulty, question text, reason, answer points JSON, `generation_method`.

---

## API Reference (`/api/v1`)

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/health` | Health check, DB status, active embedding & LLM mode |
| `GET` | `/api/v1/settings` | Non-secret runtime configuration & defaults |
| `POST` | `/api/v1/demo/seed` | Load synthetic demo jobs, DOCX resumes & match results |
| `DELETE` | `/api/v1/demo/clear` | Delete synthetic demo records only |
| `POST` | `/api/v1/jobs/extract` | Preview auto-extracted JD requirements |
| `POST` / `GET` | `/api/v1/jobs` | Create or list jobs (paginated & searchable) |
| `GET` / `PUT` / `DELETE` | `/api/v1/jobs/{job_id}` | View, update, or delete a job |
| `POST` | `/api/v1/resumes/upload` | Single PDF/DOCX upload & parse |
| `POST` | `/api/v1/resumes/bulk-upload` | Multi-file upload with duplicate/failure reporting |
| `GET` | `/api/v1/resumes` | List uploaded resumes & summary metadata |
| `GET` / `DELETE` | `/api/v1/resumes/{resume_id}` | View details or permanently delete resume + file |
| `GET` | `/api/v1/candidates` & `/{id}` | Browse or inspect parsed candidate profiles |
| `POST` | `/api/v1/matching/jobs/{job_id}/run` | Run matching (supports custom weight overrides) |
| `GET` | `/api/v1/matching/jobs/{job_id}/results` | Retrieve ranked match results |
| `PATCH` | `/api/v1/matching/results/{match_id}/review` | Update human reviewer status & notes |
| `POST` | `/api/v1/matching/compare` | Compare up to 3 candidates side by side |
| `POST` | `/api/v1/analysis/resume/{resume_id}` | Skill gaps & editable resume recommendations |
| `POST` | `/api/v1/analysis/interview-questions` | Generate categorized interview questions |
| `GET` | `/api/v1/analytics/overview` | Live dashboard KPIs, score & skill distributions |
| `GET` | `/api/v1/analytics/skills` | Skill frequency & category breakdowns |
| `GET` | `/api/v1/reports/jobs/{job_id}` | Exportable job matching report JSON |

Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs` when running locally.

---

## Project Structure

```text
HireSense_AI/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI routes & response serializers
│   │   ├── core/           # Settings, JSON logging, upload security
│   │   ├── database/       # SQLAlchemy engine & session setup
│   │   ├── llm/            # Optional OpenAI-compatible provider + templates
│   │   ├── matching/       # Similarity engine (ST/TF-IDF) & scoring engine
│   │   ├── models/         # ORM tables
│   │   ├── nlp/            # PDF/DOCX parser, resume/JD analyzers, skill taxonomy
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   ├── services/       # Upload persistence & synthetic demo seeder
│   │   └── main.py         # App entry point & middleware
│   ├── tests/              # Pytest unit & end-to-end API tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── requirements-ml.txt # Optional sentence-transformers / spaCy deps
├── frontend/
│   ├── src/
│   │   ├── components/     # Reusable UI (dialogs, badges, states, tag input)
│   │   ├── hooks/          # Theme & toast notification context
│   │   ├── layouts/        # Persistent sidebar + topbar shell
│   │   ├── pages/          # All 12 application views
│   │   ├── services/       # Typed Axios API client
│   │   ├── test/           # Vitest component tests
│   │   └── types/          # Shared TypeScript interfaces
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docs/screenshots/       # Synthetic demo screenshots referenced in README
├── data/                   # Persistent SQLite DB (gitignored)
├── uploads/                # Uploaded resume files (gitignored)
├── .github/workflows/ci.yml
├── .env.example
├── .gitignore
├── docker-compose.yml
├── DEVELOPMENT_PROGRESS.md
├── LICENSE
└── README.md
```

---

## Local Installation & Startup

### Windows (PowerShell)
```powershell
# Setup
Copy-Item .env.example .env
python -m venv backend\venv
backend\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
npm --prefix frontend install

# Terminal 1 — Backend API (http://127.0.0.1:8000/docs)
backend\venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000

# Terminal 2 — Frontend UI (http://127.0.0.1:5173)
npm --prefix frontend run dev
```

### macOS / Linux
```bash
# Setup
cp .env.example .env
python3 -m venv backend/venv
backend/venv/bin/pip install -r backend/requirements.txt
npm --prefix frontend install

# Terminal 1 — Backend API
cd backend && ./venv/bin/uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend UI
npm --prefix frontend run dev
```

### Optional Dense Semantic Embeddings (`all-MiniLM-L6-v2`)
```bash
pip install -r backend/requirements-ml.txt
```
Set `USE_SENTENCE_TRANSFORMERS=true` in `.env`. Without this optional package, HireSense AI uses scikit-learn TF-IDF cosine similarity and displays `tfidf-cosine-fallback`.

### Optional LLM Integration
Set these in your local `.env` (never commit `.env`!):
```env
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o-mini
```

### Docker Compose
```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend Health: `http://localhost:8000/api/v1/health`

---

## Automated Testing Results

```bash
# Backend pytest suite (5/5 passed)
backend\venv\Scripts\python.exe -m pytest backend\tests -v

# Frontend Vitest suite (5/5 passed) & production build (0 errors)
npm --prefix frontend test
npm --prefix frontend run build
```

Verified automated coverage:
- Backend: health check, skill extraction & alias resolution (zero false substring matches), matching weights & neutral missing-field handling, invalid/empty/corrupted PDF & DOCX rejection, and full end-to-end recruiter + candidate lifecycle (job creation → upload → duplicate detection → matching → comparison → analysis → interview questions → analytics → report → delete).
- Frontend: dashboard empty state & live metrics, jobs & candidates empty states, upload dropzone, and ranked match results rendering.

---

## Known Limitations & Future Roadmap

**Current MVP Limitations:**
- Single-recruiter local workspace (SQLite + local disk, no authentication, RBAC, or multi-tenancy).
- Image-only scanned PDFs without embedded text require OCR and are rejected with a `422` message.
- Semantic similarity defaults to `tfidf-cosine-fallback` until optional `requirements-ml.txt` is installed.
- Job-fit indicators are heuristic decision-support scores, not scientifically validated hiring predictions.

**Planned Improvements:**
- OCR pipeline (Tesseract) for scanned resumes.
- PostgreSQL + Alembic migrations and JWT/OIDC authentication.
- PDF/CSV export alongside JSON job reports.
- Offline evaluation harness with anonymized benchmark datasets (NDCG / MRR / calibration metrics).

---

## License

MIT License — see [`LICENSE`](./LICENSE).
