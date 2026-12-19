import axios from 'axios'
import type {
  AnalyticsOverview,
  AppSettings,
  BulkUploadResult,
  Candidate,
  CompareResponse,
  HealthResponse,
  InterviewQuestionsResponse,
  Job,
  JobExtractResponse,
  JobListResponse,
  JobReport,
  MatchResult,
  ResumeAnalysisResponse,
  ResumeDetail,
  ResumeSummary,
} from '../types'

const baseURL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export const api = axios.create({
  baseURL,
  timeout: 60000,
})

export function getErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg)
    return err.message || 'Network request failed.'
  }
  if (err instanceof Error) return err.message
  return 'An unexpected error occurred.'
}

export const hiresenseApi = {
  health: () => api.get<HealthResponse>('/health').then((r) => r.data),
  settings: () => api.get<AppSettings>('/settings').then((r) => r.data),
  seedDemo: () => api.post('/demo/seed').then((r) => r.data),
  clearDemo: () => api.delete('/demo/clear').then((r) => r.data),

  // Analytics
  overview: () => api.get<AnalyticsOverview>('/analytics/overview').then((r) => r.data),
  skillAnalytics: () => api.get('/analytics/skills').then((r) => r.data),

  // Jobs
  listJobs: (params?: { page?: number; page_size?: number; search?: string }) =>
    api.get<JobListResponse>('/jobs', { params }).then((r) => r.data),
  getJob: (jobId: number) => api.get<Job>(`/jobs/${jobId}`).then((r) => r.data),
  extractJob: (description: string) =>
    api.post<JobExtractResponse>('/jobs/extract', { description }).then((r) => r.data),
  createJob: (payload: Partial<Job> & { auto_extract?: boolean }) =>
    api.post<Job>('/jobs', payload).then((r) => r.data),
  updateJob: (jobId: number, payload: Partial<Job>) =>
    api.put<Job>(`/jobs/${jobId}`, payload).then((r) => r.data),
  deleteJob: (jobId: number) => api.delete(`/jobs/${jobId}`).then((r) => r.data),

  // Resumes
  listResumes: (params?: { page?: number; page_size?: number; search?: string }) =>
    api.get<{ items: ResumeSummary[]; total: number }>('/resumes', { params }).then((r) => r.data),
  getResume: (resumeId: number) => api.get<ResumeDetail>(`/resumes/${resumeId}`).then((r) => r.data),
  uploadResume: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post<ResumeDetail>('/resumes/upload', fd).then((r) => r.data)
  },
  bulkUploadResumes: (files: File[]) => {
    const fd = new FormData()
    files.forEach((f) => fd.append('files', f))
    return api.post<BulkUploadResult>('/resumes/bulk-upload', fd).then((r) => r.data)
  },
  deleteResume: (resumeId: number) => api.delete(`/resumes/${resumeId}`).then((r) => r.data),

  // Candidates
  listCandidates: (params?: { search?: string; skill?: string }) =>
    api.get<Candidate[]>('/candidates', { params }).then((r) => r.data),
  getCandidate: (candidateId: number) => api.get<Candidate>(`/candidates/${candidateId}`).then((r) => r.data),

  // Matching & Comparison
  runMatching: (jobId: number, weights?: Record<string, number>) =>
    api.post<MatchResult[]>(`/matching/jobs/${jobId}/run`, weights ? { weights } : {}).then((r) => r.data),
  getMatchResults: (jobId: number) =>
    api.get<MatchResult[]>(`/matching/jobs/${jobId}/results`).then((r) => r.data),
  updateMatchReview: (matchId: number, reviewer_status: string, reviewer_notes?: string) =>
    api.patch<MatchResult>(`/matching/results/${matchId}/review`, { reviewer_status, reviewer_notes }).then((r) => r.data),
  compareCandidates: (job_id: number, candidate_ids: number[]) =>
    api.post<CompareResponse>('/matching/compare', { job_id, candidate_ids }).then((r) => r.data),
  jobReport: (jobId: number) => api.get<JobReport>(`/reports/jobs/${jobId}`).then((r) => r.data),

  // Analysis & Interview Prep
  analyzeResume: (resumeId: number, payload: { job_id?: number; job_description?: string; use_llm?: boolean; llm_consent?: boolean }) =>
    api.post<ResumeAnalysisResponse>(`/analysis/resume/${resumeId}`, payload).then((r) => r.data),
  generateQuestions: (payload: {
    job_id?: number
    candidate_id?: number
    job_description?: string
    max_questions?: number
    use_llm?: boolean
    llm_consent?: boolean
  }) => api.post<InterviewQuestionsResponse>('/analysis/interview-questions', payload).then((r) => r.data),
}
