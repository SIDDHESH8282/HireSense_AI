import React, { useEffect, useState } from 'react'
import { Link, useParams, useNavigate } from 'react-router-dom'
import {
  ArrowLeft,
  Play,
  Download,
  GitCompareArrows,
  ChevronDown,
  ChevronUp,
  SlidersHorizontal,
  Edit,
  ShieldCheck,
} from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { Job, MatchResult } from '../types'
import { EmptyState, ErrorState, LoadingState, ScoreBadge } from '../components/UI'
import { useApp } from '../hooks/AppContext'

export function JobMatchesPage() {
  const { id } = useParams()
  const jobId = Number(id)
  const navigate = useNavigate()
  const { notify } = useApp()

  const [job, setJob] = useState<Job | null>(null)
  const [matches, setMatches] = useState<MatchResult[]>([])
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [expandedId, setExpandedId] = useState<number | null>(null)
  const [selectedForCompare, setSelectedForCompare] = useState<number[]>([])
  const [showWeights, setShowWeights] = useState(false)
  const [weights, setWeights] = useState({
    required_skills: 45,
    preferred_skills: 15,
    semantic_similarity: 20,
    experience: 15,
    projects: 5,
  })

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const [jobRes, matchRes] = await Promise.all([
        hiresenseApi.getJob(jobId),
        hiresenseApi.getMatchResults(jobId),
      ])
      setJob(jobRes)
      setMatches(matchRes)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!Number.isNaN(jobId)) load()
  }, [jobId])

  const weightSum =
    weights.required_skills +
    weights.preferred_skills +
    weights.semantic_similarity +
    weights.experience +
    weights.projects

  const handleRunMatching = async () => {
    if (weightSum !== 100) {
      notify(`Weights must sum to 100% (currently ${weightSum}%).`, 'error')
      return
    }
    setRunning(true)
    try {
      const norm = {
        required_skills: weights.required_skills / 100,
        preferred_skills: weights.preferred_skills / 100,
        semantic_similarity: weights.semantic_similarity / 100,
        experience: weights.experience / 100,
        projects: weights.projects / 100,
      }
      const res = await hiresenseApi.runMatching(jobId, norm)
      setMatches(res)
      notify(`Evaluated ${res.length} candidate(s).`, 'success')
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setRunning(false)
    }
  }

  const handleReviewChange = async (matchId: number, statusVal: string) => {
    try {
      const updated = await hiresenseApi.updateMatchReview(matchId, statusVal)
      setMatches((prev) => prev.map((m) => (m.id === matchId ? updated : m)))
      notify(`Updated reviewer status to '${statusVal.replace('_', ' ')}'.`, 'success')
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    }
  }

  const handleDownloadReport = async () => {
    try {
      const report = await hiresenseApi.jobReport(jobId)
      const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `hiresense-job-${jobId}-report.json`
      a.click()
      URL.revokeObjectURL(url)
      notify('Job report exported as JSON.', 'success')
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    }
  }

  const toggleCompare = (candId: number) => {
    setSelectedForCompare((prev) => {
      if (prev.includes(candId)) return prev.filter((x) => x !== candId)
      if (prev.length >= 3) {
        notify('Select up to 3 candidates to compare.', 'info')
        return prev
      }
      return [...prev, candId]
    })
  }

  if (loading) return <LoadingState message="Loading job matching results..." />
  if (error) return <ErrorState message={error} onRetry={load} />
  if (!job) return null

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div>
          <Link to="/jobs" className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-blue-500">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Jobs
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">{job.title}</h1>
            {job.is_demo && (
              <span className="badge bg-violet-500/15 text-violet-500 border border-violet-500/30">Demo</span>
            )}
          </div>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            {job.required_skills.length} required skills · {job.preferred_skills.length} preferred skills
            {job.min_experience_years ? ` · ${job.min_experience_years}+ yrs target` : ''}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button onClick={() => setShowWeights((s) => !s)} className="btn-secondary text-xs">
            <SlidersHorizontal className="h-3.5 w-3.5" /> Weights
          </button>
          <Link to={`/jobs/${job.id}/edit`} className="btn-secondary text-xs">
            <Edit className="h-3.5 w-3.5" /> Edit Job
          </Link>
          <button onClick={handleDownloadReport} className="btn-secondary text-xs">
            <Download className="h-3.5 w-3.5" /> Export Report
          </button>
          {selectedForCompare.length >= 2 && (
            <button
              onClick={() => navigate(`/compare?jobId=${job.id}&candidates=${selectedForCompare.join(',')}`)}
              className="btn-secondary text-xs border-violet-500/40 text-violet-500"
            >
              <GitCompareArrows className="h-3.5 w-3.5" /> Compare ({selectedForCompare.length})
            </button>
          )}
          <button onClick={handleRunMatching} disabled={running} className="btn-primary text-xs">
            <Play className="h-3.5 w-3.5" /> {running ? 'Running...' : 'Run Matching'}
          </button>
        </div>
      </div>

      {showWeights && (
        <div className="card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">Configurable Scoring Weights</h3>
            <span className={`text-xs font-semibold ${weightSum === 100 ? 'text-emerald-500' : 'text-rose-500'}`}>
              Total: {weightSum}%
            </span>
          </div>
          <div className="grid gap-4 sm:grid-cols-5">
            {(
              [
                ['required_skills', 'Required Skills'],
                ['preferred_skills', 'Preferred Skills'],
                ['semantic_similarity', 'Semantic Sim.'],
                ['experience', 'Experience'],
                ['projects', 'Projects'],
              ] as const
            ).map(([key, label]) => (
              <div key={key}>
                <label className="text-xs text-slate-500 dark:text-slate-400 flex justify-between mb-1">
                  <span>{label}</span>
                  <span className="font-semibold text-slate-900 dark:text-slate-100">{weights[key]}%</span>
                </label>
                <input
                  type="range"
                  min={0}
                  max={80}
                  step={5}
                  value={weights[key]}
                  onChange={(e) => setWeights((prev) => ({ ...prev, [key]: Number(e.target.value) }))}
                  className="w-full accent-blue-500"
                />
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="rounded-lg border border-blue-500/20 bg-blue-500/5 px-4 py-2.5 text-xs text-slate-600 dark:text-slate-400 flex items-start gap-2">
        <ShieldCheck className="h-4 w-4 text-emerald-500 shrink-0 mt-0.5" />
        <span>
          Scores are configurable <strong>job-fit indicators</strong> for human review — not automated hiring decisions or scientifically validated hiring probabilities. Personal contact details are stripped prior to similarity scoring.
        </span>
      </div>

      {matches.length === 0 ? (
        <EmptyState
          title="No candidates matched yet"
          description="Upload candidate resumes if you haven't already, then click 'Run Matching' to calculate transparent job-fit scores and evidence."
          action={
            <>
              <Link to="/resumes/upload" className="btn-secondary">
                Upload Resumes
              </Link>
              <button onClick={handleRunMatching} disabled={running} className="btn-primary">
                Run Matching
              </button>
            </>
          }
        />
      ) : (
        <div className="space-y-4">
          {matches.map((m, idx) => {
            const expanded = expandedId === m.id
            const checked = selectedForCompare.includes(m.candidate_id)
            return (
              <div key={m.id} className="card p-5 space-y-4">
                <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
                  <div className="flex items-start gap-3 min-w-0">
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleCompare(m.candidate_id)}
                      className="mt-1.5 h-4 w-4 rounded accent-violet-500"
                      title="Select for comparison"
                    />
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-xs font-semibold text-slate-400">#{idx + 1}</span>
                        <Link
                          to={`/candidates/${m.candidate_id}`}
                          className="text-base font-semibold text-slate-900 dark:text-white hover:text-blue-500"
                        >
                          {m.candidate_name || m.original_filename}
                        </Link>
                        <ScoreBadge score={m.overall_score} />
                        {m.is_demo && (
                          <span className="badge bg-violet-500/15 text-violet-500 border border-violet-500/30">Demo</span>
                        )}
                      </div>
                      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                        {m.original_filename} ·{' '}
                        {m.estimated_experience_years !== null ? `~${m.estimated_experience_years} yrs exp` : 'Exp unverified'} ·{' '}
                        Method: <code className="text-[11px]">{m.scoring_method}</code>
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <select
                      value={m.reviewer_status}
                      onChange={(e) => handleReviewChange(m.id, e.target.value)}
                      className="input-field py-1.5 px-2.5 text-xs w-auto"
                    >
                      <option value="pending_review">Pending Review</option>
                      <option value="reviewed">Reviewed</option>
                      <option value="shortlisted">Shortlisted</option>
                      <option value="hold">Hold</option>
                    </select>
                    <button
                      onClick={() => setExpandedId(expanded ? null : m.id)}
                      className="btn-secondary text-xs px-3 py-1.5"
                    >
                      {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                      {expanded ? 'Hide Details' : 'Explain Score'}
                    </button>
                  </div>
                </div>

                {/* Component bars */}
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 pt-1">
                  {[
                    ['Required', m.required_skill_score, 'bg-blue-500'],
                    ['Preferred', m.preferred_skill_score, 'bg-violet-500'],
                    ['Semantic', m.semantic_score, 'bg-cyan-500'],
                    ['Experience', m.experience_score, 'bg-emerald-500'],
                    ['Projects', m.project_score, 'bg-amber-500'],
                  ].map(([label, score, color]) => (
                    <div key={label as string}>
                      <div className="flex justify-between text-[11px] text-slate-500 dark:text-slate-400 mb-1">
                        <span>{label}</span>
                        <span className="font-medium text-slate-800 dark:text-slate-200">
                          {(score as number).toFixed(0)}
                        </span>
                      </div>
                      <div className="h-1.5 rounded-full bg-slate-200 dark:bg-navy-800 overflow-hidden">
                        <div
                          className={`h-full rounded-full ${color}`}
                          style={{ width: `${Math.min(100, Math.max(0, score as number))}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>

                {expanded && (
                  <div className="border-t border-slate-200 dark:border-slate-800 pt-4 space-y-4">
                    <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed">{m.explanation}</p>

                    <div className="grid gap-4 sm:grid-cols-2">
                      <div>
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-500 mb-2">
                          Matched Skills ({m.matched_required_skills.length + m.matched_preferred_skills.length})
                        </h4>
                        <div className="flex flex-wrap gap-1.5">
                          {[...m.matched_required_skills, ...m.matched_preferred_skills].map((s) => (
                            <span
                              key={s}
                              className="badge bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30"
                            >
                              {s}
                            </span>
                          ))}
                        </div>
                      </div>
                      <div>
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-amber-500 mb-2">
                          Missing or Unverified ({m.missing_required_skills.length + m.missing_preferred_skills.length})
                        </h4>
                        <div className="flex flex-wrap gap-1.5">
                          {[...m.missing_required_skills, ...m.missing_preferred_skills].map((s) => (
                            <span
                              key={s}
                              className="badge bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30"
                            >
                              {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>

                    {Object.keys(m.evidence).length > 0 && (
                      <div>
                        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                          Evidence Snippets from Resume
                        </h4>
                        <div className="grid gap-2 sm:grid-cols-2">
                          {Object.entries(m.evidence)
                            .slice(0, 8)
                            .map(([skill, info]) => (
                              <div
                                key={skill}
                                className="rounded-lg bg-slate-50 dark:bg-navy-950/80 border border-slate-200 dark:border-slate-800 p-2.5 text-xs"
                              >
                                <div className="flex items-center justify-between mb-1">
                                  <span className="font-semibold text-slate-800 dark:text-slate-200">{skill}</span>
                                  <span className="text-[10px] uppercase text-slate-400">
                                    {info.is_explicit ? info.match_type : 'inferred'}
                                  </span>
                                </div>
                                <p className="text-slate-500 dark:text-slate-400 line-clamp-2">{info.snippet}</p>
                              </div>
                            ))}
                        </div>
                      </div>
                    )}

                    <div className="flex flex-wrap gap-2 pt-1">
                      <Link to={`/candidates/${m.candidate_id}`} className="btn-secondary text-xs px-3 py-1.5">
                        Full Profile
                      </Link>
                      <Link
                        to={`/interviews?jobId=${job.id}&candidateId=${m.candidate_id}`}
                        className="btn-secondary text-xs px-3 py-1.5"
                      >
                        Generate Interview Questions
                      </Link>
                      <Link
                        to={`/analysis?resumeId=${m.resume_id}&jobId=${job.id}`}
                        className="btn-secondary text-xs px-3 py-1.5"
                      >
                        Resume Improvement Tips
                      </Link>
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
