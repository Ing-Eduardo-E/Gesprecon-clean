import { Component } from 'react'
import type { ErrorInfo, ReactNode } from 'react'
import { logger } from '@/shared/lib/logger'

type Props = { children: ReactNode }
type State = { hasError: boolean; message: string }

export class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error: unknown): State {
    const message =
      error instanceof Error ? error.message : 'Error inesperado en la aplicación'
    return { hasError: true, message }
  }

  componentDidCatch(error: unknown, info: ErrorInfo) {
    logger.error('ErrorBoundary capturó un error:', error, info.componentStack)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen flex-col items-center justify-center gap-4 p-8">
          <h1 className="text-xl font-semibold text-red-600">Algo salió mal</h1>
          <p className="max-w-md text-center text-sm text-neutral-500">{this.state.message}</p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-700"
          >
            Recargar aplicación
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
