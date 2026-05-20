import { Component } from 'react'
import type { ErrorInfo, ReactNode } from 'react'
import { logger } from '@/shared/lib/logger'

type Props = { children: ReactNode; fallback?: ReactNode }
type State = { hasError: boolean; error: Error | null }

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false, error: null }
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    logger.error('ErrorBoundary capturó un error:', error, info.componentStack)
  }

  render() {
    if (this.state.hasError) {
      return (
        this.props.fallback ?? (
          <div className="flex min-h-screen items-center justify-center bg-neutral-50 p-6">
            <div className="max-w-md text-center">
              <h1 className="mb-2 text-lg font-semibold text-neutral-900">
                Ocurrió un error inesperado
              </h1>
              <p className="mb-4 text-sm text-neutral-600">
                {this.state.error?.message ?? 'Error desconocido'}
              </p>
              <button
                className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
                onClick={() => this.setState({ hasError: false, error: null })}
              >
                Reintentar
              </button>
            </div>
          </div>
        )
      )
    }

    return this.props.children
  }
}
