import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Alert, AlertDescription } from '@/components/ui/alert'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Eye, EyeOff, Lock, ShieldAlert, CheckCircle2, AlertCircle, ChevronDown, ChevronUp, Sun, Moon } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import { useTheme } from '@/contexts/ThemeContext'
import { cn } from '@/lib/theme'
import { PasswordStrengthIndicator } from '../components/PasswordStrengthIndicator'
import { PasswordSuggestions } from '../components/PasswordSuggestions'
import { PasswordChangeError } from '../services/authService'
import logotipo from '@/img/logotipo.png'

// ─────────────────────────────────────────────────────────────────────────────
// Esquema de validación
// ─────────────────────────────────────────────────────────────────────────────
const schema = z
  .object({
    contrasena_actual: z.string().min(1, 'La contraseña temporal es requerida'),
    nueva_contrasena: z
      .string()
      .min(8, 'Mínimo 8 caracteres')
      .regex(/[A-Z]/, 'Debe contener al menos una mayúscula')
      .regex(/[0-9]/, 'Debe contener al menos un número')
      .regex(/[^A-Za-z0-9]/, 'Debe contener al menos un carácter especial (!@#$%...)' ),
    confirmar_contrasena: z.string().min(1, 'Confirma tu nueva contraseña'),
  })
  .refine((d) => d.nueva_contrasena === d.confirmar_contrasena, {
    message: 'Las contraseñas no coinciden',
    path: ['confirmar_contrasena'],
  })
  .refine((d) => d.contrasena_actual !== d.nueva_contrasena, {
    message: 'La nueva contraseña debe ser diferente a la temporal',
    path: ['nueva_contrasena'],
  })

type FormData = z.infer<typeof schema>

// ─────────────────────────────────────────────────────────────────────────────
// Componente
// ─────────────────────────────────────────────────────────────────────────────
export const CambiarContrasenaRequerida: React.FC = () => {
  const navigate = useNavigate()
  const { changePassword, refreshUser } = useAuth()
  const { resolvedTheme, toggleTheme } = useTheme()
  const isDark = resolvedTheme === 'dark'
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)
  const [showActual, setShowActual] = useState(false)
  const [showNueva, setShowNueva] = useState(false)
  const [showConfirmar, setShowConfirmar] = useState(false)
  const [showSuggestions, setShowSuggestions] = useState(false)

  const form = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      contrasena_actual: '',
      nueva_contrasena: '',
      confirmar_contrasena: '',
    },
  })

  // Observar el valor de nueva_contrasena para el indicador de fortaleza
  const watchNueva = useWatch({ control: form.control, name: 'nueva_contrasena' }) ?? ''

  const onSubmit = async (data: FormData) => {
    setIsLoading(true)
    setError(null)
    try {
      await changePassword({
        currentPassword: data.contrasena_actual,
        newPassword: data.nueva_contrasena,
      })
      setSuccess(true)
      // Actualizar estado del usuario (is_first_login → false) y redirigir
      await refreshUser()
      setTimeout(() => navigate('/dashboard', { replace: true }), 1500)
    } catch (err) {
      if (err instanceof PasswordChangeError) {
        // Mapear errores de campo desde el backend al formulario
        const fieldMap: Record<string, 'contrasena_actual' | 'nueva_contrasena' | 'confirmar_contrasena'> = {
          current_password: 'contrasena_actual',
          new_password: 'nueva_contrasena',
        }
        let hasFieldError = false
        for (const [backendField, formField] of Object.entries(fieldMap)) {
          const msgs = err.fieldErrors[backendField]
          if (msgs && msgs.length > 0) {
            form.setError(formField, { type: 'server', message: msgs.join(' ') })
            hasFieldError = true
          }
        }
        // Si no hay mapeo de campo específico, mostrar mensaje global
        if (!hasFieldError) {
          setError(err.message)
        }
      } else {
        setError(
          err instanceof Error
            ? err.message
            : 'Error al cambiar la contraseña. Verifica que la contraseña temporal sea correcta.'
        )
      }
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen auth-layout-bg flex flex-col items-center justify-center p-4">
      {/* Toggle de tema */}
      <div className="fixed top-4 right-4 z-50">
        <Button
          variant="ghost"
          size="sm"
          onClick={toggleTheme}
          className={cn(
            'h-9 w-9 p-0 rounded-lg transition-colors',
            isDark ? 'text-yellow-400' : 'text-[var(--auth-text-secondary)]'
          )}
          aria-label={isDark ? 'Cambiar a modo claro' : 'Cambiar a modo oscuro'}
        >
          {isDark ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
        </Button>
      </div>

      {/* Tarjeta central */}
      <div className="w-full max-w-md">
        {/* Logo + encabezado */}
        <div className="text-center mb-8">
          <div className="w-20 h-20 mx-auto mb-4 rounded-xl shadow-lg flex items-center justify-center bg-[linear-gradient(135deg,var(--auth-accent),var(--auth-accent-hover))]"
          >
            <img src={logotipo} alt="GESPRECON" className="w-16 h-16 object-contain" />
          </div>
          <h1 className="text-2xl font-bold text-[var(--auth-text)]">GESPRECON</h1>
          <p className="text-sm mt-1 text-[var(--auth-text-muted)]">
            Sistema de Gestión Presupuestal
          </p>
        </div>

        {/* Card principal */}
        <div className="auth-card rounded-2xl shadow-xl overflow-hidden">
          {/* Banner de advertencia */}
          <div className="bg-amber-50 dark:bg-amber-900/20 border-b border-amber-200 dark:border-amber-800/50 px-6 py-4 flex items-start gap-3">
            <ShieldAlert className="w-5 h-5 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-semibold text-amber-800 dark:text-amber-300">
                Cambio de contraseña obligatorio
              </p>
              <p className="text-xs text-amber-700 dark:text-amber-400 mt-0.5 leading-relaxed">
                Por seguridad, debes establecer una contraseña personal antes de continuar.
                Usa la contraseña temporal que recibiste en tu correo.
              </p>
            </div>
          </div>

          <div className="px-6 py-7">
            {/* Estado: éxito */}
            {success ? (
              <div className="text-center py-6 space-y-4">
                <div className="w-16 h-16 mx-auto bg-emerald-100 dark:bg-emerald-900/30 rounded-full flex items-center justify-center">
                  <CheckCircle2 className="w-8 h-8 text-emerald-600 dark:text-emerald-400" />
                </div>
                <div>
                  <p className="text-lg font-semibold text-[var(--auth-text)]">
                    ¡Contraseña actualizada!
                  </p>
                  <p className="text-sm mt-1 text-[var(--auth-text-muted)]">
                    Redirigiendo al sistema…
                  </p>
                </div>
              </div>
            ) : (
              <>
                <h2 className="text-lg font-semibold mb-1 text-[var(--auth-text)]">
                  Crea tu contraseña personal
                </h2>
                <p className="text-sm mb-6 text-[var(--auth-text-muted)]">
                  Elige una contraseña segura que solo tú conozcas.
                </p>

                {/* Error */}
                {error && (
                  <Alert className="mb-5 bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-700/50 text-red-700 dark:text-red-300">
                    <AlertCircle className="h-4 w-4" />
                    <AlertDescription>{error}</AlertDescription>
                  </Alert>
                )}

                <Form {...form}>
                  <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-5">
                    {/* Contraseña actual (temporal) */}
                    <FormField
                      control={form.control}
                      name="contrasena_actual"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className="text-sm font-medium text-[var(--auth-text-secondary)]">
                            Contraseña temporal
                          </FormLabel>
                          <FormControl>
                            <div className="relative">
                              <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 pointer-events-none text-[var(--auth-text-muted)]" />
                              <Input
                                type={showActual ? 'text' : 'password'}
                                placeholder="La que recibiste en el correo"
                                className="pl-9 pr-10 auth-input"
                                disabled={isLoading}
                                {...field}
                              />
                              <button
                                type="button"
                                tabIndex={-1}
                                className="absolute right-3 top-1/2 -translate-y-1/2 transition-colors text-[var(--auth-text-muted)]"
                                onClick={() => setShowActual(!showActual)}
                              >
                                {showActual ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                              </button>
                            </div>
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    {/* Nueva contraseña */}
                    <FormField
                      control={form.control}
                      name="nueva_contrasena"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className="text-sm font-medium text-[var(--auth-text-secondary)]">
                            Nueva contraseña
                          </FormLabel>
                          <FormControl>
                            <div className="relative">
                              <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 pointer-events-none text-[var(--auth-text-muted)]" />
                              <Input
                                type={showNueva ? 'text' : 'password'}
                                placeholder="Mínimo 8 caracteres, 1 mayúscula y 1 número"
                                className="pl-9 pr-10 auth-input"
                                disabled={isLoading}
                                {...field}
                              />
                              <button
                                type="button"
                                tabIndex={-1}
                                className="absolute right-3 top-1/2 -translate-y-1/2 transition-colors text-[var(--auth-text-muted)]"
                                onClick={() => setShowNueva(!showNueva)}
                              >
                                {showNueva ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                              </button>
                            </div>
                          </FormControl>
                          {/* Indicador de fortaleza */}
                          <PasswordStrengthIndicator password={watchNueva} className="mt-2" />
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    {/* Sugerencias de contraseñas seguras */}
                    <div>
                      <button
                        type="button"
                        className="flex items-center gap-1.5 text-xs transition-colors mb-2 text-[var(--auth-accent)]"
                        onClick={() => setShowSuggestions((v) => !v)}
                      >
                        {showSuggestions ? (
                          <ChevronUp className="w-3.5 h-3.5" />
                        ) : (
                          <ChevronDown className="w-3.5 h-3.5" />
                        )}
                        {showSuggestions ? 'Ocultar sugerencias' : '¿Necesitas ayuda? Ver contraseñas sugeridas'}
                      </button>
                      {showSuggestions && (
                        <PasswordSuggestions
                          onSelectPassword={(pwd) => {
                            form.setValue('nueva_contrasena', pwd, { shouldValidate: true })
                            form.setValue('confirmar_contrasena', pwd, { shouldValidate: true })
                            // Revelar la contraseña para que el usuario la vea y anote
                            setShowNueva(true)
                            setShowConfirmar(true)
                            // Copiar al portapapeles automáticamente
                            navigator.clipboard?.writeText(pwd).catch(() => {/* no bloquear si falla */})
                          }}
                        />
                      )}
                    </div>

                    {/* Confirmar nueva */}
                    <FormField
                      control={form.control}
                      name="confirmar_contrasena"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className="text-sm font-medium text-[var(--auth-text-secondary)]">
                            Confirmar nueva contraseña
                          </FormLabel>
                          <FormControl>
                            <div className="relative">
                              <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 pointer-events-none text-[var(--auth-text-muted)]" />
                              <Input
                                type={showConfirmar ? 'text' : 'password'}
                                placeholder="Repite la nueva contraseña"
                                className="pl-9 pr-10 auth-input"
                                disabled={isLoading}
                                {...field}
                              />
                              <button
                                type="button"
                                tabIndex={-1}
                                className="absolute right-3 top-1/2 -translate-y-1/2 transition-colors text-[var(--auth-text-muted)]"
                                onClick={() => setShowConfirmar(!showConfirmar)}
                              >
                                {showConfirmar ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                              </button>
                            </div>
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    {/* Botón de envío */}
                    <Button
                      type="submit"
                      disabled={isLoading}
                      className="w-full text-white font-semibold h-11 rounded-lg transition-colors mt-2 bg-[var(--auth-accent)]"
                    >
                      {isLoading ? (
                        <span className="flex items-center gap-2">
                          <span className="inline-block h-4 w-4 animate-spin rounded-full border-2 border-white border-r-transparent" />
                          Actualizando contraseña…
                        </span>
                      ) : (
                        'Establecer contraseña'
                      )}
                    </Button>
                  </form>
                </Form>
              </>
            )}
          </div>
        </div>

        {/* Pie */}
        <p className="text-center text-xs mt-6 text-[var(--auth-text-muted)] opacity-60">
          Sistema de Gestión Presupuestal y Contable — v2.0
        </p>
      </div>
    </div>
  )
}
