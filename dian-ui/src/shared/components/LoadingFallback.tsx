import { cn } from '@/shared/lib/cn'

type LoadingFallbackProps = {
  text?: string
  className?: string
}

export function LoadingFallback({ text = 'Cargando...', className }: LoadingFallbackProps) {
  return (
    <div
      className={cn(
        'flex min-h-[200px] flex-col items-center justify-center gap-3',
        className,
      )}
    >
      <svg
        className="h-8 w-8 animate-spin text-primary-600"
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
        aria-hidden="true"
      >
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path
          className="opacity-75"
          fill="currentColor"
          d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
        />
      </svg>
      <span className="text-sm text-neutral-500">{text}</span>
    </div>
  )
}
