import React, { useEffect, useState } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import { GitCompareArrows, Loader2 } from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { Candidate, CompareResponse, Job } from '../types'
import { EmptyState, LoadingState, ScoreBadge } from '../components/UI'
import { useApp } from '../hooks/AppContext'

export function ComparePage() {
  const [params] = useSearchParams()
  const { notify } = useApp()

  const [jobs, setJobs] = useState<Job[]>([])
  const [candidates, setCandidates] = useState<Candidate[]>([])
  const [jobId, setJobId] = useState<number | ''>(params.get('jobId') ? Number(params.get('jobId')) : '')
  const [selectedIds, setSelectedIds] = useState<number[]>(
    params.get('candidates')
      ? params
          .get('candidates')!
          .split(',')
          .map(Number)
          .filter((n) => !Number.isNaN(n))
          .slice(0, 3)
      : []
  )
  const [loadingInit, setLoadingInit] = useState(true)
  const [comparing, setComparing] = useState(false)
  const [comparison, setComparison] = useState<CompareResponse | null>(null)

  useEffect(() => {
    Promise.all([hiresenseApi.listJobs({ page_size: 50 }), hiresenseApi.listCandidates()])
      .then(([jRes, cRes]) => {
        setJobs(jRes.items)
        setCandidates(cRes)
        if (!jobId && jRes.items.length > 0) setJobId(jRes.items[0].id)
      })
      .catch((err) => notify(getErrorMessage(err), 'error'))
      .finally(() => setLoadingInit(false))
  }, [])

  const runCompare = async () => {
    if (!jobId || selectedIds.length === 0) {
      notify('Choose a job and at least 1 candidate (up to 3).', 'error')
      return
    }
    setComparing(true)
    try {
      const res = await hiresenseApi.compareCandidates(Number(jobId), selectedIds)
      setComparison(res)
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setComparing(false)
    }
  }

  useEffect(() => {
    if (!loadingInit && params.get('jobId') && selectedIds.length >= 2) {
      runCompare()
    }
  }, [loadingInit])

  const toggleCandidate = (id: number) => {
    setSelectedIds((prev) => {
      if (prev.includes(id)) return prev.filter((x) => x !== id)
      if (prev.length >= 3) {
        notify('You can compare up to 3 candidates at a time.', 'info')
        return prev
      }
      return [...prev, id]
    })
  }

  if (loadingInit) return <LoadingState />

  if (jobs.length === 0 || candidates.length === 0) {
    return (
      <EmptyState
        title="Need a job and candidates to compare"
        description="Create at least one job and upload candidate resumes first, or load synthetic demo data from the Dashboard."
        action={
          <Link to="/dashboard" className="btn-primary">
            Go to Dashboard
          </Link>
        }
      />
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">Candidate Comparison</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Select up to three candidates to compare job-fit components, matched skills, unverified skills, and evidence side by side.
        </p>
      </div>

      <div className="card p-5 space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">Target Job</label>
            <select
              value={jobId}
              onChange={(e) => setJobId(e.target.value ? Number(e.target.value) : '')}
              className="input-field"
            >
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title}
                </option>
              ))}
            </select>
          </div>
          <div className="flex items-end">
            <button onClick={runCompare} disabled={comparing || !selectedIds.length} className="btn-primary w-full sm:w-auto">
              {comparing ? <Loader2 className="h-4 w-4 animate-spin" /> : <GitCompareArrows className="h-4 w-4" />}
              Compare Selected ({selectedIds.length}/3)
            </button>
          </div>
        </div>

        <div>
          <p className="text-xs font-medium text-slate-500 mb-2">Choose up to 3 candidates:</p>
          <div className="flex flex-wrap gap-2">
            {candidates.map((c) => {
              const active = selectedIds.includes(c.id)
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => toggleCandidate(c.id)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                    active
                      ? 'border-blue-500 bg-blue-600/15 text-blue-600 dark:text-blue-400'
                      : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-slate-400 dark:border-slate-700 dark:bg-navy-800 dark:text-slate-300'
                  }`}
                >
                  {c.full_name || `Candidate #${c.id}`}
                </button>
              )
            })}
          </div>
        </div>
      </div>

      {comparison && (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 dark:bg-navy-950/70 border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="px-5 py-3.5 text-xs uppercase tracking-wider text-slate-500 w-44">Dimension</th>
                  {comparison.candidates.map((m) => (
                    <th key={m.candidate_id} className="px-5 py-3.5 min-w-[240px]">
                      <Link
                        to={`/candidates/${m.candidate_id}`}
                        className="text-sm font-semibold text-slate-900 dark:text-white hover:text-blue-500"
                      >
                        {m.candidate_name || m.original_filename}
                      </Link>
                      <div className="mt-1">
                        <ScoreBadge score={m.overall_score} />
                      </div>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800 align-top">
                <tr>
                  <td className="px-5 py-3 text-xs font-medium text-slate-500">Required Skills Score</td>
                  {comparison.candidates.map((m) => (
                    <td key={m.candidate_id} className="px-5 py-3 font-medium">
                      {m.required_skill_score.toFixed(1)}/100
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 text-xs font-medium text-slate-500">Preferred Skills Score</td>
                  {comparison.candidates.map((m) => (
                    <td key={m.candidate_id} className="px-5 py-3">
                      {m.preferred_skill_score.toFixed(1)}/100
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 text-xs font-medium text-slate-500">Semantic Similarity</td>
                  {comparison.candidates.map((m) => (
                    <td key={m.candidate_id} className="px-5 py-3">
                      {m.semantic_score.toFixed(1)}/100
                      <div className="text-[10px] text-slate-400">{m.scoring_method}</div>
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 text-xs font-medium text-slate-500">Experience</td>
                  {comparison.candidates.map((m) => (
                    <td key={m.candidate_id} className="px-5 py-3 text-xs">
                      <div className="font-semibold text-sm">{m.experience_score.toFixed(1)}/100</div>
                      <div className="text-slate-500">
                        {m.estimated_experience_years !== null ? `~${m.estimated_experience_years} yrs estimated` : 'Not verified'}
                      </div>
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 text-xs font-medium text-slate-500">Projects</td>
                  {comparison.candidates.map((m) => (
                    <td key={m.candidate_id} className="px-5 py-3 text-xs">
                      <div className="font-semibold text-sm">{m.project_score.toFixed(1)}/100</div>
                      <div className="text-slate-500">{m.projects_count} project(s) parsed</div>
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 text-xs font-medium text-slate-500">Matched Skills</td>
                  {comparison.candidates.map((m) => (
                    <td key={m.candidate_id} className="px-5 py-3">
                      <div className="flex flex-wrap gap-1">
                        {[...m.matched_required_skills, ...m.matched_preferred_skills].map((s) => (
                          <span key={s} className="badge bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                            {s}
                          </span>
                        ))}
                      </div>
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 text-xs font-medium text-slate-500">Missing / Unverified</td>
                  {comparison.candidates.map((m) => (
                    <td key={m.candidate_id} className="px-5 py-3">
                      <div className="flex flex-wrap gap-1">
                        {[...m.missing_required_skills, ...m.missing_preferred_skills].map((s) => (
                          <span key={s} className="badge bg-amber-500/15 text-amber-600 dark:text-amber-400">
                            {s}
                          </span>
                        ))}
                      </div>
                    </td>
                  ))}
                </tr>
                <tr>
                  <td className="px-5 py-3 text-xs font-medium text-slate-500">Evidence Highlights</td>
                  {comparison.candidates.map((m) => (
                    <td key={m.candidate_id} className="px-5 py-3 text-xs text-slate-500 dark:text-slate-400 space-y-1.5">
                      {Object.entries(m.evidence)
                        .slice(0, 3)
                        .map(([sk, ev]) => (
                          <div key={sk}>
                            <strong className="text-slate-700 dark:text-slate-200">{sk}:</strong> {ev.snippet}
                          </div>
                        ))}
                    </td>
                  ))}
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
