import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Briefcase,
  FileText,
  Users,
  TrendingUp,
  Database,
  Trash2,
  ArrowRight,
  UploadCloud,
} from 'lucide-react'
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { AnalyticsOverview } from '../types'
import { ConfirmDialog, EmptyState, ErrorState, LoadingState, ScoreBadge } from '../components/UI'
import { useApp } from '../hooks/AppContext'

export function DashboardPage() {
  const { notify } = useApp()
  const [data, setData] = useState<AnalyticsOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [seeding, setSeeding] = useState(false)
  const [confirmClearDemo, setConfirmClearDemo] = useState(false)

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await hiresenseApi.overview()
      setData(res)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleSeedDemo = async () => {
    setSeeding(true)
    try {
      const res = await hiresenseApi.seedDemo()
      notify(
        `Loaded synthetic demo data (${res.jobs_created} jobs, ${res.resumes_created} resumes, ${res.matches_created} matches).`,
        'success'
      )
      await load()
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setSeeding(false)
    }
  }

  const handleClearDemo = async () => {
    setSeeding(true)
    try {
      await hiresenseApi.clearDemo()
      notify('Synthetic demo data removed.', 'info')
      setConfirmClearDemo(false)
      await load()
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setSeeding(false)
    }
  }

  if (loading) return <LoadingState message="Loading live workspace metrics..." />
  if (error) return <ErrorState message={error} onRetry={load} />
  if (!data) return null

  const isEmpty = data.total_jobs === 0 && data.total_resumes === 0

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Recruiter Dashboard
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Live analytics computed directly from your persisted SQLite database.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {data.has_demo_data ? (
            <button onClick={() => setConfirmClearDemo(true)} className="btn-secondary text-xs">
              <Trash2 className="h-3.5 w-3.5" />
              Clear Demo Data
            </button>
          ) : (
            <button onClick={handleSeedDemo} disabled={seeding} className="btn-secondary text-xs">
              <Database className="h-3.5 w-3.5" />
              {seeding ? 'Loading Demo...' : 'Load Synthetic Demo Data'}
            </button>
          )}
          <Link to="/resumes/upload" className="btn-primary text-xs">
            <UploadCloud className="h-3.5 w-3.5" />
            Upload Resumes
          </Link>
        </div>
      </div>

      {data.has_demo_data && (
        <div className="rounded-lg border border-violet-500/30 bg-violet-500/10 px-4 py-2.5 text-xs text-violet-700 dark:text-violet-300">
          Workspace includes <strong>synthetic demo records</strong> processed through the real NLP and matching pipelines.
          You can remove them anytime using "Clear Demo Data".
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Total Jobs', value: data.total_jobs, icon: Briefcase, accent: 'text-blue-500 bg-blue-500/10' },
          { label: 'Total Resumes', value: data.total_resumes, icon: FileText, accent: 'text-violet-500 bg-violet-500/10' },
          { label: 'Analysed Pairs', value: data.total_analyzed, icon: Users, accent: 'text-cyan-500 bg-cyan-500/10' },
          {
            label: 'Avg Job-Fit Indicator',
            value: data.avg_match_score !== null ? `${data.avg_match_score}/100` : '—',
            icon: TrendingUp,
            accent: 'text-emerald-500 bg-emerald-500/10',
          },
        ].map(({ label, value, icon: Icon, accent }) => (
          <div key={label} className="card p-5 flex items-center justify-between">
            <div>
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</p>
              <p className="mt-1.5 text-2xl font-bold text-slate-900 dark:text-white">{value}</p>
            </div>
            <div className={`flex h-11 w-11 items-center justify-center rounded-xl ${accent}`}>
              <Icon className="h-5 w-5" />
            </div>
          </div>
        ))}
      </div>

      {isEmpty ? (
        <EmptyState
          title="No recruiting data yet"
          description="Create your first job and upload PDF/DOCX resumes to see real matching metrics, or load synthetic demo records to explore the complete workflow immediately."
          action={
            <>
              <Link to="/jobs/new" className="btn-primary">
                Create Job
              </Link>
              <button onClick={handleSeedDemo} disabled={seeding} className="btn-secondary">
                {seeding ? 'Generating...' : 'Load Synthetic Demo Data'}
              </button>
            </>
          }
        />
      ) : (
        <>
          {/* Charts */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card p-5 min-w-0">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-4">
                Job-Fit Score Distribution
              </h2>
              {data.total_analyzed === 0 ? (
                <p className="text-sm text-slate-500 dark:text-slate-400 py-14 text-center">
                  Run matching on a job to populate score distribution.
                </p>
              ) : (
                <div className="w-full h-64 min-w-0">
                  <ResponsiveContainer width="100%" height={256}>
                    <BarChart data={data.score_distribution}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis dataKey="range" tick={{ fontSize: 12, fill: '#94a3b8' }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          border: '1px solid #1e293b',
                          borderRadius: '8px',
                          color: '#f8fafc',
                        }}
                      />
                      <Bar dataKey="count" name="Candidates" fill="#3b82f6" radius={[6, 6, 0, 0]} isAnimationActive={false} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="card p-5 min-w-0">
              <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-4">
                Top Explicit Skills Across Resumes
              </h2>
              {data.top_skills.length === 0 ? (
                <p className="text-sm text-slate-500 dark:text-slate-400 py-14 text-center">
                  Upload resumes to view extracted skill distribution.
                </p>
              ) : (
                <div className="w-full h-64 min-w-0">
                  <ResponsiveContainer width="100%" height={256}>
                    <BarChart data={data.top_skills.slice(0, 8)} layout="vertical" margin={{ left: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#334155" opacity={0.25} />
                      <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12, fill: '#94a3b8' }} />
                      <YAxis type="category" dataKey="skill" width={100} tick={{ fontSize: 11, fill: '#94a3b8' }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#0f172a',
                          border: '1px solid #1e293b',
                          borderRadius: '8px',
                          color: '#f8fafc',
                        }}
                      />
                      <Bar dataKey="count" name="Resumes" fill="#7c3aed" radius={[0, 6, 6, 0]} isAnimationActive={false} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>

          {/* Recent Lists */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Recently Created Jobs</h2>
                <Link to="/jobs" className="text-xs font-medium text-blue-500 hover:underline flex items-center gap-1">
                  View all <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
              <div className="divide-y divide-slate-200 dark:divide-slate-800">
                {data.recent_jobs.length === 0 ? (
                  <p className="py-6 text-sm text-slate-500 text-center">No jobs yet.</p>
                ) : (
                  data.recent_jobs.map((job) => (
                    <Link
                      key={job.id}
                      to={`/jobs/${job.id}/matches`}
                      className="flex items-center justify-between py-3 hover:opacity-80 transition"
                    >
                      <div className="min-w-0">
                        <div className="text-sm font-medium text-slate-900 dark:text-slate-100 truncate">
                          {job.title}
                        </div>
                        <div className="text-xs text-slate-500 dark:text-slate-400">
                          {job.required_skills.length} required · {job.match_count} matched
                        </div>
                      </div>
                      {job.avg_match_score !== null ? (
                        <ScoreBadge score={job.avg_match_score} />
                      ) : (
                        <span className="text-xs text-slate-400">Unscored</span>
                      )}
                    </Link>
                  ))
                )}
              </div>
            </div>

            <div className="card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Recently Analysed Candidates</h2>
                <Link to="/candidates" className="text-xs font-medium text-blue-500 hover:underline flex items-center gap-1">
                  View all <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
              <div className="divide-y divide-slate-200 dark:divide-slate-800">
                {data.recent_matches.length === 0 ? (
                  <p className="py-6 text-sm text-slate-500 text-center">No match analyses run yet.</p>
                ) : (
                  data.recent_matches.map((m) => (
                    <Link
                      key={m.id}
                      to={`/candidates/${m.candidate_id}`}
                      className="flex items-center justify-between py-3 hover:opacity-80 transition"
                    >
                      <div className="min-w-0">
                        <div className="text-sm font-medium text-slate-900 dark:text-slate-100 truncate">
                          {m.candidate_name || m.original_filename}
                        </div>
                        <div className="text-xs text-slate-500 dark:text-slate-400">
                          {m.matched_required_skills.length} matched · {m.missing_required_skills.length} unverified
                        </div>
                      </div>
                      <ScoreBadge score={m.overall_score} />
                    </Link>
                  ))
                )}
              </div>
            </div>
          </div>
        </>
      )}

      <ConfirmDialog
        open={confirmClearDemo}
        title="Remove synthetic demo data?"
        description="This deletes only records flagged as synthetic demo data (demo jobs, demo resumes, and their match results). Your own uploaded files remain untouched."
        confirmLabel="Remove Demo Data"
        loading={seeding}
        onConfirm={handleClearDemo}
        onCancel={() => setConfirmClearDemo(false)}
      />
    </div>
  )
}
