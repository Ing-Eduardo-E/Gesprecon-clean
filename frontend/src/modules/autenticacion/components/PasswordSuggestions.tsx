import React, { useState, useCallback } from 'react'
import { RefreshCw, Copy, Check, Sparkles } from 'lucide-react'
import { cn } from '@/lib/utils'

// ─────────────────────────────────────────────────────────────────────────────
// Generador de contraseñas seguras
// ─────────────────────────────────────────────────────────────────────────────

const UPPERCASE = 'ABCDEFGHJKLMNPQRSTUVWXYZ'   // sin I y O (confusión visual)
const LOWERCASE = 'abcdefghjkmnpqrstuvwxyz'     // sin i, l, o
const NUMBERS   = '23456789'                     // sin 0 y 1 (confusión visual)
const SPECIAL   = '@#$%&*!?'

function generatePassword(): string {
  // Garantizar al menos uno de cada clase de carácter requerido
  const pool = UPPERCASE + LOWERCASE + NUMBERS + SPECIAL
  const mandatory = [
    UPPERCASE[Math.floor(Math.random() * UPPERCASE.length)],
    UPPERCASE[Math.floor(Math.random() * UPPERCASE.length)],
    NUMBERS[Math.floor(Math.random() * NUMBERS.length)],
    SPECIAL[Math.floor(Math.random() * SPECIAL.length)],
  ]

  const length = 10 + Math.floor(Math.random() * 3) // 10-12 chars
  const rest = Array.from({ length: length - mandatory.length }, () =>
    pool[Math.floor(Math.random() * pool.length)]
  )

  // Fisher-Yates shuffle
  const chars = [...mandatory, ...rest]
  for (let i = chars.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[chars[i], chars[j]] = [chars[j], chars[i]]
  }

  return chars.join('')
}

function generateSuggestions(): string[] {
  return Array.from({ length: 3 }, generatePassword)
}

// ─────────────────────────────────────────────────────────────────────────────
// Componente
// ─────────────────────────────────────────────────────────────────────────────

interface PasswordSuggestionsProps {
  onSelectPassword: (password: string) => void
  className?: string
}

export const PasswordSuggestions: React.FC<PasswordSuggestionsProps> = ({
  onSelectPassword,
  className,
}) => {
  const [suggestions, setSuggestions] = useState<string[]>(() => generateSuggestions())
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null)

  const regenerate = useCallback(() => {
    setSuggestions(generateSuggestions())
    setCopiedIndex(null)
  }, [])

  const handleSelect = useCallback(
    (password: string, index: number) => {
      onSelectPassword(password)
      setCopiedIndex(index)
      setTimeout(() => setCopiedIndex(null), 2000)
    },
    [onSelectPassword]
  )

  return (
    <div className={cn('rounded-xl border border-slate-200 dark:border-slate-700 overflow-hidden', className)}>
      {/* Encabezado */}
      <div className="flex items-center justify-between px-3.5 py-2.5 bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-700">
        <div className="flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-blue-500 dark:text-blue-400" />
          <span className="text-xs font-semibold text-slate-600 dark:text-slate-300">
            Sugerencias seguras
          </span>
        </div>
        <button
          type="button"
          onClick={regenerate}
          className="flex items-center gap-1 text-xs text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition-colors group"
        >
          <RefreshCw className="w-3 h-3 group-hover:rotate-180 transition-transform duration-300" />
          Generar nuevas
        </button>
      </div>

      {/* Lista de sugerencias */}
      <ul className="divide-y divide-slate-100 dark:divide-slate-700/60">
        {suggestions.map((pwd, i) => (
          <li key={`${pwd}-${i}`}>
            <button
              type="button"
              onClick={() => handleSelect(pwd, i)}
              className="w-full flex items-center justify-between px-3.5 py-2.5 hover:bg-blue-50 dark:hover:bg-blue-900/20 transition-colors group"
            >
              <code className="text-sm font-mono text-slate-700 dark:text-slate-200 tracking-wider">
                {pwd}
              </code>
              <span
                className={cn(
                  'flex items-center gap-1 text-xs font-medium shrink-0 ml-2 transition-all duration-200',
                  copiedIndex === i
                    ? 'text-emerald-600 dark:text-emerald-400'
                    : 'text-blue-500 dark:text-blue-400 opacity-0 group-hover:opacity-100'
                )}
              >
                {copiedIndex === i ? (
                  <>
                    <Check className="w-3.5 h-3.5" />
                    Usada
                  </>
                ) : (
                  <>
                    <Copy className="w-3.5 h-3.5" />
                    Usar
                  </>
                )}
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}
