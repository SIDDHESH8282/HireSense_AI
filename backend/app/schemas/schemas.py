from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


# --- Health ---
class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    database: str
    embedding_backend: str
    llm_configured: bool
    llm_model: Optional[str] = None
    version: str = "1.0.0"


# --- Jobs ---
class JobBase(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    company: Optional[str] = Field(None, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    description: str = Field(..., min_length=20)
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    min_experience_years: Optional[float] = Field(None, ge=0, le=50)
    responsibilities: list[str] = Field(default_factory=list)
    education_requirements: list[str] = Field(default_factory=list)
    status: str = Field(default="active", max_length=32)


class JobCreate(JobBase):
    auto_extract: bool = True


class JobUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=255)
    company: Optional[str] = Field(None, max_length=255)
    location: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = Field(None, min_length=20)
    required_skills: Optional[list[str]] = None
    preferred_skills: Optional[list[str]] = None
    min_experience_years: Optional[float] = Field(None, ge=0, le=50)
    responsibilities: Optional[list[str]] = None
    education_requirements: Optional[list[str]] = None
    status: Optional[str] = Field(None, max_length=32)


class JobExtractRequest(BaseModel):
    description: str = Field(..., min_length=20)


class JobExtractResponse(BaseModel):
    required_skills: list[str]
    preferred_skills: list[str]
    min_experience_years: Optional[float]
    responsibilities: list[str]
    education_requirements: list[str]
    all_detected_skills: list[dict[str, Any]]


class JobResponse(JobBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_demo: bool = False
    created_at: datetime
    updated_at: datetime
    match_count: int = 0
    avg_match_score: Optional[float] = None


class JobListResponse(BaseModel):
    items: list[JobResponse]
    total: int
    page: int
    page_size: int


# --- Skills & Candidates ---
class CandidateSkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    skill_name: str
    category: str
    match_type: str
    is_explicit: bool
    confidence: float
    evidence: Optional[str] = None


class CandidateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    resume_id: int
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    summary: Optional[str] = None
    education: list[Any] = Field(default_factory=list)
    experience: list[Any] = Field(default_factory=list)
    projects: list[Any] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    estimated_experience_years: Optional[float] = None
    is_demo: bool = False
    skills: list[CandidateSkillResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ResumeSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    original_filename: str
    file_ext: str
    file_size_bytes: int
    char_count: int
    parse_status: str
    parse_warnings: list[str] = Field(default_factory=list)
    is_demo: bool = False
    created_at: datetime
    candidate_id: Optional[int] = None
    candidate_name: Optional[str] = None
    skill_count: int = 0
    estimated_experience_years: Optional[float] = None
    top_skills: list[str] = Field(default_factory=list)


class ResumeDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    original_filename: str
    file_ext: str
    mime_type: Optional[str] = None
    file_size_bytes: int
    char_count: int
    parse_status: str
    parse_warnings: list[str] = Field(default_factory=list)
    raw_text_preview: str
    is_demo: bool = False
    created_at: datetime
    candidate: Optional[CandidateResponse] = None


class ResumeListResponse(BaseModel):
    items: list[ResumeSummaryResponse]
    total: int
    page: int
    page_size: int


class BulkUploadItemResult(BaseModel):
    filename: str
    status: str  # "uploaded" | "duplicate" | "failed"
    resume_id: Optional[int] = None
    candidate_id: Optional[int] = None
    candidate_name: Optional[str] = None
    message: str


class BulkUploadResponse(BaseModel):
    total: int
    uploaded: int
    duplicates: int
    failed: int
    results: list[BulkUploadItemResult]


# --- Matching ---
class MatchWeights(BaseModel):
    required_skills: float = Field(default=0.45, ge=0.0, le=1.0)
    preferred_skills: float = Field(default=0.15, ge=0.0, le=1.0)
    semantic_similarity: float = Field(default=0.20, ge=0.0, le=1.0)
    experience: float = Field(default=0.15, ge=0.0, le=1.0)
    projects: float = Field(default=0.05, ge=0.0, le=1.0)

    @field_validator("projects")
    @classmethod
    def check_total_weight(cls, v, info):
        total = (
            info.data.get("required_skills", 0.0)
            + info.data.get("preferred_skills", 0.0)
            + info.data.get("semantic_similarity", 0.0)
            + info.data.get("experience", 0.0)
            + v
        )
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Matching weights must sum to 1.0 (got {total:.2f}).")
        return v


class MatchRunRequest(BaseModel):
    candidate_ids: Optional[list[int]] = None
    weights: Optional[MatchWeights] = None


class MatchResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    job_id: int
    candidate_id: int
    candidate_name: Optional[str] = None
    resume_id: int
    original_filename: str
    overall_score: float
    required_skill_score: float
    preferred_skill_score: float
    semantic_score: float
    experience_score: float
    project_score: float
    matched_required_skills: list[str]
    missing_required_skills: list[str]
    matched_preferred_skills: list[str]
    missing_preferred_skills: list[str]
    evidence: dict[str, Any]
    explanation: str
    scoring_method: str
    weights_used: dict[str, float]
    reviewer_status: str
    reviewer_notes: Optional[str] = None
    estimated_experience_years: Optional[float] = None
    projects_count: int = 0
    is_demo: bool = False
    updated_at: datetime


class MatchReviewUpdate(BaseModel):
    reviewer_status: str = Field(..., pattern="^(pending_review|shortlisted|hold|reviewed)$")
    reviewer_notes: Optional[str] = Field(None, max_length=2000)


class CompareCandidatesRequest(BaseModel):
    job_id: int
    candidate_ids: list[int] = Field(..., min_length=1, max_length=3)


class CompareCandidatesResponse(BaseModel):
    job_id: int
    job_title: str
    candidates: list[MatchResultResponse]
    candidate_details: list[CandidateResponse]


# --- Analysis & Interview Questions ---
class ResumeAnalysisRequest(BaseModel):
    job_id: Optional[int] = None
    job_description: Optional[str] = None
    use_llm: bool = False
    llm_consent: bool = False


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: Optional[int] = None
    category: str
    priority: str
    title: str
    detail: str
    suggested_rewrite: Optional[str] = None
    generation_method: str


class ResumeAnalysisResponse(BaseModel):
    resume_id: int
    candidate_id: int
    candidate_name: Optional[str] = None
    job_id: Optional[int] = None
    job_fit_score: Optional[float] = None
    matched_skills: list[str]
    missing_skills: list[str]
    recommendations: list[RecommendationResponse]
    generation_method: str
    scoring_method: Optional[str] = None
    disclaimer: str


class InterviewQuestionsRequest(BaseModel):
    job_id: Optional[int] = None
    candidate_id: Optional[int] = None
    job_description: Optional[str] = None
    max_questions: int = Field(default=10, ge=3, le=20)
    use_llm: bool = False
    llm_consent: bool = False


class InterviewQuestionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: Optional[int] = None
    category: str
    topic: str
    difficulty: str
    question: str
    reason: str
    answer_points: list[str]
    generation_method: str


class InterviewQuestionsListResponse(BaseModel):
    questions: list[InterviewQuestionResponse]
    generation_method: str
    disclaimer: str


# --- Analytics ---
class AnalyticsOverviewResponse(BaseModel):
    total_jobs: int
    total_resumes: int
    total_candidates: int
    total_analyzed: int
    avg_match_score: Optional[float] = None
    recent_jobs: list[JobResponse]
    recent_matches: list[MatchResultResponse]
    score_distribution: list[dict[str, Any]]
    top_skills: list[dict[str, Any]]
    has_demo_data: bool = False


class SkillAnalyticsResponse(BaseModel):
    total_unique_skills: int
    by_skill: list[dict[str, Any]]
    by_category: list[dict[str, Any]]


# --- Reports ---
class JobReportResponse(BaseModel):
    generated_at: datetime
    job: JobResponse
    summary: dict[str, Any]
    ranked_candidates: list[MatchResultResponse]
    fairness_notice: str


# --- Settings ---
class SettingsResponse(BaseModel):
    app_name: str
    environment: str
    max_upload_size_mb: int
    embedding_model: str
    embedding_backend: str
    use_sentence_transformers: bool
    llm_configured: bool
    llm_base_url: str
    llm_model: str
    default_weights: dict[str, float]
    total_skills_in_taxonomy: int
    workspace_notice: str


class DemoDataResponse(BaseModel):
    message: str
    jobs_created: int
    resumes_created: int
    matches_created: int
