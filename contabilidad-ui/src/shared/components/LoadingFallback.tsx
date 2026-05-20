interface LoadingFallbackProps {
  text?: string
}

export function LoadingFallback({ text = 'Cargando...' }: LoadingFallbackProps) {
  return (
    <div className="flex min-h-[200px] items-center justify-center">
      <div className="flex flex-col items-center gap-3">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-neutral-200 border-t-primary-600" />
        <p className="text-sm text-neutral-500">{text}</p>
      </div>
    </div>
  )
}
