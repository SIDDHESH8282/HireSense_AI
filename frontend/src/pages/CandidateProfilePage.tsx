import React, { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Mail, Phone, FileSearch, MessageSquareText, Trash2, Award, GraduationCap, FolderGit2, Briefcase } from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { Candidate } from '../types'
import { ConfirmDialog, ErrorState, LoadingState } from '../components/UI'
import { useApp } from '../hooks/AppContext'

export function CandidateProfilePage() {
  const { id } = useParams()
  const candidateId = Number(id)
  const navigate = useNavigate()
  const { notify } = useApp()

  const [cand, setCand] = useState<Candidate | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    hiresenseApi
      .getCandidate(candidateId)
      .then(setCand)
      .catch((err) => setError(getErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [candidateId])

  const handleDelete = async () => {
    if (!cand) return
    setDeleting(true)
    try {
      await hiresenseApi.deleteResume(cand.resume_id)
      notify('Candidate resume deleted.', 'info')
      navigate('/candidates')
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setDeleting(false)
    }
  }

  if (loading) return <LoadingState message="Loading candidate profile..." />
  if (error) return <ErrorState message={error} />
  if (!cand) return null

  const explicitSkills = cand.skills.filter((s) => s.is_explicit)
  const inferredSkills = cand.skills.filter((s) => !s.is_explicit)

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
        <div>
          <Link to="/candidates" className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-blue-500">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Candidates
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
              {cand.full_name || 'Candidate (name unparsed)'}
            </h1>
            {cand.is_demo && (
              <span className="badge bg-violet-500/15 text-violet-500 border border-violet-500/30">Demo</span>
            )}
          </div>
          <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
            {cand.email && (
              <span className="inline-flex items-center gap-1">
                <Mail className="h-3.5 w-3.5" /> {cand.email}
              </span>
            )}
            {cand.phone && (
              <span className="inline-flex items-center gap-1">
                <Phone className="h-3.5 w-3.5" /> {cand.phone}
              </span>
            )}
            <span>
              {cand.estimated_experience_years !== null
                ? `~${cand.estimated_experience_years} yrs estimated experience`
                : 'Experience duration unverified'}
            </span>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link to={`/analysis?resumeId=${cand.resume_id}`} className="btn-secondary text-xs">
            <FileSearch className="h-3.5 w-3.5" /> Resume Suggestions
          </Link>
          <Link to={`/interviews?candidateId=${cand.id}`} className="btn-primary text-xs">
            <MessageSquareText className="h-3.5 w-3.5" /> Interview Questions
          </Link>
          <button
            onClick={() => setConfirmDelete(true)}
            className="btn-secondary text-xs hover:text-rose-500 hover:border-rose-500/40"
          >
            <Trash2 className="h-3.5 w-3.5" /> Delete
          </button>
        </div>
      </div>

      {cand.summary && (
        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white mb-2">Extracted Summary</h2>
          <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed">{cand.summary}</p>
        </div>
      )}

      {/* Skills */}
      <div className="card p-5 space-y-4">
        <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
          Extracted Technical Skills ({explicitSkills.length} explicit · {inferredSkills.length} inferred)
        </h2>
        <div className="flex flex-wrap gap-2">
          {explicitSkills.map((s) => (
            <span
              key={s.id}
              title={s.evidence || undefined}
              className="badge bg-blue-500/15 text-blue-600 dark:text-blue-300 border border-blue-500/30"
            >
              {s.skill_name}
              <span className="opacity-65 text-[10px]">· {s.match_type}</span>
            </span>
          ))}
        </div>
        {inferredSkills.length > 0 && (
          <div>
            <p className="text-xs text-slate-500 mb-2">Inferred from explicit technologies:</p>
            <div className="flex flex-wrap gap-1.5">
              {inferredSkills.map((s) => (
                <span
                  key={s.id}
                  title={s.evidence || undefined}
                  className="badge bg-slate-100 text-slate-600 dark:bg-navy-800 dark:text-slate-400 border border-slate-200 dark:border-slate-700"
                >
                  {s.skill_name} (inferred)
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Experience */}
        <div className="card p-5 space-y-4">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-2">
            <Briefcase className="h-4 w-4 text-blue-500" /> Work Experience ({cand.experience.length})
          </h2>
          {cand.experience.length === 0 ? (
            <p className="text-xs text-slate-500">No distinct experience entries parsed from document.</p>
          ) : (
            <div className="space-y-4">
              {cand.experience.map((exp, i) => (
                <div key={i} className="border-l-2 border-blue-500/40 pl-3.5">
                  <div className="text-sm font-medium text-slate-900 dark:text-slate-100">{exp.title}</div>
                  {exp.period && <div className="text-xs text-slate-400">{exp.period}</div>}
                  {exp.highlights?.length > 0 && (
                    <ul className="mt-1.5 list-disc list-inside space-y-1 text-xs text-slate-600 dark:text-slate-300">
                      {exp.highlights.map((h, hi) => (
                        <li key={hi}>{h}</li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Projects */}
        <div className="card p-5 space-y-4">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-2">
            <FolderGit2 className="h-4 w-4 text-violet-500" /> Projects ({cand.projects.length})
          </h2>
          {cand.projects.length === 0 ? (
            <p className="text-xs text-slate-500">No projects section parsed from document.</p>
          ) : (
            <div className="space-y-3">
              {cand.projects.map((p, i) => (
                <div key={i} className="rounded-lg bg-slate-50 dark:bg-navy-950/70 border border-slate-200 dark:border-slate-800 p-3">
                  <div className="text-sm font-medium text-slate-900 dark:text-slate-100">{p.name}</div>
                  {p.description && <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{p.description}</p>}
                  {p.technologies?.length > 0 && (
                    <div className="mt-2 flex flex-wrap gap-1">
                      {p.technologies.map((t) => (
                        <span key={t} className="badge bg-violet-500/10 text-violet-500 text-[10px]">
                          {t}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-2 mb-3">
            <GraduationCap className="h-4 w-4 text-emerald-500" /> Education
          </h2>
          {cand.education.length === 0 ? (
            <p className="text-xs text-slate-500">No education entries parsed.</p>
          ) : (
            <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300">
              {cand.education.map((e, i) => (
                <li key={i}>{e.degree_or_entry}</li>
              ))}
            </ul>
          )}
        </div>

        <div className="card p-5">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white flex items-center gap-2 mb-3">
            <Award className="h-4 w-4 text-amber-500" /> Certifications
          </h2>
          {cand.certifications.length === 0 ? (
            <p className="text-xs text-slate-500">No certifications parsed.</p>
          ) : (
            <ul className="list-disc list-inside space-y-1.5 text-sm text-slate-700 dark:text-slate-300">
              {cand.certifications.map((c, i) => (
                <li key={i}>{c}</li>
              ))}
            </ul>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={confirmDelete}
        title="Delete candidate resume?"
        description="This permanently removes the stored file and all parsed data for this candidate."
        loading={deleting}
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(false)}
      />
    </div>
  )
}
