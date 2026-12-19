export interface HealthResponse {
  status: string
  app_name: string
  environment: string
  database: string
  embedding_backend: string
  llm_configured: boolean
  llm_model: string | null
  version: string
}

export interface Job {
  id: number
  title: string
  company: string | null
  location: string | null
  description: string
  required_skills: string[]
  preferred_skills: string[]
  min_experience_years: number | null
  responsibilities: string[]
  education_requirements: string[]
  status: string
  is_demo: boolean
  created_at: string
  updated_at: string
  match_count: number
  avg_match_score: number | null
}

export interface JobListResponse {
  items: Job[]
  total: number
  page: number
  page_size: number
}

export interface JobExtractResponse {
  required_skills: string[]
  preferred_skills: string[]
  min_experience_years: number | null
  responsibilities: string[]
  education_requirements: string[]
  all_detected_skills: { skill_name: string; category: string; match_type: string; confidence: number }[]
}

export interface CandidateSkill {
  id: number
  skill_name: string
  category: string
  match_type: string
  is_explicit: boolean
  confidence: number
  evidence: string | null
}

export interface Candidate {
  id: number
  resume_id: number
  full_name: string | null
  email: string | null
  phone: string | null
  summary: string | null
  education: { degree_or_entry: string; year?: string | null }[]
  experience: { title: string; period?: string | null; highlights: string[] }[]
  projects: { name: string; description: string; technologies: string[] }[]
  certifications: string[]
  technologies: string[]
  estimated_experience_years: number | null
  is_demo: boolean
  skills: CandidateSkill[]
  created_at: string
  updated_at: string
}

export interface ResumeSummary {
  id: number
  original_filename: string
  file_ext: string
  file_size_bytes: number
  char_count: number
  parse_status: string
  parse_warnings: string[]
  is_demo: boolean
  created_at: string
  candidate_id: number | null
  candidate_name: string | null
  skill_count: number
  estimated_experience_years: number | null
  top_skills: string[]
}

export interface ResumeDetail {
  id: number
  original_filename: string
  file_ext: string
  mime_type: string | null
  file_size_bytes: number
  char_count: number
  parse_status: string
  parse_warnings: string[]
  raw_text_preview: string
  is_demo: boolean
  created_at: string
  candidate: Candidate | null
}

export interface BulkUploadResult {
  total: number
  uploaded: number
  duplicates: number
  failed: number
  results: {
    filename: string
    status: 'uploaded' | 'duplicate' | 'failed'
    resume_id: number | null
    candidate_id: number | null
    candidate_name: string | null
    message: string
  }[]
}

export interface MatchEvidenceItem {
  match_type: string
  is_explicit: boolean
  confidence: number
  snippet: string
}

export interface MatchResult {
  id: number
  job_id: number
  candidate_id: number
  candidate_name: string | null
  resume_id: number
  original_filename: string
  overall_score: number
  required_skill_score: number
  preferred_skill_score: number
  semantic_score: number
  experience_score: number
  project_score: number
  matched_required_skills: string[]
  missing_required_skills: string[]
  matched_preferred_skills: string[]
  missing_preferred_skills: string[]
  evidence: Record<string, MatchEvidenceItem>
  explanation: string
  scoring_method: string
  weights_used: Record<string, number>
  reviewer_status: string
  reviewer_notes: string | null
  estimated_experience_years: number | null
  projects_count: number
  is_demo: boolean
  updated_at: string
}

export interface CompareResponse {
  job_id: number
  job_title: string
  candidates: MatchResult[]
  candidate_details: Candidate[]
}

export interface Recommendation {
  id: number | null
  category: string
  priority: string
  title: string
  detail: string
  suggested_rewrite: string | null
  generation_method: string
}

export interface ResumeAnalysisResponse {
  resume_id: number
  candidate_id: number
  candidate_name: string | null
  job_id: number | null
  job_fit_score: number | null
  matched_skills: string[]
  missing_skills: string[]
  recommendations: Recommendation[]
  generation_method: string
  scoring_method: string | null
  disclaimer: string
}

export interface InterviewQuestion {
  id: number | null
  category: string
  topic: string
  difficulty: string
  question: string
  reason: string
  answer_points: string[]
  generation_method: string
}

export interface InterviewQuestionsResponse {
  questions: InterviewQuestion[]
  generation_method: string
  disclaimer: string
}

export interface AnalyticsOverview {
  total_jobs: number
  total_resumes: number
  total_candidates: number
  total_analyzed: number
  avg_match_score: number | null
  recent_jobs: Job[]
  recent_matches: MatchResult[]
  score_distribution: { range: string; count: number }[]
  top_skills: { skill: string; count: number }[]
  has_demo_data: boolean
}

export interface JobReport {
  generated_at: string
  job: Job
  summary: {
    total_candidates_evaluated: number
    shortlisted_count: number
    average_score: number | null
    highest_score: number | null
    lowest_score: number | null
    scoring_method: string
  }
  ranked_candidates: MatchResult[]
  fairness_notice: string
}

export interface AppSettings {
  app_name: string
  environment: string
  max_upload_size_mb: number
  embedding_model: string
  embedding_backend: string
  use_sentence_transformers: boolean
  llm_configured: boolean
  llm_base_url: string
  llm_model: string
  default_weights: Record<string, number>
  total_skills_in_taxonomy: number
  workspace_notice: string
}
