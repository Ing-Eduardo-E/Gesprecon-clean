import React from 'react'
import { Check, X } from 'lucide-react'
import { cn } from '@/lib/utils'

// ─────────────────────────────────────────────────────────────────────────────
// Tipos y utilidades
// ─────────────────────────────────────────────────────────────────────────────

interface Requirement {
  label: string
  test: (p: string) => boolean
}

const REQUIREMENTS: Requirement[] = [
  { label: 'Mínimo 8 caracteres',        test: (p) => p.length >= 8 },
  { label: 'Al menos una mayúscula',      test: (p) => /[A-Z]/.test(p) },
  { label: 'Al menos un número',          test: (p) => /[0-9]/.test(p) },
  { label: 'Al menos un carácter especial', test: (p) => /[^A-Za-z0-9]/.test(p) },
]

type StrengthLevel = 0 | 1 | 2 | 3 | 4

const STRENGTH_CONFIG: Record<StrengthLevel, { label: string; color: string; barColor: string }> = {
  0: { label: '',            color: 'text-slate-400',              barColor: 'bg-slate-200 dark:bg-slate-700' },
  1: { label: 'Muy débil',   color: 'text-red-500 dark:text-red-400',    barColor: 'bg-red-500' },
  2: { label: 'Débil',       color: 'text-orange-500 dark:text-orange-400', barColor: 'bg-orange-500' },
  3: { label: 'Moderada',    color: 'text-yellow-500 dark:text-yellow-400', barColor: 'bg-yellow-500' },
  4: { label: 'Fuerte',      color: 'text-emerald-600 dark:text-emerald-400', barColor: 'bg-emerald-500' },
}

function getStrength(password: string): StrengthLevel {
  if (!password) return 0
  const passed = REQUIREMENTS.filter((r) => r.test(password)).length
  return passed as StrengthLevel
}

// ─────────────────────────────────────────────────────────────────────────────
// Componente
// ─────────────────────────────────────────────────────────────────────────────

interface PasswordStrengthIndicatorProps {
  password: string
  className?: string
}

export const PasswordStrengthIndicator: React.FC<PasswordStrengthIndicatorProps> = ({
  password,
  className,
}) => {
  const strength = getStrength(password)
  const config = STRENGTH_CONFIG[strength]

  if (!password) return null

  return (
    <div className={cn('space-y-2.5 pt-1', className)}>
      {/* Barra segmentada */}
      <div className="flex items-center gap-1.5">
        <div className="flex gap-1 flex-1">
          {[1, 2, 3, 4].map((segment) => (
            <div
              key={segment}
              className={cn(
                'h-1.5 flex-1 rounded-full transition-all duration-300',
                strength >= segment ? config.barColor : 'bg-slate-200 dark:bg-slate-700'
              )}
            />
          ))}
        </div>
        {strength > 0 && (
          <span className={cn('text-xs font-medium tabular-nums', config.color)}>
            {config.label}
          </span>
        )}
      </div>

      {/* Checklist de requisitos */}
      <ul className="space-y-1">
        {REQUIREMENTS.map((req) => {
          const met = req.test(password)
          return (
            <li
              key={req.label}
              className={cn(
                'flex items-center gap-1.5 text-xs transition-colors duration-200',
                met
                  ? 'text-emerald-600 dark:text-emerald-400'
                  : 'text-slate-400 dark:text-slate-500'
              )}
            >
              {met ? (
                <Check className="w-3.5 h-3.5 shrink-0" />
              ) : (
                <X className="w-3.5 h-3.5 shrink-0" />
              )}
              {req.label}
            </li>
          )
        })}
      </ul>
    </div>
  )
}
