import React, { useEffect, useState } from 'react'
import { useNavigate, useParams, Link } from 'react-router-dom'
import { Sparkles, ArrowLeft, Loader2 } from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import { LoadingState, SkillTagInput } from '../components/UI'
import { useApp } from '../hooks/AppContext'

export function JobFormPage() {
  const { id } = useParams()
  const isEdit = Boolean(id)
  const navigate = useNavigate()
  const { notify } = useApp()

  const [loading, setLoading] = useState(isEdit)
  const [saving, setSaving] = useState(false)
  const [extracting, setExtracting] = useState(false)

  const [title, setTitle] = useState('')
  const [company, setCompany] = useState('')
  const [location, setLocation] = useState('')
  const [description, setDescription] = useState('')
  const [requiredSkills, setRequiredSkills] = useState<string[]>([])
  const [preferredSkills, setPreferredSkills] = useState<string[]>([])
  const [minExp, setMinExp] = useState<string>('')
  const [responsibilitiesText, setResponsibilitiesText] = useState('')
  const [educationText, setEducationText] = useState('')

  useEffect(() => {
    if (!id) return
    hiresenseApi
      .getJob(Number(id))
      .then((job) => {
        setTitle(job.title)
        setCompany(job.company || '')
        setLocation(job.location || '')
        setDescription(job.description)
        setRequiredSkills(job.required_skills)
        setPreferredSkills(job.preferred_skills)
        setMinExp(job.min_experience_years !== null ? String(job.min_experience_years) : '')
        setResponsibilitiesText((job.responsibilities || []).join('\n'))
        setEducationText((job.education_requirements || []).join('\n'))
      })
      .catch((err) => notify(getErrorMessage(err), 'error'))
      .finally(() => setLoading(false))
  }, [id, notify])

  const handleAutoExtract = async () => {
    if (description.trim().length < 20) {
      notify('Enter at least 20 characters in the job description before extracting.', 'error')
      return
    }
    setExtracting(true)
    try {
      const res = await hiresenseApi.extractJob(description)
      setRequiredSkills(res.required_skills)
      setPreferredSkills(res.preferred_skills)
      if (res.min_experience_years !== null) setMinExp(String(res.min_experience_years))
      if (res.responsibilities.length) setResponsibilitiesText(res.responsibilities.join('\n'))
      if (res.education_requirements.length) setEducationText(res.education_requirements.join('\n'))
      notify(
        `Extracted ${res.required_skills.length} required and ${res.preferred_skills.length} preferred skill(s). Review before saving.`,
        'success'
      )
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setExtracting(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (title.trim().length < 2 || description.trim().length < 20) {
      notify('Please provide a valid title and job description (min 20 characters).', 'error')
      return
    }
    setSaving(true)
    const payload = {
      title: title.trim(),
      company: company.trim() || null,
      location: location.trim() || null,
      description: description.trim(),
      required_skills: requiredSkills,
      preferred_skills: preferredSkills,
      min_experience_years: minExp.trim() ? Number(minExp) : null,
      responsibilities: responsibilitiesText
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean),
      education_requirements: educationText
        .split('\n')
        .map((l) => l.trim())
        .filter(Boolean),
      auto_extract: true,
    }
    try {
      if (isEdit) {
        await hiresenseApi.updateJob(Number(id), payload)
        notify('Job updated successfully.', 'success')
        navigate(`/jobs/${id}/matches`)
      } else {
        const created = await hiresenseApi.createJob(payload)
        notify('Job created and requirements saved.', 'success')
        navigate(`/jobs/${created.id}/matches`)
      }
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <LoadingState message="Loading job details..." />

  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <Link to="/jobs" className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-blue-500">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Jobs
        </Link>
        <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          {isEdit ? 'Edit Job' : 'Create New Job'}
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Paste the job description to auto-extract potential requirements, then manually review or adjust them before matching.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="card p-6 space-y-5">
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="sm:col-span-1">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
              Job Title *
            </label>
            <input
              type="text"
              required
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Python AI Engineer"
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">Company</label>
            <input
              type="text"
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              placeholder="Optional"
              className="input-field"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">Location</label>
            <input
              type="text"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              placeholder="Remote / Hybrid"
              className="input-field"
            />
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label className="text-sm font-medium text-slate-700 dark:text-slate-300">Job Description *</label>
            <button
              type="button"
              onClick={handleAutoExtract}
              disabled={extracting}
              className="btn-secondary text-xs px-3 py-1"
            >
              {extracting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Sparkles className="h-3.5 w-3.5 text-violet-500" />}
              Auto-Extract Requirements
            </button>
          </div>
          <textarea
            rows={8}
            required
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Paste the full job description including Required Qualifications, Preferred / Nice to Have, Responsibilities, and Education..."
            className="input-field font-mono text-xs leading-relaxed"
          />
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          <SkillTagInput
            label="Required Skills"
            values={requiredSkills}
            onChange={setRequiredSkills}
            placeholder="e.g. Python, FastAPI"
          />
          <SkillTagInput
            label="Preferred Skills (Nice to Have)"
            values={preferredSkills}
            onChange={setPreferredSkills}
            placeholder="e.g. Docker, Kubernetes"
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
              Min. Experience (Years)
            </label>
            <input
              type="number"
              step="0.5"
              min="0"
              max="50"
              value={minExp}
              onChange={(e) => setMinExp(e.target.value)}
              placeholder="e.g. 2"
              className="input-field"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
              Education Requirements (one per line)
            </label>
            <textarea
              rows={2}
              value={educationText}
              onChange={(e) => setEducationText(e.target.value)}
              placeholder="Bachelor's degree in Computer Science or related field"
              className="input-field text-xs"
            />
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1.5">
            Key Responsibilities (one per line)
          </label>
          <textarea
            rows={4}
            value={responsibilitiesText}
            onChange={(e) => setResponsibilitiesText(e.target.value)}
            placeholder="Design and deploy REST APIs for ML inference..."
            className="input-field text-xs"
          />
        </div>

        <div className="flex justify-end gap-3 pt-2 border-t border-slate-200 dark:border-slate-800">
          <Link to="/jobs" className="btn-secondary">
            Cancel
          </Link>
          <button type="submit" disabled={saving} className="btn-primary">
            {saving && <Loader2 className="h-4 w-4 animate-spin" />}
            {isEdit ? 'Save Changes' : 'Create Job'}
          </button>
        </div>
      </form>
    </div>
  )
}
