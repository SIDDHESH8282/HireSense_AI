import React, { useEffect, useState } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import { FileSearch, Loader2, UploadCloud } from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { Job, ResumeAnalysisResponse, ResumeSummary } from '../types'
import { LoadingState, ScoreBadge } from '../components/UI'
import { useApp } from '../hooks/AppContext'

export function ResumeAnalysisPage() {
  const [params] = useSearchParams()
  const { notify } = useApp()

  const [resumes, setResumes] = useState<ResumeSummary[]>([])
  const [jobs, setJobs] = useState<Job[]>([])
  const [resumeId, setResumeId] = useState<number | ''>(params.get('resumeId') ? Number(params.get('resumeId')) : '')
  const [mode, setMode] = useState<'job' | 'paste'>(params.get('jobId') ? 'job' : 'job')
  const [jobId, setJobId] = useState<number | ''>(params.get('jobId') ? Number(params.get('jobId')) : '')
  const [pastedJd, setPastedJd] = useState('')
  const [useLlm, setUseLlm] = useState(false)
  const [llmConsent, setLlmConsent] = useState(false)
  const [llmConfigured, setLlmConfigured] = useState(false)
  const [loading, setLoading] = useState(true)
  const [analyzing, setAnalyzing] = useState(false)
  const [result, setResult] = useState<ResumeAnalysisResponse | null>(null)

  useEffect(() => {
    Promise.all([hiresenseApi.listResumes({ page_size: 100 }), hiresenseApi.listJobs({ page_size: 50 }), hiresenseApi.settings()])
      .then(([rRes, jRes, st]) => {
        setResumes(rRes.items)
        setJobs(jRes.items)
        setLlmConfigured(st.llm_configured)
        if (!resumeId && rRes.items.length > 0) setResumeId(rRes.items[0].id)
        if (!jobId && jRes.items.length > 0) setJobId(jRes.items[0].id)
      })
      .catch((err) => notify(getErrorMessage(err), 'error'))
      .finally(() => setLoading(false))
  }, [])

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!resumeId) {
      notify('Select or upload a resume first.', 'error')
      return
    }
    setAnalyzing(true)
    try {
      const payload =
        mode === 'job' && jobId
          ? { job_id: Number(jobId), use_llm: useLlm, llm_consent: llmConsent }
          : { job_description: pastedJd.trim() || undefined, use_llm: useLlm, llm_consent: llmConsent }
      const res = await hiresenseApi.analyzeResume(Number(resumeId), payload)
      setResult(res)
      notify('Resume analysis completed.', 'success')
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setAnalyzing(false)
    }
  }

  if (loading) return <LoadingState />

  return (
    <div className="max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Resume Improvement Assistant
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Compare a resume against a target job description to find skill gaps and receive editable improvement suggestions.
          Never invents experience, projects, or achievements.
        </p>
      </div>

      {resumes.length === 0 ? (
        <div className="card p-10 text-center">
          <p className="text-sm text-slate-500 dark:text-slate-400 mb-4">
            Upload a PDF or DOCX resume to start analyzing skill gaps and improvement recommendations.
          </p>
          <Link to="/resumes/upload" className="btn-primary">
            <UploadCloud className="h-4 w-4" /> Upload Resume
          </Link>
        </div>
      ) : (
        <form onSubmit={handleAnalyze} className="card p-6 space-y-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                Resume to Analyze
              </label>
              <select
                value={resumeId}
                onChange={(e) => setResumeId(Number(e.target.value))}
                className="input-field"
              >
                {resumes.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.candidate_name || r.original_filename} ({r.original_filename})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                Target Role Source
              </label>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setMode('job')}
                  className={`flex-1 py-2 text-xs rounded-lg border font-medium ${
                    mode === 'job'
                      ? 'border-blue-500 bg-blue-600/15 text-blue-600 dark:text-blue-400'
                      : 'border-slate-300 dark:border-slate-700 text-slate-500'
                  }`}
                >
                  Saved Job
                </button>
                <button
                  type="button"
                  onClick={() => setMode('paste')}
                  className={`flex-1 py-2 text-xs rounded-lg border font-medium ${
                    mode === 'paste'
                      ? 'border-blue-500 bg-blue-600/15 text-blue-600 dark:text-blue-400'
                      : 'border-slate-300 dark:border-slate-700 text-slate-500'
                  }`}
                >
                  Paste JD
                </button>
              </div>
            </div>
          </div>

          {mode === 'job' ? (
            <div>
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">Select Job</label>
              <select
                value={jobId}
                onChange={(e) => setJobId(e.target.value ? Number(e.target.value) : '')}
                className="input-field"
              >
                <option value="">— General resume review (no target job) —</option>
                {jobs.map((j) => (
                  <option key={j.id} value={j.id}>
                    {j.title}
                  </option>
                ))}
              </select>
            </div>
          ) : (
            <div>
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
                Paste Target Job Description
              </label>
              <textarea
                rows={5}
                value={pastedJd}
                onChange={(e) => setPastedJd(e.target.value)}
                placeholder="Paste the job description you are targeting..."
                className="input-field text-xs"
              />
            </div>
          )}

          {llmConfigured && (
            <div className="rounded-lg border border-slate-200 dark:border-slate-700 p-3 text-xs space-y-2">
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={useLlm} onChange={(e) => setUseLlm(e.target.checked)} />
                <span>Use configured optional LLM provider (otherwise deterministic templates are used)</span>
              </label>
              {useLlm && (
                <label className="flex items-center gap-2 text-amber-500 pl-5">
                  <input type="checkbox" checked={llmConsent} onChange={(e) => setLlmConsent(e.target.checked)} />
                  <span>I consent to sending compact extracted skill/section metadata (no contact info) to the configured LLM endpoint.</span>
                </label>
              )}
            </div>
          )}

          <div className="flex justify-end">
            <button type="submit" disabled={analyzing} className="btn-primary">
              {analyzing ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileSearch className="h-4 w-4" />}
              {analyzing ? 'Analyzing...' : 'Analyze Resume'}
            </button>
          </div>
        </form>
      )}

      {result && (
        <div className="space-y-5">
          <div className="card p-5 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2.5">
                <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
                  Analysis for {result.candidate_name || `Resume #${result.resume_id}`}
                </h2>
                {result.job_fit_score !== null && <ScoreBadge score={result.job_fit_score} />}
              </div>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Generation method: <code>{result.generation_method}</code>
                {result.scoring_method && <> · Matching: <code>{result.scoring_method}</code></>}
              </p>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="card p-5">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-emerald-500 mb-3">
                Matched / Detected Skills ({result.matched_skills.length})
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {result.matched_skills.length ? (
                  result.matched_skills.map((s) => (
                    <span key={s} className="badge bg-emerald-500/15 text-emerald-600 dark:text-emerald-400">
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-500">None detected.</span>
                )}
              </div>
            </div>
            <div className="card p-5">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-amber-500 mb-3">
                Missing / Unverified Skills ({result.missing_skills.length})
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {result.missing_skills.length ? (
                  result.missing_skills.map((s) => (
                    <span key={s} className="badge bg-amber-500/15 text-amber-600 dark:text-amber-400">
                      {s}
                    </span>
                  ))
                ) : (
                  <span className="text-xs text-slate-500">No missing target skills identified.</span>
                )}
              </div>
            </div>
          </div>

          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
              Editable Recommendations ({result.recommendations.length})
            </h3>
            {result.recommendations.map((rec, i) => (
              <div key={i} className="card p-5 space-y-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`badge uppercase text-[10px] ${
                      rec.priority === 'high'
                        ? 'bg-rose-500/15 text-rose-500'
                        : rec.priority === 'medium'
                        ? 'bg-amber-500/15 text-amber-500'
                        : 'bg-blue-500/15 text-blue-500'
                    }`}
                  >
                    {rec.priority}
                  </span>
                  <span className="text-xs text-slate-400">{rec.category}</span>
                  <h4 className="text-sm font-semibold text-slate-900 dark:text-white">{rec.title}</h4>
                </div>
                <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{rec.detail}</p>
                {rec.suggested_rewrite && (
                  <div className="rounded-lg bg-slate-50 dark:bg-navy-950 border border-slate-200 dark:border-slate-800 p-3 text-xs text-slate-600 dark:text-slate-300 font-mono">
                    {rec.suggested_rewrite}
                  </div>
                )}
              </div>
            ))}
          </div>

          <p className="text-xs text-slate-500 dark:text-slate-400 italic">{result.disclaimer}</p>
        </div>
      )}
    </div>
  )
}
