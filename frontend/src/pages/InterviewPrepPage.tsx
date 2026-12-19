import React, { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { MessageSquareText, Loader2, ChevronDown, ChevronUp } from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { Candidate, InterviewQuestionsResponse, Job } from '../types'
import { LoadingState } from '../components/UI'
import { useApp } from '../hooks/AppContext'

export function InterviewPrepPage() {
  const [params] = useSearchParams()
  const { notify } = useApp()

  const [jobs, setJobs] = useState<Job[]>([])
  const [candidates, setCandidates] = useState<Candidate[]>([])
  const [jobId, setJobId] = useState<number | ''>(params.get('jobId') ? Number(params.get('jobId')) : '')
  const [candidateId, setCandidateId] = useState<number | ''>(
    params.get('candidateId') ? Number(params.get('candidateId')) : ''
  )
  const [pastedJd, setPastedJd] = useState('')
  const [maxQ, setMaxQ] = useState(8)
  const [llmConfigured, setLlmConfigured] = useState(false)
  const [useLlm, setUseLlm] = useState(false)
  const [llmConsent, setLlmConsent] = useState(false)
  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [result, setResult] = useState<InterviewQuestionsResponse | null>(null)
  const [openIdx, setOpenIdx] = useState<number | null>(0)

  useEffect(() => {
    Promise.all([hiresenseApi.listJobs({ page_size: 50 }), hiresenseApi.listCandidates(), hiresenseApi.settings()])
      .then(([jRes, cRes, st]) => {
        setJobs(jRes.items)
        setCandidates(cRes)
        setLlmConfigured(st.llm_configured)
      })
      .catch((err) => notify(getErrorMessage(err), 'error'))
      .finally(() => setLoading(false))
  }, [])

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault()
    setGenerating(true)
    try {
      const res = await hiresenseApi.generateQuestions({
        job_id: jobId ? Number(jobId) : undefined,
        candidate_id: candidateId ? Number(candidateId) : undefined,
        job_description: !jobId && pastedJd.trim() ? pastedJd.trim() : undefined,
        max_questions: maxQ,
        use_llm: useLlm,
        llm_consent: llmConsent,
      })
      setResult(res)
      setOpenIdx(0)
      notify(`Generated ${res.questions.length} interview question(s).`, 'success')
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setGenerating(false)
    }
  }

  if (loading) return <LoadingState />

  return (
    <div className="max-w-5xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Interview Question Generator
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Generate structured technical, project, and behavioural questions tailored to a role and candidate profile.
          Uses your optional LLM when configured and consented, or clearly labeled deterministic templates.
        </p>
      </div>

      <form onSubmit={handleGenerate} className="card p-6 space-y-4">
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">Saved Job</label>
            <select
              value={jobId}
              onChange={(e) => setJobId(e.target.value ? Number(e.target.value) : '')}
              className="input-field"
            >
              <option value="">— None / Paste JD —</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">Candidate</label>
            <select
              value={candidateId}
              onChange={(e) => setCandidateId(e.target.value ? Number(e.target.value) : '')}
              className="input-field"
            >
              <option value="">— Generic for role —</option>
              {candidates.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.full_name || `Candidate #${c.id}`}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
              Number of Questions
            </label>
            <input
              type="number"
              min={3}
              max={15}
              value={maxQ}
              onChange={(e) => setMaxQ(Number(e.target.value))}
              className="input-field"
            />
          </div>
        </div>

        {!jobId && (
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
              Optional Target Job Description
            </label>
            <textarea
              rows={3}
              value={pastedJd}
              onChange={(e) => setPastedJd(e.target.value)}
              placeholder="Paste skills or a job description to tailor questions..."
              className="input-field text-xs"
            />
          </div>
        )}

        {llmConfigured && (
          <div className="rounded-lg border border-slate-200 dark:border-slate-700 p-3 text-xs space-y-2">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={useLlm} onChange={(e) => setUseLlm(e.target.checked)} />
              <span>Use configured LLM provider for question generation</span>
            </label>
            {useLlm && (
              <label className="flex items-center gap-2 text-amber-500 pl-5">
                <input type="checkbox" checked={llmConsent} onChange={(e) => setLlmConsent(e.target.checked)} />
                <span>I consent to transmitting extracted role/skill/project titles to the configured LLM endpoint.</span>
              </label>
            )}
          </div>
        )}

        <div className="flex justify-end">
          <button type="submit" disabled={generating} className="btn-primary">
            {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : <MessageSquareText className="h-4 w-4" />}
            {generating ? 'Generating...' : 'Generate Questions'}
          </button>
        </div>
      </form>

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500 dark:text-slate-400">
            <span>
              Method: <code className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-navy-800">{result.generation_method}</code>
            </span>
            <span>{result.disclaimer}</span>
          </div>

          <div className="space-y-3">
            {result.questions.map((q, i) => {
              const isOpen = openIdx === i
              return (
                <div key={i} className="card p-5">
                  <button
                    type="button"
                    onClick={() => setOpenIdx(isOpen ? null : i)}
                    className="w-full flex items-start justify-between gap-4 text-left"
                  >
                    <div>
                      <div className="flex flex-wrap items-center gap-2 mb-1.5">
                        <span className="badge bg-blue-500/15 text-blue-600 dark:text-blue-400">{q.category}</span>
                        <span className="badge bg-violet-500/15 text-violet-600 dark:text-violet-400">{q.topic}</span>
                        <span className="badge bg-slate-100 text-slate-600 dark:bg-navy-800 dark:text-slate-300">
                          {q.difficulty}
                        </span>
                      </div>
                      <h3 className="text-sm font-semibold text-slate-900 dark:text-white leading-snug">
                        {i + 1}. {q.question}
                      </h3>
                    </div>
                    {isOpen ? (
                      <ChevronUp className="h-4 w-4 shrink-0 text-slate-400 mt-1" />
                    ) : (
                      <ChevronDown className="h-4 w-4 shrink-0 text-slate-400 mt-1" />
                    )}
                  </button>

                  {isOpen && (
                    <div className="mt-4 pt-3 border-t border-slate-200 dark:border-slate-800 space-y-3 text-sm">
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        <strong className="text-slate-700 dark:text-slate-300">Why ask:</strong> {q.reason}
                      </p>
                      <div>
                        <p className="text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                          Suggested Answer Points
                        </p>
                        <ul className="list-disc list-inside space-y-1 text-xs text-slate-600 dark:text-slate-300">
                          {q.answer_points.map((pt, pi) => (
                            <li key={pi}>{pt}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
