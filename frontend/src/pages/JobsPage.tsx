import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Plus, Search, Trash2, Edit, Play, BarChart2 } from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { Job } from '../types'
import { ConfirmDialog, EmptyState, ErrorState, LoadingState, ScoreBadge } from '../components/UI'
import { useApp } from '../hooks/AppContext'

export function JobsPage() {
  const { notify } = useApp()
  const navigate = useNavigate()
  const [jobs, setJobs] = useState<Job[]>([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<Job | null>(null)
  const [busyId, setBusyId] = useState<number | null>(null)

  const load = async (q?: string) => {
    setLoading(true)
    setError(null)
    try {
      const res = await hiresenseApi.listJobs({ page_size: 50, search: q || undefined })
      setJobs(res.items)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleRunMatching = async (jobId: number) => {
    setBusyId(jobId)
    try {
      const res = await hiresenseApi.runMatching(jobId)
      notify(`Matched ${res.length} candidate(s) against this role.`, 'success')
      navigate(`/jobs/${jobId}/matches`)
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setBusyId(null)
    }
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    setBusyId(deleteTarget.id)
    try {
      await hiresenseApi.deleteJob(deleteTarget.id)
      notify(`Deleted job '${deleteTarget.title}'.`, 'info')
      setDeleteTarget(null)
      await load(search)
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">Jobs &amp; Matching</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Create job descriptions, edit extracted skills, and rank candidates with explainable scoring.
          </p>
        </div>
        <Link to="/jobs/new" className="btn-primary">
          <Plus className="h-4 w-4" />
          Create Job
        </Link>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault()
          load(search)
        }}
        className="flex gap-2"
      >
        <div className="relative flex-1 max-w-md">
          <Search className="h-4 w-4 absolute left-3 top-2.5 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search jobs by title or keyword..."
            className="input-field pl-9"
          />
        </div>
        <button type="submit" className="btn-secondary">
          Search
        </button>
      </form>

      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={error} onRetry={() => load(search)} />
      ) : jobs.length === 0 ? (
        <EmptyState
          title="No jobs found"
          description="Create your first role description so HireSense AI can extract requirements and rank candidate resumes."
          action={
            <Link to="/jobs/new" className="btn-primary">
              + Create Job
            </Link>
          }
        />
      ) : (
        <div className="grid gap-4">
          {jobs.map((job) => (
            <div key={job.id} className="card p-5 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <Link
                    to={`/jobs/${job.id}/matches`}
                    className="text-base font-semibold text-slate-900 dark:text-white hover:text-blue-500 transition"
                  >
                    {job.title}
                  </Link>
                  {job.is_demo && (
                    <span className="badge bg-violet-500/15 text-violet-500 border border-violet-500/30">Demo</span>
                  )}
                  {job.avg_match_score !== null && <ScoreBadge score={job.avg_match_score} />}
                </div>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  {[job.company, job.location, job.min_experience_years ? `${job.min_experience_years}+ yrs` : null]
                    .filter(Boolean)
                    .join(' · ') || 'No metadata specified'}
                  {' · '}
                  {job.match_count} candidate(s) evaluated
                </p>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {job.required_skills.slice(0, 6).map((s) => (
                    <span
                      key={s}
                      className="badge bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20"
                    >
                      {s}
                    </span>
                  ))}
                  {job.preferred_skills.slice(0, 3).map((s) => (
                    <span
                      key={s}
                      className="badge bg-slate-100 text-slate-600 dark:bg-navy-800 dark:text-slate-300 border border-slate-200 dark:border-slate-700"
                    >
                      {s} (pref)
                    </span>
                  ))}
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 shrink-0">
                <button
                  onClick={() => handleRunMatching(job.id)}
                  disabled={busyId === job.id}
                  className="btn-primary text-xs px-3 py-1.5"
                >
                  <Play className="h-3.5 w-3.5" />
                  {busyId === job.id ? 'Matching...' : 'Run Match'}
                </button>
                <Link to={`/jobs/${job.id}/matches`} className="btn-secondary text-xs px-3 py-1.5">
                  <BarChart2 className="h-3.5 w-3.5" />
                  Results
                </Link>
                <Link to={`/jobs/${job.id}/edit`} className="btn-secondary text-xs px-2.5 py-1.5" aria-label="Edit job">
                  <Edit className="h-3.5 w-3.5" />
                </Link>
                <button
                  onClick={() => setDeleteTarget(job)}
                  className="btn-secondary text-xs px-2.5 py-1.5 hover:text-rose-500 hover:border-rose-500/40"
                  aria-label="Delete job"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete job?"
        description={`Deleting '${deleteTarget?.title}' will also remove its stored match results. Candidate resumes will remain intact.`}
        loading={busyId === deleteTarget?.id}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  )
}
