import React, { useEffect, useState } from 'react'
import { ShieldCheck, Cpu, KeyRound, Scale, Database } from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { AppSettings, HealthResponse } from '../types'
import { ErrorState, LoadingState } from '../components/UI'

export function SettingsPage() {
  const [settings, setSettings] = useState<AppSettings | null>(null)
  const [health, setHealth] = useState<HealthResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([hiresenseApi.settings(), hiresenseApi.health()])
      .then(([s, h]) => {
        setSettings(s)
        setHealth(h)
      })
      .catch((err) => setError(getErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingState message="Checking runtime configuration..." />
  if (error) return <ErrorState message={error} />
  if (!settings || !health) return null

  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">Settings &amp; System Info</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Inspect active AI backends, matching defaults, upload limits, and privacy guardrails.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="card p-5 space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
            <Cpu className="h-4 w-4 text-blue-500" /> Embedding &amp; Similarity Engine
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Active backend: <code className="text-slate-800 dark:text-slate-200">{settings.embedding_backend}</code>
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Configured model: <code>{settings.embedding_model}</code>
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Skill taxonomy entries: <strong>{settings.total_skills_in_taxonomy}</strong> canonical skills
          </p>
        </div>

        <div className="card p-5 space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
            <KeyRound className="h-4 w-4 text-violet-500" /> Optional LLM Provider
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Status:{' '}
            <span
              className={`badge ${
                settings.llm_configured
                  ? 'bg-emerald-500/15 text-emerald-500'
                  : 'bg-slate-200 text-slate-600 dark:bg-navy-800 dark:text-slate-300'
              }`}
            >
              {settings.llm_configured ? `Configured (${settings.llm_model})` : 'Not configured — template fallback'}
            </span>
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Set <code>LLM_API_KEY</code>, <code>LLM_BASE_URL</code>, and <code>LLM_MODEL</code> in <code>.env</code> to enable optional LLM reasoning.
          </p>
        </div>

        <div className="card p-5 space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
            <Scale className="h-4 w-4 text-emerald-500" /> Default Matching Weights
          </div>
          <ul className="space-y-1 text-xs text-slate-600 dark:text-slate-300">
            {Object.entries(settings.default_weights).map(([k, v]) => (
              <li key={k} className="flex justify-between">
                <span className="capitalize">{k.replace('_', ' ')}</span>
                <span className="font-semibold">{Math.round(v * 100)}%</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="card p-5 space-y-2">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
            <Database className="h-4 w-4 text-cyan-500" /> Storage &amp; Health
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            API status: <strong className="text-emerald-500">{health.status}</strong> · DB: <strong>{health.database}</strong>
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Max upload size: <strong>{settings.max_upload_size_mb} MB</strong> (PDF, DOCX)
          </p>
          <p className="text-xs text-slate-500 dark:text-slate-400">Environment: {settings.environment}</p>
        </div>
      </div>

      <div className="card p-5 border-emerald-500/20">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white mb-2">
          <ShieldCheck className="h-4 w-4 text-emerald-500" /> Workspace Scope &amp; Fairness Safeguards
        </div>
        <p className="text-xs leading-relaxed text-slate-600 dark:text-slate-300">{settings.workspace_notice}</p>
        <p className="mt-2 text-xs leading-relaxed text-slate-500 dark:text-slate-400">
          Personal contact details (email, phone, name, URLs) are stripped prior to semantic scoring, and protected attributes are never extracted or weighted. All scores are decision-support indicators requiring human review.
        </p>
      </div>
    </div>
  )
}
