"""
Synthetic demo data seeder. Generates real DOCX files on disk, parses them through
the exact same NLP & matching pipelines as user uploads, and marks every record is_demo=True.
"""

import io
import docx
from sqlalchemy.orm import Session

from app.matching.engine import compute_job_candidate_match
from app.models.models import Candidate, Job, MatchResult, Resume
from app.services.resume_service import process_resume_bytes

DEMO_JOBS = [
    {
        "title": "Python AI Engineer (Demo)",
        "company": "HireSense Demo Labs",
        "location": "Remote / Hybrid",
        "description": (
            "We are looking for a Python AI Engineer to build applied NLP and RAG pipelines powering "
            "enterprise search and document intelligence.\n\n"
            "Responsibilities:\n"
            "- Design and deploy FastAPI services for ML inference and document processing\n"
            "- Build semantic retrieval pipelines using embeddings and vector databases\n"
            "- Evaluate model quality and reduce hallucinations with structured offline benchmarks\n\n"
            "Required Qualifications:\n"
            "- 2+ years of experience building backend or ML systems in Python\n"
            "- Proficiency with FastAPI, SQL, PostgreSQL, Scikit-learn, and NLP\n"
            "- Experience with Git and REST APIs\n\n"
            "Preferred / Nice to Have:\n"
            "- Hands-on experience with PyTorch, Transformers, RAG, LLMs, Docker, and AWS\n"
            "- Familiarity with Kubernetes or MLflow\n\n"
            "Education:\n"
            "- Bachelor's degree in Computer Science, Data Science, or related field"
        ),
        "required_skills": ["Python", "FastAPI", "SQL", "PostgreSQL", "Scikit-learn", "NLP", "REST APIs", "Git"],
        "preferred_skills": ["PyTorch", "Transformers", "RAG", "LLMs", "Docker", "AWS", "Kubernetes"],
        "min_experience_years": 2.0,
        "responsibilities": [
            "Design and deploy FastAPI services for ML inference and document processing",
            "Build semantic retrieval pipelines using embeddings and vector databases",
            "Evaluate model quality and reduce hallucinations with structured offline benchmarks",
        ],
        "education_requirements": ["Bachelor's degree in Computer Science, Data Science, or related field"],
    },
    {
        "title": "Full-Stack React & Python Developer (Demo)",
        "company": "HireSense Demo Labs",
        "location": "Bengaluru / Remote",
        "description": (
            "Build clean analytics dashboards and AI workflow interfaces using React, TypeScript, "
            "Tailwind CSS, and FastAPI.\n\n"
            "Required Qualifications:\n"
            "- 2+ years of experience with React, TypeScript, JavaScript, Python, and SQL\n"
            "- Strong REST APIs and Git fundamentals\n\n"
            "Preferred / Nice to Have:\n"
            "- Tailwind CSS, Docker, PostgreSQL, and Pytest\n"
            "- Exposure to LLMs or Hugging Face\n\n"
            "Education:\n"
            "- B.Tech or Bachelor's in Computer Science or equivalent experience"
        ),
        "required_skills": ["React", "TypeScript", "JavaScript", "Python", "SQL", "REST APIs", "Git"],
        "preferred_skills": ["Tailwind CSS", "Docker", "PostgreSQL", "Pytest", "LLMs"],
        "min_experience_years": 2.0,
        "responsibilities": [
            "Build responsive SaaS dashboard views with React and TypeScript",
            "Integrate frontend screens with FastAPI REST APIs",
        ],
        "education_requirements": ["B.Tech or Bachelor's in Computer Science or equivalent experience"],
    },
]

DEMO_RESUMES = [
    {
        "filename": "demo_candidate_a_ai_engineer.docx",
        "content": [
            "Demo Candidate A",
            "candidate.a@example.invalid | +91 90000 00001",
            "Summary",
            "Machine learning engineer with 3 years of experience building Python NLP backends, REST APIs, and retrieval-augmented generation workflows.",
            "Experience",
            "ML Engineer | Synthetic Analytics Corp | 2023 - Present",
            "- Built FastAPI inference services processing 40k+ documents per month with PostgreSQL and Redis caching.",
            "- Trained Scikit-learn and PyTorch text classification models, improving macro-F1 by 14%.",
            "- Implemented RAG search pipelines using Hugging Face embeddings, Transformers, and LangChain.",
            "Junior Python Developer | Example Data Systems | 2022 - 2023",
            "- Developed REST APIs and SQL ETL pipelines in Python, tested with Pytest and Git CI/CD.",
            "Projects",
            "Semantic Document Ranker",
            "- Built a hybrid TF-IDF and sentence-transformers retrieval engine in Python and FastAPI.",
            "Job Ticket Triage NLP",
            "- Fine-tuned a lightweight Transformer classifier using PyTorch and Hugging Face; tracked metrics in MLflow.",
            "Education",
            "B.Tech in Computer Science, Example Institute of Technology, 2022",
            "Certifications",
            "Synthetic AWS Cloud Practitioner (Demo)",
        ],
    },
    {
        "filename": "demo_candidate_b_fullstack.docx",
        "content": [
            "Demo Candidate B",
            "candidate.b@example.invalid | +91 90000 00002",
            "Summary",
            "Full-stack software engineer with 3 years of experience creating React, TypeScript, and Python web applications.",
            "Experience",
            "Full-Stack Engineer | Demo Web Studio | 2022 - Present",
            "- Built SaaS dashboards in React, TypeScript, JavaScript, and Tailwind CSS serving 12,000 monthly users.",
            "- Designed FastAPI and SQLAlchemy backend endpoints backed by PostgreSQL and Docker.",
            "- Maintained automated test suites using Pytest, Vitest, and GitHub Actions CI/CD.",
            "Projects",
            "Hiring Analytics Portal",
            "- Created an interactive React + FastAPI reporting tool with SQL aggregations and chart exports.",
            "Education",
            "B.Sc. in Software Engineering, Sample University, 2021",
        ],
    },
    {
        "filename": "demo_candidate_c_data_ml.docx",
        "content": [
            "Demo Candidate C",
            "candidate.c@example.invalid | +91 90000 00003",
            "Summary",
            "Early-career data scientist focused on tabular machine learning, statistical modeling, and Python analytics.",
            "Experience",
            "Data Analyst | Placeholder FinTech | 2024 - Present",
            "- Performed feature engineering and churn modeling with Python, Pandas, NumPy, Scikit-learn, and XGBoost.",
            "- Authored complex SQL queries in MySQL and built executive dashboards.",
            "Projects",
            "Customer Churn Prediction Pipeline",
            "- Built an end-to-end Scikit-learn and LightGBM classification workflow achieving 0.87 ROC-AUC.",
            "Credit Risk EDA Notebook",
            "- Analyzed 50,000 synthetic records using Pandas, NumPy, and hypothesis testing.",
            "Education",
            "M.Sc. in Data Science, Demo State University, 2024",
        ],
    },
]


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = docx.Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def seed_demo_data(db: Session) -> dict[str, int]:
    jobs_created = 0
    resumes_created = 0
    matches_created = 0

    job_objects: list[Job] = []
    for jd in DEMO_JOBS:
        existing = db.query(Job).filter(Job.title == jd["title"], Job.is_demo.is_(True)).first()
        if existing:
            job_objects.append(existing)
            continue
        job = Job(**jd, status="active", is_demo=True)
        db.add(job)
        db.flush()
        job_objects.append(job)
        jobs_created += 1

    db.commit()

    candidates: list[tuple[Candidate, Resume]] = []
    for item in DEMO_RESUMES:
        content = _make_docx_bytes(item["content"])
        res, cand, is_dup = process_resume_bytes(
            db=db,
            original_filename=item["filename"],
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            content=content,
            is_demo=True,
        )
        if not is_dup:
            resumes_created += 1
        candidates.append((cand, res))

    # Run real matching engine for all demo jobs x demo candidates
    for job in job_objects:
        job_dict = {
            "title": job.title,
            "description": job.description,
            "required_skills": job.required_skills,
            "preferred_skills": job.preferred_skills,
            "min_experience_years": job.min_experience_years,
        }
        for cand, res in candidates:
            existing_match = (
                db.query(MatchResult)
                .filter(MatchResult.job_id == job.id, MatchResult.candidate_id == cand.id)
                .first()
            )
            if existing_match:
                continue
            cand_dict = {
                "full_name": cand.full_name,
                "email": cand.email,
                "phone": cand.phone,
                "estimated_experience_years": cand.estimated_experience_years,
                "projects": cand.projects,
                "skills": [
                    {
                        "skill_name": s.skill_name,
                        "category": s.category,
                        "match_type": s.match_type,
                        "is_explicit": s.is_explicit,
                        "confidence": s.confidence,
                        "evidence": s.evidence,
                    }
                    for s in cand.skills
                ],
            }
            result = compute_job_candidate_match(job_dict, cand_dict, res.raw_text)
            db.add(
                MatchResult(
                    job_id=job.id,
                    candidate_id=cand.id,
                    **result,
                )
            )
            matches_created += 1

    db.commit()
    return {
        "jobs_created": jobs_created,
        "resumes_created": resumes_created,
        "matches_created": matches_created,
    }


def clear_demo_data(db: Session) -> dict[str, int]:
    from app.services.resume_service import delete_resume_and_file

    demo_resumes = db.query(Resume).filter(Resume.is_demo.is_(True)).all()
    r_count = len(demo_resumes)
    for r in demo_resumes:
        delete_resume_and_file(db, r)

    demo_jobs = db.query(Job).filter(Job.is_demo.is_(True)).all()
    j_count = len(demo_jobs)
    for j in demo_jobs:
        db.delete(j)
    db.commit()
    return {"jobs_deleted": j_count, "resumes_deleted": r_count}
