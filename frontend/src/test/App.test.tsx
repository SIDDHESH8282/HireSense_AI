import { describe, expect, it, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { AppProvider } from '../hooks/AppContext'
import { DashboardPage } from '../pages/DashboardPage'
import { JobsPage } from '../pages/JobsPage'
import { ResumeUploadPage } from '../pages/ResumeUploadPage'
import { CandidatesPage } from '../pages/CandidatesPage'
import { JobMatchesPage } from '../pages/JobMatchesPage'
import { hiresenseApi } from '../services/api'

vi.mock('../services/api', () => ({
  getErrorMessage: (e: unknown) => (e instanceof Error ? e.message : 'Error'),
  hiresenseApi: {
    overview: vi.fn(),
    listJobs: vi.fn(),
    listResumes: vi.fn(),
    getJob: vi.fn(),
    getMatchResults: vi.fn(),
    runMatching: vi.fn(),
    seedDemo: vi.fn(),
    clearDemo: vi.fn(),
    deleteJob: vi.fn(),
    deleteResume: vi.fn(),
    bulkUploadResumes: vi.fn(),
    updateMatchReview: vi.fn(),
    jobReport: vi.fn(),
  },
}))

const mockedApi = vi.mocked(hiresenseApi)

function renderWithRouter(ui: React.ReactElement, route = '/', path = '*') {
  return render(
    <AppProvider>
      <MemoryRouter initialEntries={[route]}>
        <Routes>
          <Route path={path} element={ui} />
        </Routes>
      </MemoryRouter>
    </AppProvider>
  )
}

describe('HireSense AI Frontend Views', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('renders dashboard empty state when database has no records', async () => {
    mockedApi.overview.mockResolvedValue({
      total_jobs: 0,
      total_resumes: 0,
      total_candidates: 0,
      total_analyzed: 0,
      avg_match_score: null,
      recent_jobs: [],
      recent_matches: [],
      score_distribution: [],
      top_skills: [],
      has_demo_data: false,
    })

    renderWithRouter(<DashboardPage />)
    await waitFor(() => {
      expect(screen.getByText('No recruiting data yet')).toBeInTheDocument()
    })
    expect(screen.getAllByRole('button', { name: /Load Synthetic Demo Data/i }).length).toBeGreaterThanOrEqual(1)
  })

  it('renders dashboard metrics from API data', async () => {
    mockedApi.overview.mockResolvedValue({
      total_jobs: 2,
      total_resumes: 3,
      total_candidates: 3,
      total_analyzed: 6,
      avg_match_score: 74.5,
      recent_jobs: [],
      recent_matches: [],
      score_distribution: [{ range: '60–74', count: 3 }],
      top_skills: [{ skill: 'Python', count: 3 }],
      has_demo_data: true,
    })

    renderWithRouter(<DashboardPage />)
    await waitFor(() => {
      expect(screen.getByText('74.5/100')).toBeInTheDocument()
    })
    expect(screen.getByText(/synthetic demo records/i)).toBeInTheDocument()
  })

  it('renders empty state on JobsPage and Candidate list', async () => {
    mockedApi.listJobs.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 50 })
    renderWithRouter(<JobsPage />)
    await waitFor(() => {
      expect(screen.getByText('No jobs found')).toBeInTheDocument()
    })

    mockedApi.listResumes.mockResolvedValue({ items: [], total: 0 })
    renderWithRouter(<CandidatesPage />)
    await waitFor(() => {
      expect(screen.getByText('No candidate resumes yet')).toBeInTheDocument()
    })
  })

  it('renders ResumeUploadPage dropzone', () => {
    renderWithRouter(<ResumeUploadPage />)
    expect(screen.getByText(/Drop PDF or DOCX resumes here/i)).toBeInTheDocument()
  })

  it('renders ranked match results on JobMatchesPage', async () => {
    mockedApi.getJob.mockResolvedValue({
      id: 1,
      title: 'Python AI Engineer',
      company: 'TestCo',
      location: 'Remote',
      description: 'Build APIs and NLP pipelines in Python and FastAPI.',
      required_skills: ['Python', 'FastAPI'],
      preferred_skills: ['Docker'],
      min_experience_years: 2,
      responsibilities: [],
      education_requirements: [],
      status: 'active',
      is_demo: false,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      match_count: 1,
      avg_match_score: 82.0,
    })
    mockedApi.getMatchResults.mockResolvedValue([
      {
        id: 10,
        job_id: 1,
        candidate_id: 5,
        candidate_name: 'Candidate A',
        resume_id: 5,
        original_filename: 'a.docx',
        overall_score: 82.0,
        required_skill_score: 100,
        preferred_skill_score: 0,
        semantic_score: 75,
        experience_score: 90,
        project_score: 70,
        matched_required_skills: ['Python', 'FastAPI'],
        missing_required_skills: [],
        matched_preferred_skills: [],
        missing_preferred_skills: ['Docker'],
        evidence: {},
        explanation: 'Strong alignment on Python and FastAPI.',
        scoring_method: 'tfidf-cosine-fallback',
        weights_used: {},
        reviewer_status: 'pending_review',
        reviewer_notes: null,
        estimated_experience_years: 3,
        projects_count: 2,
        is_demo: false,
        updated_at: new Date().toISOString(),
      },
    ])

    renderWithRouter(<JobMatchesPage />, '/jobs/1/matches', '/jobs/:id/matches')
    await waitFor(() => {
      expect(screen.getByText('Candidate A')).toBeInTheDocument()
      expect(screen.getByText('82.0/100')).toBeInTheDocument()
    })
  })
})
