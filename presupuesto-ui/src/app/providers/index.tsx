import { Toaster } from 'sonner'
import type { ReactNode } from 'react'
import { QueryProvider } from './QueryProvider'
import { ErrorBoundary } from './ErrorBoundary'

export function Providers({ children }: { children: ReactNode }) {
  return (
    <ErrorBoundary>
      <QueryProvider>
        {children}
        <Toaster richColors closeButton position="top-right" />
      </QueryProvider>
    </ErrorBoundary>
  )
}
