import io
import os
import sys
from pathlib import Path

import docx
import fitz  # PyMuPDF
import pytest
from fastapi.testclient import TestClient

# Ensure backend package is importable
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ["USE_SENTENCE_TRANSFORMERS"] = "false"
os.environ["LLM_API_KEY"] = ""


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_hiresense.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("USE_SENTENCE_TRANSFORMERS", "false")
    monkeypatch.setenv("LLM_API_KEY", "")

    from app.core.config import get_settings
    get_settings.cache_clear()

    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from app.database.session import Base, get_db
    from app.main import app

    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    engine.dispose()
    get_settings.cache_clear()


def _make_docx(lines: list[str]) -> bytes:
    doc = docx.Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 60), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_health_endpoint(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["embedding_backend"] == "tfidf-cosine-fallback"
    assert body["llm_configured"] is False


def test_skill_extraction_and_aliases_no_false_substring():
    from app.nlp.skill_extractor import extract_skills

    text = (
        "Experienced in python3, sklearn, postgres, k8s, ReactJS, and REST APIs. "
        "I care about creative design and regular reviews."
    )
    skills = extract_skills(text, include_inferred=True, enable_fuzzy=False)
    explicit = {s["skill_name"] for s in skills if s["is_explicit"]}
    assert "Python" in explicit
    assert "Scikit-learn" in explicit
    assert "PostgreSQL" in explicit
    assert "Kubernetes" in explicit
    assert "React" in explicit
    assert "REST APIs" in explicit
    # Must NOT falsely match 'R' in 'regular' or 'C' in 'creative'
    assert "R" not in explicit
    assert "C" not in explicit


def test_matching_score_and_missing_field_handling():
    from app.matching.engine import compute_job_candidate_match

    job = {
        "title": "Python AI Engineer",
        "description": "Build Python FastAPI APIs, SQL databases, and Scikit-learn ML models. Docker preferred.",
        "required_skills": ["Python", "FastAPI", "SQL", "Scikit-learn"],
        "preferred_skills": ["Docker", "Kubernetes"],
        "min_experience_years": 2.0,
    }
    cand = {
        "full_name": "Test Candidate",
        "email": "private@example.com",
        "phone": "9999999999",
        "estimated_experience_years": None,  # missing field should not become 0 score
        "projects": [],
        "skills": [
            {"skill_name": "Python", "category": "Programming", "match_type": "exact", "is_explicit": True, "confidence": 1.0, "evidence": "Used Python"},
            {"skill_name": "FastAPI", "category": "Backend", "match_type": "exact", "is_explicit": True, "confidence": 1.0, "evidence": "Built FastAPI"},
            {"skill_name": "SQL", "category": "Databases", "match_type": "exact", "is_explicit": True, "confidence": 1.0, "evidence": "Wrote SQL"},
            {"skill_name": "Scikit-learn", "category": "Machine Learning", "match_type": "alias", "is_explicit": True, "confidence": 0.92, "evidence": "Trained sklearn"},
        ],
    }
    result = compute_job_candidate_match(job, cand, "Built Python FastAPI backend with SQL and sklearn models.")
    assert result["required_skill_score"] == 100.0
    assert result["preferred_skill_score"] == 0.0
    assert result["experience_score"] == 50.0  # neutral fallback for missing years
    assert result["project_score"] == 45.0     # neutral fallback for missing projects
    assert 0 <= result["overall_score"] <= 100
    assert "Docker" in result["missing_preferred_skills"]
    assert result["scoring_method"] == "tfidf-cosine-fallback"


def test_invalid_and_empty_uploads(client):
    # Unsupported extension
    r1 = client.post("/api/v1/resumes/upload", files={"file": ("notes.txt", b"hello world", "text/plain")})
    assert r1.status_code == 400

    # Empty file
    r2 = client.post("/api/v1/resumes/upload", files={"file": ("empty.pdf", b"", "application/pdf")})
    assert r2.status_code == 400

    # Corrupted PDF
    r3 = client.post("/api/v1/resumes/upload", files={"file": ("bad.pdf", b"not-a-real-pdf", "application/pdf")})
    assert r3.status_code == 422


def test_end_to_end_recruiter_and_candidate_workflow(client):
    # 1. Create job
    jd = (
        "Required Qualifications:\n"
        "- 2+ years of experience in Python, FastAPI, SQL, and Scikit-learn\n"
        "Preferred:\n"
        "- Docker, AWS, and RAG\n"
        "Responsibilities:\n"
        "- Deploy ML inference services and document intelligence pipelines."
    )
    job_resp = client.post(
        "/api/v1/jobs",
        json={"title": "Python AI Engineer", "description": jd, "auto_extract": True},
    )
    assert job_resp.status_code == 201
    job = job_resp.json()
    job_id = job["id"]
    assert "Python" in job["required_skills"]
    assert "Docker" in job["preferred_skills"]

    # 2. Upload synthetic DOCX resume
    docx_bytes = _make_docx([
        "Aarav Test",
        "aarav.test@example.invalid | +91 98765 43210",
        "Summary",
        "AI engineer with 3 years of experience building Python FastAPI NLP services.",
        "Experience",
        "ML Engineer | Sample Corp | 2022 - Present",
        "- Built FastAPI APIs with SQL and Scikit-learn improving accuracy by 12%.",
        "Projects",
        "Resume Matcher",
        "- Implemented TF-IDF ranking with Python and FastAPI.",
        "Education",
        "B.Tech in Computer Science, 2022",
    ])
    up_docx = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("aarav.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up_docx.status_code == 201
    res_docx = up_docx.json()
    cand_a_id = res_docx["candidate"]["id"]
    resume_a_id = res_docx["id"]
    assert res_docx["candidate"]["full_name"] == "Aarav Test"

    # 3. Upload synthetic PDF resume
    pdf_bytes = _make_pdf(
        "Meera Sample\n"
        "meera.sample@example.invalid\n"
        "Summary\n"
        "Frontend developer experienced with React, TypeScript, JavaScript, and Tailwind CSS.\n"
        "Experience\n"
        "Frontend Developer | UI Studio | 2023 - Present\n"
        "Built dashboards in React and TypeScript."
    )
    up_pdf = client.post(
        "/api/v1/resumes/upload",
        files={"file": ("meera.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_pdf.status_code == 201
    cand_b_id = up_pdf.json()["candidate"]["id"]

    # 4. Duplicate upload detection
    bulk_dup = client.post(
        "/api/v1/resumes/bulk-upload",
        files=[("files", ("aarav_copy.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))],
    )
    assert bulk_dup.status_code == 200
    assert bulk_dup.json()["duplicates"] == 1

    # 5. Run matching
    match_resp = client.post(f"/api/v1/matching/jobs/{job_id}/run")
    assert match_resp.status_code == 200
    matches = match_resp.json()
    assert len(matches) == 2
    assert matches[0]["candidate_id"] == cand_a_id
    assert matches[0]["overall_score"] > matches[1]["overall_score"]
    assert matches[0]["explanation"]

    # 6. Compare candidates
    cmp_resp = client.post(
        "/api/v1/matching/compare",
        json={"job_id": job_id, "candidate_ids": [cand_a_id, cand_b_id]},
    )
    assert cmp_resp.status_code == 200
    assert len(cmp_resp.json()["candidates"]) == 2

    # 7. Resume analysis (deterministic template fallback)
    analysis_resp = client.post(
        f"/api/v1/analysis/resume/{resume_a_id}",
        json={"job_id": job_id, "use_llm": False},
    )
    assert analysis_resp.status_code == 200
    assert analysis_resp.json()["generation_method"] == "deterministic-template"
    assert len(analysis_resp.json()["recommendations"]) >= 1

    # 8. Interview questions (deterministic template fallback)
    iq_resp = client.post(
        "/api/v1/analysis/interview-questions",
        json={"job_id": job_id, "candidate_id": cand_a_id, "max_questions": 6},
    )
    assert iq_resp.status_code == 200
    assert iq_resp.json()["generation_method"] == "deterministic-template"
    assert len(iq_resp.json()["questions"]) >= 3

    # 9. Analytics & Job Report reflect real data
    ov = client.get("/api/v1/analytics/overview").json()
    assert ov["total_jobs"] == 1
    assert ov["total_resumes"] == 2
    assert ov["total_analyzed"] == 2

    rep = client.get(f"/api/v1/reports/jobs/{job_id}").json()
    assert rep["summary"]["total_candidates_evaluated"] == 2

    # 10. Delete resume
    del_resp = client.delete(f"/api/v1/resumes/{resume_a_id}")
    assert del_resp.status_code == 200
    assert client.get(f"/api/v1/resumes/{resume_a_id}").status_code == 404
