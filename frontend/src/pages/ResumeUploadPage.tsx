import React, { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { UploadCloud, FileText, CheckCircle2, AlertTriangle, XCircle, Loader2 } from 'lucide-react'
import { getErrorMessage, hiresenseApi } from '../services/api'
import type { BulkUploadResult } from '../types'
import { useApp } from '../hooks/AppContext'

export function ResumeUploadPage() {
  const { notify } = useApp()
  const inputRef = useRef<HTMLInputElement>(null)
  const [selectedFiles, setSelectedFiles] = useState<File[]>([])
  const [dragging, setDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [result, setResult] = useState<BulkUploadResult | null>(null)

  const addFiles = (files: FileList | null) => {
    if (!files) return
    const next = Array.from(files).filter((f) => {
      const low = f.name.toLowerCase()
      return low.endsWith('.pdf') || low.endsWith('.docx')
    })
    if (next.length < files.length) {
      notify('Only PDF and DOCX files are accepted; unsupported files were ignored.', 'info')
    }
    setSelectedFiles((prev) => [...prev, ...next])
  }

  const handleUpload = async () => {
    if (!selectedFiles.length) return
    setUploading(true)
    setResult(null)
    try {
      const res = await hiresenseApi.bulkUploadResumes(selectedFiles)
      setResult(res)
      notify(`Processed ${res.total} file(s): ${res.uploaded} uploaded, ${res.duplicates} duplicate, ${res.failed} failed.`, res.failed ? 'info' : 'success')
      setSelectedFiles([])
    } catch (err) {
      notify(getErrorMessage(err), 'error')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="max-w-4xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">Upload Resumes</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Upload one or multiple PDF / DOCX resumes. Files are validated, deduplicated by SHA-256 hash,
          stored outside public web directories, and parsed deterministically.
        </p>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          addFiles(e.dataTransfer.files)
        }}
        onClick={() => inputRef.current?.click()}
        className={`card cursor-pointer border-2 border-dashed p-12 text-center transition ${
          dragging
            ? 'border-blue-500 bg-blue-500/10'
            : 'border-slate-300 hover:border-blue-500/60 dark:border-slate-700'
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx"
          multiple
          className="hidden"
          onChange={(e) => addFiles(e.target.files)}
        />
        <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-blue-600/10 text-blue-500">
          <UploadCloud className="h-6 w-6" />
        </div>
        <h3 className="text-base font-semibold text-slate-900 dark:text-white">
          Drop PDF or DOCX resumes here, or click to browse
        </h3>
        <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
          Supports bulk upload · Max 10 MB per file · Duplicate detection enabled
        </p>
      </div>

      {selectedFiles.length > 0 && (
        <div className="card p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
              Queued Files ({selectedFiles.length})
            </h2>
            <button onClick={() => setSelectedFiles([])} className="text-xs text-slate-500 hover:text-rose-500">
              Clear all
            </button>
          </div>
          <ul className="divide-y divide-slate-200 dark:divide-slate-800">
            {selectedFiles.map((f, idx) => (
              <li key={`${f.name}-${idx}`} className="flex items-center justify-between py-2.5 text-sm">
                <div className="flex items-center gap-2.5 min-w-0">
                  <FileText className="h-4 w-4 text-blue-500 shrink-0" />
                  <span className="truncate text-slate-800 dark:text-slate-200">{f.name}</span>
                  <span className="text-xs text-slate-400 shrink-0">{(f.size / 1024).toFixed(1)} KB</span>
                </div>
                <button
                  onClick={() => setSelectedFiles((prev) => prev.filter((_, i) => i !== idx))}
                  className="text-xs text-slate-400 hover:text-rose-400"
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
          <div className="flex justify-end">
            <button onClick={handleUpload} disabled={uploading} className="btn-primary">
              {uploading && <Loader2 className="h-4 w-4 animate-spin" />}
              {uploading ? 'Parsing Resumes...' : `Upload & Parse (${selectedFiles.length})`}
            </button>
          </div>
        </div>
      )}

      {result && (
        <div className="card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">Upload Summary</h2>
            <div className="flex gap-2 text-xs">
              <span className="badge bg-emerald-500/15 text-emerald-500">{result.uploaded} uploaded</span>
              <span className="badge bg-amber-500/15 text-amber-500">{result.duplicates} duplicate</span>
              <span className="badge bg-rose-500/15 text-rose-500">{result.failed} failed</span>
            </div>
          </div>
          <ul className="divide-y divide-slate-200 dark:divide-slate-800">
            {result.results.map((item, i) => (
              <li key={i} className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 py-3 text-sm">
                <div className="flex items-start gap-2.5">
                  {item.status === 'uploaded' && <CheckCircle2 className="h-4 w-4 text-emerald-500 mt-0.5 shrink-0" />}
                  {item.status === 'duplicate' && <AlertTriangle className="h-4 w-4 text-amber-500 mt-0.5 shrink-0" />}
                  {item.status === 'failed' && <XCircle className="h-4 w-4 text-rose-500 mt-0.5 shrink-0" />}
                  <div>
                    <div className="font-medium text-slate-900 dark:text-slate-100">
                      {item.filename}
                      {item.candidate_name && (
                        <span className="ml-2 text-xs font-normal text-slate-500">({item.candidate_name})</span>
                      )}
                    </div>
                    <div className="text-xs text-slate-500 dark:text-slate-400">{item.message}</div>
                  </div>
                </div>
                {item.candidate_id && (
                  <Link to={`/candidates/${item.candidate_id}`} className="btn-secondary text-xs px-3 py-1 shrink-0">
                    View Profile
                  </Link>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
