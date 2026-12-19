from sqlalchemy.orm import Session

from app.models.models import Candidate, Job, MatchResult, Resume
from app.schemas.schemas import (
    CandidateResponse,
    CandidateSkillResponse,
    JobResponse,
    MatchResultResponse,
    ResumeDetailResponse,
    ResumeSummaryResponse,
)


def serialize_job(job: Job, db: Session | None = None) -> JobResponse:
    matches = job.match_results if job.match_results is not None else []
    count = len(matches)
    avg = round(sum(m.overall_score for m in matches) / count, 1) if count else None
    return JobResponse(
        id=job.id,
        title=job.title,
        company=job.company,
        location=job.location,
        description=job.description,
        required_skills=job.required_skills or [],
        preferred_skills=job.preferred_skills or [],
        min_experience_years=job.min_experience_years,
        responsibilities=job.responsibilities or [],
        education_requirements=job.education_requirements or [],
        status=job.status,
        is_demo=job.is_demo,
        created_at=job.created_at,
        updated_at=job.updated_at,
        match_count=count,
        avg_match_score=avg,
    )


def serialize_candidate(candidate: Candidate) -> CandidateResponse:
    skills = [
        CandidateSkillResponse.model_validate(s)
        for s in sorted(
            candidate.skills,
            key=lambda x: (not x.is_explicit, -x.confidence, x.skill_name.lower()),
        )
    ]
    return CandidateResponse(
        id=candidate.id,
        resume_id=candidate.resume_id,
        full_name=candidate.full_name,
        email=candidate.email,
        phone=candidate.phone,
        summary=candidate.summary,
        education=candidate.education or [],
        experience=candidate.experience or [],
        projects=candidate.projects or [],
        certifications=candidate.certifications or [],
        technologies=candidate.technologies or [],
        estimated_experience_years=candidate.estimated_experience_years,
        is_demo=candidate.is_demo,
        skills=skills,
        created_at=candidate.created_at,
        updated_at=candidate.updated_at,
    )


def serialize_resume_summary(resume: Resume) -> ResumeSummaryResponse:
    cand = resume.candidate
    top_skills = []
    if cand and cand.skills:
        top_skills = [s.skill_name for s in cand.skills if s.is_explicit][:6]
    return ResumeSummaryResponse(
        id=resume.id,
        original_filename=resume.original_filename,
        file_ext=resume.file_ext,
        file_size_bytes=resume.file_size_bytes,
        char_count=resume.char_count,
        parse_status=resume.parse_status,
        parse_warnings=resume.parse_warnings or [],
        is_demo=resume.is_demo,
        created_at=resume.created_at,
        candidate_id=cand.id if cand else None,
        candidate_name=cand.full_name if cand else None,
        skill_count=len(cand.skills) if cand else 0,
        estimated_experience_years=cand.estimated_experience_years if cand else None,
        top_skills=top_skills,
    )


def serialize_resume_detail(resume: Resume) -> ResumeDetailResponse:
    preview = resume.raw_text[:2000] + ("..." if len(resume.raw_text) > 2000 else "")
    return ResumeDetailResponse(
        id=resume.id,
        original_filename=resume.original_filename,
        file_ext=resume.file_ext,
        mime_type=resume.mime_type,
        file_size_bytes=resume.file_size_bytes,
        char_count=resume.char_count,
        parse_status=resume.parse_status,
        parse_warnings=resume.parse_warnings or [],
        raw_text_preview=preview,
        is_demo=resume.is_demo,
        created_at=resume.created_at,
        candidate=serialize_candidate(resume.candidate) if resume.candidate else None,
    )


def serialize_match(match: MatchResult) -> MatchResultResponse:
    cand = match.candidate
    res = cand.resume if cand else None
    return MatchResultResponse(
        id=match.id,
        job_id=match.job_id,
        candidate_id=match.candidate_id,
        candidate_name=cand.full_name if cand else None,
        resume_id=res.id if res else 0,
        original_filename=res.original_filename if res else "unknown",
        overall_score=match.overall_score,
        required_skill_score=match.required_skill_score,
        preferred_skill_score=match.preferred_skill_score,
        semantic_score=match.semantic_score,
        experience_score=match.experience_score,
        project_score=match.project_score,
        matched_required_skills=match.matched_required_skills or [],
        missing_required_skills=match.missing_required_skills or [],
        matched_preferred_skills=match.matched_preferred_skills or [],
        missing_preferred_skills=match.missing_preferred_skills or [],
        evidence=match.evidence or {},
        explanation=match.explanation,
        scoring_method=match.scoring_method,
        weights_used=match.weights_used or {},
        reviewer_status=match.reviewer_status,
        reviewer_notes=match.reviewer_notes,
        estimated_experience_years=cand.estimated_experience_years if cand else None,
        projects_count=len(cand.projects) if cand and cand.projects else 0,
        is_demo=bool(cand.is_demo) if cand else False,
        updated_at=match.updated_at,
    )
