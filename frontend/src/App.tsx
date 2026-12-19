import React from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AppProvider } from './hooks/AppContext'
import { AppLayout } from './layouts/AppLayout'
import { LandingPage } from './pages/LandingPage'
import { DashboardPage } from './pages/DashboardPage'
import { JobsPage } from './pages/JobsPage'
import { JobFormPage } from './pages/JobFormPage'
import { JobMatchesPage } from './pages/JobMatchesPage'
import { ResumeUploadPage } from './pages/ResumeUploadPage'
import { CandidatesPage } from './pages/CandidatesPage'
import { CandidateProfilePage } from './pages/CandidateProfilePage'
import { ComparePage } from './pages/ComparePage'
import { ResumeAnalysisPage } from './pages/ResumeAnalysisPage'
import { InterviewPrepPage } from './pages/InterviewPrepPage'
import { SettingsPage } from './pages/SettingsPage'

export default function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route element={<AppLayout />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/jobs" element={<JobsPage />} />
            <Route path="/jobs/new" element={<JobFormPage />} />
            <Route path="/jobs/:id/edit" element={<JobFormPage />} />
            <Route path="/jobs/:id/matches" element={<JobMatchesPage />} />
            <Route path="/resumes/upload" element={<ResumeUploadPage />} />
            <Route path="/candidates" element={<CandidatesPage />} />
            <Route path="/candidates/:id" element={<CandidateProfilePage />} />
            <Route path="/compare" element={<ComparePage />} />
            <Route path="/analysis" element={<ResumeAnalysisPage />} />
            <Route path="/interviews" element={<InterviewPrepPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AppProvider>
  )
}
