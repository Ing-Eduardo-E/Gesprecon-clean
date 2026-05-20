import { cn } from '@/shared/lib/cn'

interface LoadingFallbackProps {
  text?: string
  className?: string
}

export function LoadingFallback({ text = 'Cargando...', className }: LoadingFallbackProps) {
  return (
    <div
      className={cn(
        'flex min-h-[200px] w-full flex-col items-center justify-center gap-3 p-8',
        className,
      )}
      role="status"
      aria-label={text}
    >
      <div className="h-8 w-8 animate-spin rounded-full border-4 border-neutral-200 border-t-primary-600" />
      <p className="text-sm text-neutral-500">{text}</p>
    </div>
  )
}
