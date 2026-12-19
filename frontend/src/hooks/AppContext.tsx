import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react'

type ToastType = 'success' | 'error' | 'info'
interface Toast {
  id: number
  type: ToastType
  message: string
}

interface AppContextValue {
  darkMode: boolean
  toggleTheme: () => void
  notify: (message: string, type?: ToastType) => void
}

const AppContext = createContext<AppContextValue>({
  darkMode: true,
  toggleTheme: () => {},
  notify: () => {},
})

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [darkMode, setDarkMode] = useState(() => {
    const saved = localStorage.getItem('hiresense-theme')
    return saved ? saved === 'dark' : true
  })
  const [toasts, setToasts] = useState<Toast[]>([])

  useEffect(() => {
    const root = document.documentElement
    if (darkMode) root.classList.add('dark')
    else root.classList.remove('dark')
    localStorage.setItem('hiresense-theme', darkMode ? 'dark' : 'light')
  }, [darkMode])

  const toggleTheme = useCallback(() => setDarkMode((d) => !d), [])

  const notify = useCallback((message: string, type: ToastType = 'info') => {
    const id = Date.now() + Math.floor(Math.random() * 1000)
    setToasts((prev) => [...prev, { id, type, message }])
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id))
    }, 4500)
  }, [])

  return (
    <AppContext.Provider value={{ darkMode, toggleTheme, notify }}>
      {children}
      <div className="fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`pointer-events-auto flex items-start gap-2.5 rounded-lg border px-4 py-3 text-sm shadow-lg backdrop-blur ${
              t.type === 'success'
                ? 'border-emerald-500/40 bg-emerald-950/90 text-emerald-100'
                : t.type === 'error'
                ? 'border-rose-500/40 bg-rose-950/90 text-rose-100'
                : 'border-blue-500/40 bg-navy-900/95 text-slate-100'
            }`}
          >
            {t.type === 'success' && <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400 mt-0.5" />}
            {t.type === 'error' && <AlertCircle className="h-4 w-4 shrink-0 text-rose-400 mt-0.5" />}
            {t.type === 'info' && <Info className="h-4 w-4 shrink-0 text-blue-400 mt-0.5" />}
            <span className="flex-1 leading-snug">{t.message}</span>
            <button
              onClick={() => setToasts((prev) => prev.filter((x) => x.id !== t.id))}
              className="opacity-70 hover:opacity-100"
              aria-label="Dismiss notification"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        ))}
      </div>
    </AppContext.Provider>
  )
}

export function useApp() {
  return useContext(AppContext)
}
