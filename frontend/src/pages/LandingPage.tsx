import React from 'react'
import { Link } from 'react-router-dom'
import {
  BrainCircuit,
  ArrowRight,
  FileSearch,
  Scale,
  MessageSquareText,
  ShieldCheck,
  GitCompareArrows,
  BarChart3,
} from 'lucide-react'

const FEATURES = [
  {
    icon: FileSearch,
    title: 'PDF & DOCX Parsing',
    desc: 'Extract structured skills, experience, projects, and education with SHA-256 deduplication and strict validation.',
  },
  {
    icon: Scale,
    title: 'Explainable Job-Fit Scoring',
    desc: 'Transparent weighted scoring across required skills, preferred skills, semantic similarity, experience, and projects.',
  },
  {
    icon: GitCompareArrows,
    title: 'Side-by-Side Comparison',
    desc: 'Compare up to three candidates with evidence snippets, matched/unverified skills, and human review statuses.',
  },
  {
    icon: MessageSquareText,
    title: 'Interview Question Generator',
    desc: 'Generate tailored technical, project, and behavioural questions with clear LLM vs. deterministic template labeling.',
  },
  {
    icon: BarChart3,
    title: 'Real Database Analytics',
    desc: 'Every KPI and chart is aggregated live from stored jobs, resumes, and match evaluations — zero fake numbers.',
  },
  {
    icon: ShieldCheck,
    title: 'Fairness & Privacy Guardrails',
    desc: 'Contact details and protected attributes are excluded from matching. Built as a decision-support workspace.',
  },
]

export function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 dark:bg-navy-950 dark:text-slate-100">
      <header className="border-b border-slate-200 dark:border-slate-800/80">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600/15 text-blue-500 ring-1 ring-blue-500/30">
              <BrainCircuit className="h-5 w-5" />
            </div>
            <span className="text-base font-bold tracking-tight">HireSense AI</span>
          </div>
          <div className="flex items-center gap-3">
            <Link to="/analysis" className="btn-secondary text-xs px-3 py-1.5">
              Candidate Studio
            </Link>
            <Link to="/dashboard" className="btn-primary text-xs px-3.5 py-1.5">
              Open Dashboard
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-16 sm:py-24">
        <div className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-blue-500/30 bg-blue-500/10 px-3 py-1 text-xs font-medium text-blue-600 dark:text-blue-400">
            AI-Assisted Decision Support · Local-First MVP
          </div>
          <h1 className="mt-5 text-4xl font-bold tracking-tight sm:text-5xl text-slate-900 dark:text-white">
            Resume Intelligence &amp; Explainable Job Matching
          </h1>
          <p className="mt-5 text-lg leading-relaxed text-slate-600 dark:text-slate-400">
            HireSense AI helps recruiters evaluate PDF and DOCX resumes against structured job requirements using
            transparent NLP extraction, semantic embeddings with TF-IDF fallback, and evidence-backed scoring —
            while giving candidates actionable resume feedback and interview prep.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/dashboard" className="btn-primary px-5 py-2.5">
              Recruiter Dashboard
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/resumes/upload" className="btn-secondary px-5 py-2.5">
              Upload Resumes
            </Link>
            <Link to="/analysis" className="btn-secondary px-5 py-2.5">
              Analyze My Resume
            </Link>
          </div>
        </div>

        <section className="mt-20 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card p-6 transition hover:border-blue-500/40">
              <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg bg-blue-600/10 text-blue-500">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-400">{desc}</p>
            </div>
          ))}
        </section>

        <section className="mt-16 card p-6 sm:p-8 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-violet-500/20">
          <div>
            <h2 className="text-lg font-semibold text-slate-900 dark:text-white">
              Two workflows, one transparent pipeline
            </h2>
            <p className="mt-1 text-sm text-slate-600 dark:text-slate-400">
              Recruiters can create roles, bulk-upload resumes, rank matches, and export job reports.
              Candidates can check skill gaps, get edit suggestions, and practice targeted interview questions.
            </p>
          </div>
          <Link to="/dashboard" className="btn-primary shrink-0">
            Launch Workspace
          </Link>
        </section>
      </main>
    </div>
  )
}
