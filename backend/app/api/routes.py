from collections import Counter
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import desc, text
from sqlalchemy.orm import Session, joinedload

from app.api.serializers import (
    serialize_candidate,
    serialize_job,
    serialize_match,
    serialize_resume_detail,
    serialize_resume_summary,
)
from app.core.config import get_settings
from app.database.session import get_db
from app.llm.provider import generate_interview_questions, generate_resume_recommendations
from app.matching.engine import compute_job_candidate_match
from app.matching.similarity import similarity_engine
from app.models.models import (
    Candidate,
    CandidateSkill,
    InterviewQuestion,
    Job,
    MatchResult,
    Resume,
    ResumeRecommendation,
)
from app.nlp.job_analyzer import extract_job_requirements
from app.nlp.skill_extractor import canonicalize_skill_list, extract_skills
from app.nlp.skill_taxonomy import SKILL_TAXONOMY
from app.schemas.schemas import (
    AnalyticsOverviewResponse,
    BulkUploadItemResult,
    BulkUploadResponse,
    CandidateResponse,
    CompareCandidatesRequest,
    CompareCandidatesResponse,
    DemoDataResponse,
    HealthResponse,
    InterviewQuestionResponse,
    InterviewQuestionsListResponse,
    InterviewQuestionsRequest,
    JobCreate,
    JobExtractRequest,
    JobExtractResponse,
    JobListResponse,
    JobReportResponse,
    JobResponse,
    JobUpdate,
    MatchResultResponse,
    MatchReviewUpdate,
    MatchRunRequest,
    RecommendationResponse,
    ResumeAnalysisRequest,
    ResumeAnalysisResponse,
    ResumeDetailResponse,
    ResumeListResponse,
    ResumeSummaryResponse,
    SettingsResponse,
    SkillAnalyticsResponse,
)
from app.services.demo_service import clear_demo_data, seed_demo_data
from app.services.resume_service import delete_resume_and_file, process_upload_file

router = APIRouter()

FAIRNESS_NOTICE = (
    "HireSense AI provides configurable job-fit indicators for human-assisted decision support only. "
    "Scores are not scientifically validated hiring probabilities, exclude personal contact details and "
    "protected characteristics, and must never be used to automatically reject candidates."
)

ANALYSIS_DISCLAIMER = (
    "Recommendations are advisory and never fabricate experience, projects, or achievements. "
    "Review and edit suggestions manually before updating your resume."
)


# ---------------------------------------------------------------------------
# Health & Settings
# ---------------------------------------------------------------------------
@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)):
    settings = get_settings()
    db_ok = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = "error"
    return HealthResponse(
        status="ok" if db_ok == "ok" else "degraded",
        app_name=settings.APP_NAME,
        environment=settings.ENVIRONMENT,
        database=db_ok,
        embedding_backend=similarity_engine.backend_name,
        llm_configured=settings.llm_configured,
        llm_model=settings.LLM_MODEL if settings.llm_configured else None,
    )


@router.get("/settings", response_model=SettingsResponse, tags=["System"])
def get_app_settings():
    settings = get_settings()
    return SettingsResponse(
        app_name=settings.APP_NAME,
        environment=settings.ENVIRONMENT,
        max_upload_size_mb=settings.MAX_UPLOAD_SIZE_MB,
        embedding_model=settings.EMBEDDING_MODEL,
        embedding_backend=similarity_engine.backend_name,
        use_sentence_transformers=settings.USE_SENTENCE_TRANSFORMERS,
        llm_configured=settings.llm_configured,
        llm_base_url=settings.LLM_BASE_URL,
        llm_model=settings.LLM_MODEL,
        default_weights=settings.default_weights,
        total_skills_in_taxonomy=len(SKILL_TAXONOMY),
        workspace_notice=(
            "This MVP runs as a local single-recruiter workspace (SQLite + local file storage). "
            "It is not configured for multi-tenant production deployment."
        ),
    )


# ---------------------------------------------------------------------------
# Demo Data Management
# ---------------------------------------------------------------------------
@router.post("/demo/seed", response_model=DemoDataResponse, tags=["Demo"])
def load_demo_data(db: Session = Depends(get_db)):
    stats = seed_demo_data(db)
    return DemoDataResponse(
        message="Synthetic demo data loaded and processed through the real NLP & matching pipelines.",
        **stats,
    )


@router.delete("/demo/clear", tags=["Demo"])
def remove_demo_data(db: Session = Depends(get_db)):
    stats = clear_demo_data(db)
    return {"message": "Synthetic demo records removed.", **stats}


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------
@router.post("/jobs/extract", response_model=JobExtractResponse, tags=["Jobs"])
def preview_job_extraction(payload: JobExtractRequest):
    extracted = extract_job_requirements(payload.description)
    return JobExtractResponse(**extracted)


@router.post("/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED, tags=["Jobs"])
def create_job(payload: JobCreate, db: Session = Depends(get_db)):
    req_skills = canonicalize_skill_list(payload.required_skills)
    pref_skills = canonicalize_skill_list(payload.preferred_skills)
    min_exp = payload.min_experience_years
    responsibilities = list(payload.responsibilities)
    edu = list(payload.education_requirements)

    if payload.auto_extract:
        extracted = extract_job_requirements(payload.description)
        if not req_skills:
            req_skills = extracted["required_skills"]
        if not pref_skills:
            pref_skills = extracted["preferred_skills"]
        if min_exp is None:
            min_exp = extracted["min_experience_years"]
        if not responsibilities:
            responsibilities = extracted["responsibilities"]
        if not edu:
            edu = extracted["education_requirements"]

    # Ensure no overlap between required and preferred
    req_lower = {s.lower() for s in req_skills}
    pref_skills = [s for s in pref_skills if s.lower() not in req_lower]

    job = Job(
        title=payload.title.strip(),
        company=payload.company.strip() if payload.company else None,
        location=payload.location.strip() if payload.location else None,
        description=payload.description.strip(),
        required_skills=req_skills,
        preferred_skills=pref_skills,
        min_experience_years=min_exp,
        responsibilities=responsibilities,
        education_requirements=edu,
        status=payload.status,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return serialize_job(job)


@router.get("/jobs", response_model=JobListResponse, tags=["Jobs"])
def list_jobs(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Job).options(joinedload(Job.match_results))
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(Job.title.ilike(term) | Job.description.ilike(term))
    total = query.count()
    items = (
        query.order_by(desc(Job.updated_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return JobListResponse(
        items=[serialize_job(j) for j in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/jobs/{job_id}", response_model=JobResponse, tags=["Jobs"])
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).options(joinedload(Job.match_results)).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return serialize_job(job)


@router.put("/jobs/{job_id}", response_model=JobResponse, tags=["Jobs"])
def update_job(job_id: int, payload: JobUpdate, db: Session = Depends(get_db)):
    job = db.query(Job).options(joinedload(Job.match_results)).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    data = payload.model_dump(exclude_unset=True)
    if "required_skills" in data and data["required_skills"] is not None:
        data["required_skills"] = canonicalize_skill_list(data["required_skills"])
    if "preferred_skills" in data and data["preferred_skills"] is not None:
        data["preferred_skills"] = canonicalize_skill_list(data["preferred_skills"])

    for field, val in data.items():
        setattr(job, field, val)

    req_lower = {s.lower() for s in (job.required_skills or [])}
    job.preferred_skills = [s for s in (job.preferred_skills or []) if s.lower() not in req_lower]

    db.commit()
    db.refresh(job)
    return serialize_job(job)


@router.delete("/jobs/{job_id}", status_code=status.HTTP_200_OK, tags=["Jobs"])
def delete_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    db.delete(job)
    db.commit()
    return {"message": "Job deleted.", "id": job_id}


# ---------------------------------------------------------------------------
# Resumes & Candidates
# ---------------------------------------------------------------------------
@router.post("/resumes/upload", response_model=ResumeDetailResponse, status_code=status.HTTP_201_CREATED, tags=["Resumes"])
async def upload_resume(file: UploadFile = File(...), db: Session = Depends(get_db)):
    resume, _candidate, _is_dup = await process_upload_file(db, file)
    return serialize_resume_detail(resume)


@router.post("/resumes/bulk-upload", response_model=BulkUploadResponse, tags=["Resumes"])
async def bulk_upload_resumes(files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    results: list[BulkUploadItemResult] = []
    uploaded = 0
    duplicates = 0
    failed = 0

    for f in files[:25]:
        try:
            resume, candidate, is_dup = await process_upload_file(db, f)
            if is_dup:
                duplicates += 1
                results.append(
                    BulkUploadItemResult(
                        filename=f.filename or "unknown",
                        status="duplicate",
                        resume_id=resume.id,
                        candidate_id=candidate.id,
                        candidate_name=candidate.full_name,
                        message="Duplicate file detected (matching SHA-256 hash); existing record returned.",
                    )
                )
            else:
                uploaded += 1
                results.append(
                    BulkUploadItemResult(
                        filename=f.filename or "unknown",
                        status="uploaded",
                        resume_id=resume.id,
                        candidate_id=candidate.id,
                        candidate_name=candidate.full_name,
                        message=f"Parsed successfully ({len(candidate.skills)} skills detected).",
                    )
                )
        except HTTPException as exc:
            failed += 1
            results.append(
                BulkUploadItemResult(
                    filename=f.filename or "unknown",
                    status="failed",
                    message=str(exc.detail),
                )
            )
        except Exception:
            failed += 1
            results.append(
                BulkUploadItemResult(
                    filename=f.filename or "unknown",
                    status="failed",
                    message="Unexpected error while processing file.",
                )
            )

    return BulkUploadResponse(
        total=len(results),
        uploaded=uploaded,
        duplicates=duplicates,
        failed=failed,
        results=results,
    )


@router.get("/resumes", response_model=ResumeListResponse, tags=["Resumes"])
def list_resumes(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Resume).options(joinedload(Resume.candidate).joinedload(Candidate.skills))
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.outerjoin(Candidate).filter(
            Resume.original_filename.ilike(term) | Candidate.full_name.ilike(term)
        )
    total = query.count()
    items = (
        query.order_by(desc(Resume.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ResumeListResponse(
        items=[serialize_resume_summary(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/resumes/{resume_id}", response_model=ResumeDetailResponse, tags=["Resumes"])
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    resume = (
        db.query(Resume)
        .options(joinedload(Resume.candidate).joinedload(Candidate.skills))
        .filter(Resume.id == resume_id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return serialize_resume_detail(resume)


@router.delete("/resumes/{resume_id}", status_code=status.HTTP_200_OK, tags=["Resumes"])
def delete_resume(resume_id: int, db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    delete_resume_and_file(db, resume)
    return {"message": "Resume and associated candidate records deleted.", "id": resume_id}


@router.get("/candidates", response_model=list[CandidateResponse], tags=["Candidates"])
def list_candidates(
    search: str | None = Query(None),
    skill: str | None = Query(None),
    db: Session = Depends(get_db),
):
    query = db.query(Candidate).options(joinedload(Candidate.skills))
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(Candidate.full_name.ilike(term) | Candidate.summary.ilike(term))
    if skill and skill.strip():
        query = query.join(CandidateSkill).filter(CandidateSkill.skill_name.ilike(skill.strip()))
    items = query.order_by(desc(Candidate.created_at)).distinct().all()
    return [serialize_candidate(c) for c in items]


@router.get("/candidates/{candidate_id}", response_model=CandidateResponse, tags=["Candidates"])
def get_candidate(candidate_id: int, db: Session = Depends(get_db)):
    cand = (
        db.query(Candidate)
        .options(joinedload(Candidate.skills))
        .filter(Candidate.id == candidate_id)
        .first()
    )
    if not cand:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")
    return serialize_candidate(cand)


# ---------------------------------------------------------------------------
# Matching & Comparison
# ---------------------------------------------------------------------------
def _candidate_to_match_dict(cand: Candidate) -> dict:
    return {
        "full_name": cand.full_name,
        "email": cand.email,
        "phone": cand.phone,
        "estimated_experience_years": cand.estimated_experience_years,
        "projects": cand.projects or [],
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


@router.post("/matching/jobs/{job_id}/run", response_model=list[MatchResultResponse], tags=["Matching"])
def run_matching_for_job(
    job_id: int,
    payload: MatchRunRequest | None = None,
    db: Session = Depends(get_db),
):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    cand_query = db.query(Candidate).options(
        joinedload(Candidate.skills),
        joinedload(Candidate.resume),
    )
    if payload and payload.candidate_ids:
        cand_query = cand_query.filter(Candidate.id.in_(payload.candidate_ids))
    candidates = cand_query.all()

    if not candidates:
        return []

    settings = get_settings()
    weights = payload.weights.model_dump() if (payload and payload.weights) else settings.default_weights
    job_dict = {
        "title": job.title,
        "description": job.description,
        "required_skills": job.required_skills or [],
        "preferred_skills": job.preferred_skills or [],
        "min_experience_years": job.min_experience_years,
    }

    stored: list[MatchResult] = []
    for cand in candidates:
        if not cand.resume:
            continue
        calc = compute_job_candidate_match(job_dict, _candidate_to_match_dict(cand), cand.resume.raw_text, weights=weights)
        existing = (
            db.query(MatchResult)
            .filter(MatchResult.job_id == job.id, MatchResult.candidate_id == cand.id)
            .first()
        )
        if existing:
            for k, v in calc.items():
                setattr(existing, k, v)
            stored.append(existing)
        else:
            row = MatchResult(job_id=job.id, candidate_id=cand.id, **calc)
            db.add(row)
            stored.append(row)

    db.commit()
    for m in stored:
        db.refresh(m)
    stored.sort(key=lambda x: x.overall_score, reverse=True)
    return [serialize_match(m) for m in stored]


@router.get("/matching/jobs/{job_id}/results", response_model=list[MatchResultResponse], tags=["Matching"])
def get_job_match_results(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    results = (
        db.query(MatchResult)
        .options(joinedload(MatchResult.candidate).joinedload(Candidate.resume))
        .filter(MatchResult.job_id == job_id)
        .order_by(desc(MatchResult.overall_score))
        .all()
    )
    return [serialize_match(m) for m in results]


@router.patch("/matching/results/{match_id}/review", response_model=MatchResultResponse, tags=["Matching"])
def update_match_review(match_id: int, payload: MatchReviewUpdate, db: Session = Depends(get_db)):
    match = (
        db.query(MatchResult)
        .options(joinedload(MatchResult.candidate).joinedload(Candidate.resume))
        .filter(MatchResult.id == match_id)
        .first()
    )
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match result not found.")
    match.reviewer_status = payload.reviewer_status
    match.reviewer_notes = payload.reviewer_notes
    db.commit()
    db.refresh(match)
    return serialize_match(match)


@router.post("/matching/compare", response_model=CompareCandidatesResponse, tags=["Matching"])
def compare_candidates(payload: CompareCandidatesRequest, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == payload.job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    unique_ids = list(dict.fromkeys(payload.candidate_ids))
    candidates = (
        db.query(Candidate)
        .options(joinedload(Candidate.skills), joinedload(Candidate.resume))
        .filter(Candidate.id.in_(unique_ids))
        .all()
    )
    if not candidates:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No matching candidates found.")

    job_dict = {
        "title": job.title,
        "description": job.description,
        "required_skills": job.required_skills or [],
        "preferred_skills": job.preferred_skills or [],
        "min_experience_years": job.min_experience_years,
    }

    match_rows: list[MatchResult] = []
    for cand in candidates:
        existing = (
            db.query(MatchResult)
            .filter(MatchResult.job_id == job.id, MatchResult.candidate_id == cand.id)
            .first()
        )
        if not existing and cand.resume:
            calc = compute_job_candidate_match(job_dict, _candidate_to_match_dict(cand), cand.resume.raw_text)
            existing = MatchResult(job_id=job.id, candidate_id=cand.id, **calc)
            db.add(existing)
            db.commit()
            db.refresh(existing)
        if existing:
            match_rows.append(existing)

    match_rows.sort(key=lambda x: x.overall_score, reverse=True)
    return CompareCandidatesResponse(
        job_id=job.id,
        job_title=job.title,
        candidates=[serialize_match(m) for m in match_rows],
        candidate_details=[serialize_candidate(c) for c in candidates],
    )


# ---------------------------------------------------------------------------
# Resume Analysis & Interview Questions
# ---------------------------------------------------------------------------
@router.post("/analysis/resume/{resume_id}", response_model=ResumeAnalysisResponse, tags=["Analysis"])
def analyze_resume(resume_id: int, payload: ResumeAnalysisRequest, db: Session = Depends(get_db)):
    resume = (
        db.query(Resume)
        .options(joinedload(Resume.candidate).joinedload(Candidate.skills))
        .filter(Resume.id == resume_id)
        .first()
    )
    if not resume or not resume.candidate:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    cand = resume.candidate
    job_title: str | None = None
    job_fit_score: float | None = None
    matched_skills: list[str] = [s.skill_name for s in cand.skills if s.is_explicit]
    missing_skills: list[str] = []
    scoring_method: str | None = None
    job_id = payload.job_id

    job_dict: dict | None = None
    if payload.job_id is not None:
        job = db.query(Job).filter(Job.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target job not found.")
        job_title = job.title
        job_dict = {
            "title": job.title,
            "description": job.description,
            "required_skills": job.required_skills or [],
            "preferred_skills": job.preferred_skills or [],
            "min_experience_years": job.min_experience_years,
        }
    elif payload.job_description and payload.job_description.strip():
        extracted_jd = extract_job_requirements(payload.job_description)
        job_title = "Target Job Description"
        job_dict = {
            "title": job_title,
            "description": payload.job_description,
            "required_skills": extracted_jd["required_skills"],
            "preferred_skills": extracted_jd["preferred_skills"],
            "min_experience_years": extracted_jd["min_experience_years"],
        }

    if job_dict:
        calc = compute_job_candidate_match(job_dict, _candidate_to_match_dict(cand), resume.raw_text)
        job_fit_score = calc["overall_score"]
        matched_skills = list(dict.fromkeys(calc["matched_required_skills"] + calc["matched_preferred_skills"]))
        missing_skills = list(dict.fromkeys(calc["missing_required_skills"] + calc["missing_preferred_skills"]))
        scoring_method = calc["scoring_method"]

    cand_summary_dict = {
        "summary": cand.summary,
        "experience": cand.experience or [],
        "projects": cand.projects or [],
        "education": cand.education or [],
    }
    recs, method = generate_resume_recommendations(
        candidate=cand_summary_dict,
        missing_skills=missing_skills,
        matched_skills=matched_skills,
        job_title=job_title,
        use_llm=payload.use_llm,
        llm_consent=payload.llm_consent,
    )

    # Persist recommendations for this resume/job
    db.query(ResumeRecommendation).filter(
        ResumeRecommendation.resume_id == resume.id,
        ResumeRecommendation.job_id == job_id,
    ).delete(synchronize_session=False)

    saved_recs: list[RecommendationResponse] = []
    for r in recs:
        row = ResumeRecommendation(
            resume_id=resume.id,
            job_id=job_id,
            category=r["category"],
            priority=r["priority"],
            title=r["title"],
            detail=r["detail"],
            suggested_rewrite=r.get("suggested_rewrite"),
            generation_method=r["generation_method"],
        )
        db.add(row)
        db.flush()
        saved_recs.append(RecommendationResponse.model_validate(row))
    db.commit()

    return ResumeAnalysisResponse(
        resume_id=resume.id,
        candidate_id=cand.id,
        candidate_name=cand.full_name,
        job_id=job_id,
        job_fit_score=job_fit_score,
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        recommendations=saved_recs,
        generation_method=method,
        scoring_method=scoring_method,
        disclaimer=ANALYSIS_DISCLAIMER,
    )


@router.post("/analysis/interview-questions", response_model=InterviewQuestionsListResponse, tags=["Analysis"])
def create_interview_questions(payload: InterviewQuestionsRequest, db: Session = Depends(get_db)):
    job_title: str | None = None
    target_skills: list[str] = []
    cand_skills: list[str] = []
    cand_projects: list[dict] = []

    if payload.job_id is not None:
        job = db.query(Job).filter(Job.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
        job_title = job.title
        target_skills = list(dict.fromkeys((job.required_skills or []) + (job.preferred_skills or [])))
    elif payload.job_description and payload.job_description.strip():
        jd_skills = extract_skills(payload.job_description, include_inferred=False, enable_fuzzy=False)
        target_skills = [s["skill_name"] for s in jd_skills]
        job_title = "Target Role"

    if payload.candidate_id is not None:
        cand = (
            db.query(Candidate)
            .options(joinedload(Candidate.skills))
            .filter(Candidate.id == payload.candidate_id)
            .first()
        )
        if not cand:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Candidate not found.")
        cand_skills = [s.skill_name for s in cand.skills if s.is_explicit]
        cand_projects = cand.projects or []

    questions, method = generate_interview_questions(
        job_title=job_title,
        target_skills=target_skills,
        candidate_skills=cand_skills,
        candidate_projects=cand_projects,
        max_questions=payload.max_questions,
        use_llm=payload.use_llm,
        llm_consent=payload.llm_consent,
    )

    saved: list[InterviewQuestionResponse] = []
    for q in questions:
        row = InterviewQuestion(
            job_id=payload.job_id,
            candidate_id=payload.candidate_id,
            category=q["category"],
            topic=q["topic"],
            difficulty=q["difficulty"],
            question=q["question"],
            reason=q["reason"],
            answer_points=q["answer_points"],
            generation_method=q["generation_method"],
        )
        db.add(row)
        db.flush()
        saved.append(InterviewQuestionResponse.model_validate(row))
    db.commit()

    disclaimer = (
        "Generated via configured OpenAI-compatible LLM."
        if method.startswith("llm:")
        else "Generated from deterministic interview templates tailored to extracted skills and projects (no external LLM configured or consent not enabled)."
    )
    return InterviewQuestionsListResponse(
        questions=saved,
        generation_method=method,
        disclaimer=disclaimer,
    )


# ---------------------------------------------------------------------------
# Analytics & Reports
# ---------------------------------------------------------------------------
@router.get("/analytics/overview", response_model=AnalyticsOverviewResponse, tags=["Analytics"])
def analytics_overview(db: Session = Depends(get_db)):
    total_jobs = db.query(Job).count()
    total_resumes = db.query(Resume).count()
    total_candidates = db.query(Candidate).count()
    all_matches = (
        db.query(MatchResult)
        .options(joinedload(MatchResult.candidate).joinedload(Candidate.resume))
        .order_by(desc(MatchResult.updated_at))
        .all()
    )
    total_analyzed = len(all_matches)
    avg_score = round(sum(m.overall_score for m in all_matches) / total_analyzed, 1) if total_analyzed else None

    recent_jobs = (
        db.query(Job)
        .options(joinedload(Job.match_results))
        .order_by(desc(Job.created_at))
        .limit(5)
        .all()
    )

    buckets = [
        {"range": "0–39", "count": 0},
        {"range": "40–59", "count": 0},
        {"range": "60–74", "count": 0},
        {"range": "75–89", "count": 0},
        {"range": "90–100", "count": 0},
    ]
    for m in all_matches:
        s = m.overall_score
        if s < 40:
            buckets[0]["count"] += 1
        elif s < 60:
            buckets[1]["count"] += 1
        elif s < 75:
            buckets[2]["count"] += 1
        elif s < 90:
            buckets[3]["count"] += 1
        else:
            buckets[4]["count"] += 1

    explicit_skills = db.query(CandidateSkill.skill_name).filter(CandidateSkill.is_explicit.is_(True)).all()
    skill_counts = Counter(row[0] for row in explicit_skills)
    top_skills = [{"skill": k, "count": v} for k, v in skill_counts.most_common(10)]

    has_demo = (
        db.query(Job).filter(Job.is_demo.is_(True)).first() is not None
        or db.query(Resume).filter(Resume.is_demo.is_(True)).first() is not None
    )

    return AnalyticsOverviewResponse(
        total_jobs=total_jobs,
        total_resumes=total_resumes,
        total_candidates=total_candidates,
        total_analyzed=total_analyzed,
        avg_match_score=avg_score,
        recent_jobs=[serialize_job(j) for j in recent_jobs],
        recent_matches=[serialize_match(m) for m in all_matches[:6]],
        score_distribution=buckets,
        top_skills=top_skills,
        has_demo_data=has_demo,
    )


@router.get("/analytics/skills", response_model=SkillAnalyticsResponse, tags=["Analytics"])
def analytics_skills(db: Session = Depends(get_db)):
    rows = db.query(CandidateSkill.skill_name, CandidateSkill.category).filter(CandidateSkill.is_explicit.is_(True)).all()
    by_skill_counter = Counter(r[0] for r in rows)
    by_cat_counter = Counter(r[1] for r in rows)
    return SkillAnalyticsResponse(
        total_unique_skills=len(by_skill_counter),
        by_skill=[{"skill": k, "count": v} for k, v in by_skill_counter.most_common(25)],
        by_category=[{"category": k, "count": v} for k, v in by_cat_counter.most_common()],
    )


@router.get("/reports/jobs/{job_id}", response_model=JobReportResponse, tags=["Reports"])
def job_report(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).options(joinedload(Job.match_results)).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    matches = (
        db.query(MatchResult)
        .options(joinedload(MatchResult.candidate).joinedload(Candidate.resume))
        .filter(MatchResult.job_id == job_id)
        .order_by(desc(MatchResult.overall_score))
        .all()
    )
    scores = [m.overall_score for m in matches]
    shortlisted = sum(1 for m in matches if m.reviewer_status == "shortlisted")
    summary = {
        "total_candidates_evaluated": len(matches),
        "shortlisted_count": shortlisted,
        "average_score": round(sum(scores) / len(scores), 1) if scores else None,
        "highest_score": round(max(scores), 1) if scores else None,
        "lowest_score": round(min(scores), 1) if scores else None,
        "scoring_method": matches[0].scoring_method if matches else similarity_engine.backend_name,
    }
    return JobReportResponse(
        generated_at=datetime.now(timezone.utc),
        job=serialize_job(job),
        summary=summary,
        ranked_candidates=[serialize_match(m) for m in matches],
        fairness_notice=FAIRNESS_NOTICE,
    )
