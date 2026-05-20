import type { ReactNode } from 'react'
import { QueryProvider } from './QueryProvider'
import { ErrorBoundary } from './ErrorBoundary'

type ProvidersProps = { children: ReactNode }

export function Providers({ children }: ProvidersProps) {
  return (
    <ErrorBoundary>
      <QueryProvider>{children}</QueryProvider>
    </ErrorBoundary>
  )
}
