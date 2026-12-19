import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search, UploadCloud, Trash2, Eye } from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { ResumeSummary } from '../types'
import { ConfirmDialog, EmptyState, ErrorState, LoadingState } from '../components/UI'
import { useApp } from '../hooks/AppContext'

export function CandidatesPage() {
  const { notify } = useApp()
  const [items, setItems] = useState<ResumeSummary[]>([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [deleteTarget, setDeleteTarget] = useState<ResumeSummary | null>(null)
  const [deleting, setDeleting] = useState(false)

  const load = async (q?: string) => {
    setLoading(true)
    setError(null)
    try {
      const res = await hiresenseApi.listResumes({ page_size: 100, search: q || undefined })
      setItems(res.items)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleDelete = async () => {
    if (!deleteTarget) return
    setDeleting(true)
    try {
      await hiresenseApi.deleteResume(deleteTarget.id)
      notify(`Deleted '${deleteTarget.original_filename}'.`, 'info')
      setDeleteTarget(null)
      await load(search)
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setDeleting(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">Candidates</h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Browse parsed resumes, extracted skills, and candidate profiles.
          </p>
        </div>
        <Link to="/resumes/upload" className="btn-primary">
          <UploadCloud className="h-4 w-4" /> Upload Resumes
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
            placeholder="Search by candidate name or filename..."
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
      ) : items.length === 0 ? (
        <EmptyState
          title="No candidate resumes yet"
          description="Upload PDF or DOCX resumes to automatically parse candidate profiles and extract technical skills."
          action={
            <Link to="/resumes/upload" className="btn-primary">
              Upload Resumes
            </Link>
          }
        />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 dark:bg-navy-950/60 border-b border-slate-200 dark:border-slate-800 text-xs uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-5 py-3 font-medium">Candidate</th>
                  <th className="px-5 py-3 font-medium">Top Skills</th>
                  <th className="px-5 py-3 font-medium">Experience</th>
                  <th className="px-5 py-3 font-medium">Status</th>
                  <th className="px-5 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {items.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/60 dark:hover:bg-navy-800/40 transition">
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-slate-900 dark:text-slate-100">
                          {r.candidate_name || 'Name unparsed'}
                        </span>
                        {r.is_demo && (
                          <span className="badge bg-violet-500/15 text-violet-500 border border-violet-500/30">
                            Demo
                          </span>
                        )}
                      </div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">
                        {r.original_filename} · {(r.file_size_bytes / 1024).toFixed(0)} KB
                      </div>
                    </td>
                    <td className="px-5 py-4">
                      <div className="flex flex-wrap gap-1">
                        {r.top_skills.slice(0, 4).map((s) => (
                          <span
                            key={s}
                            className="badge bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20"
                          >
                            {s}
                          </span>
                        ))}
                        {r.skill_count > 4 && (
                          <span className="badge bg-slate-100 text-slate-500 dark:bg-navy-800 dark:text-slate-400">
                            +{r.skill_count - 4}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-5 py-4 text-xs text-slate-600 dark:text-slate-300">
                      {r.estimated_experience_years !== null ? `~${r.estimated_experience_years} yrs` : '—'}
                    </td>
                    <td className="px-5 py-4">
                      <span
                        className={`badge ${
                          r.parse_status === 'parsed'
                            ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400'
                            : 'bg-amber-500/15 text-amber-600 dark:text-amber-400'
                        }`}
                      >
                        {r.parse_status}
                      </span>
                    </td>
                    <td className="px-5 py-4 text-right">
                      <div className="inline-flex items-center gap-2">
                        {r.candidate_id && (
                          <Link
                            to={`/candidates/${r.candidate_id}`}
                            className="btn-secondary text-xs px-2.5 py-1.5"
                          >
                            <Eye className="h-3.5 w-3.5" /> View
                          </Link>
                        )}
                        <button
                          onClick={() => setDeleteTarget(r)}
                          className="btn-secondary text-xs px-2.5 py-1.5 hover:text-rose-500 hover:border-rose-500/40"
                          aria-label="Delete resume"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete resume and candidate profile?"
        description={`This permanently removes '${deleteTarget?.original_filename}', the stored file, extracted skills, and related match results.`}
        loading={deleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  )
}
