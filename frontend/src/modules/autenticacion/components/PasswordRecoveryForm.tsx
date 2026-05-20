import React, { useState, useEffect } from 'react'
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
import { Mail, Shield, CheckCircle, AlertCircle, Key, Eye, EyeOff, RefreshCw, Calculator, ChevronDown, ChevronUp } from 'lucide-react'
import { authService } from '../services/authService'
import { PasswordStrengthIndicator } from './PasswordStrengthIndicator'
import { PasswordSuggestions } from './PasswordSuggestions'

// Esquemas de validación
const emailSchema = z.object({
  email: z.string()
    .min(1, 'El email es requerido')
    .email('Formato de email inválido'),
  captcha: z.string()
    .min(1, 'Debe resolver la operación matemática')
    .regex(/^\d+$/, 'Solo se permiten números'),
})

const verificationSchema = z.object({
  verificationCode: z.string()
    .min(6, 'El código debe tener 6 dígitos')
    .max(6, 'El código debe tener 6 dígitos')
    .regex(/^\d{6}$/, 'Solo se permiten números'),
})

const newPasswordSchema = z.object({
  newPassword: z.string()
    .min(8, 'La contraseña debe tener al menos 8 caracteres')
    .regex(/[A-Z]/, 'Debe contener al menos una mayúscula')
    .regex(/[a-z]/, 'Debe contener al menos una minúscula')
    .regex(/[0-9]/, 'Debe contener al menos un número')
    .regex(/[^A-Za-z0-9]/, 'Debe contener al menos un carácter especial (!@#$%...)'),
  confirmPassword: z.string()
}).refine((data) => data.newPassword === data.confirmPassword, {
  message: 'Las contraseñas no coinciden',
  path: ['confirmPassword'],
})

type EmailFormData = z.infer<typeof emailSchema>
type VerificationFormData = z.infer<typeof verificationSchema>
type NewPasswordFormData = z.infer<typeof newPasswordSchema>
type RecoveryStep = 'email' | 'verification' | 'newPassword' | 'success'

interface PasswordRecoveryFormProps {
  className?: string
}

export const PasswordRecoveryForm: React.FC<PasswordRecoveryFormProps> = ({ className }) => {
  const [currentStep, setCurrentStep] = useState<RecoveryStep>('email')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string>('')
  const [userEmail, setUserEmail] = useState<string>('')
  const [verificationCode, setVerificationCode] = useState<string>('')
  const [countdown, setCountdown] = useState<number>(0)
  const [showPassword, setShowPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [showSuggestions, setShowSuggestions] = useState(false)

  // Estado para el captcha matemático
  const [captcha, setCaptcha] = useState({ num1: 0, num2: 0, answer: 0 })

  // Generar nueva operación matemática
  const generateCaptcha = () => {
    const num1 = Math.floor(Math.random() * 20) + 1
    const num2 = Math.floor(Math.random() * 20) + 1
    const answer = num1 + num2
    setCaptcha({ num1, num2, answer })
  }

  // Inicializar captcha al cargar el componente
  useEffect(() => {
    generateCaptcha()
  }, [])

  // Formularios
  const emailForm = useForm<EmailFormData>({
    resolver: zodResolver(emailSchema),
    defaultValues: { email: '', captcha: '' }
  })

  const verificationForm = useForm<VerificationFormData>({
    resolver: zodResolver(verificationSchema),
    defaultValues: { verificationCode: '' }
  })

  const passwordForm = useForm<NewPasswordFormData>({
    resolver: zodResolver(newPasswordSchema),
    defaultValues: { newPassword: '', confirmPassword: '' }
  })

  // Observar nueva contraseña en tiempo real para el indicador de fortaleza
  const watchNewPassword = useWatch({ control: passwordForm.control, name: 'newPassword' }) ?? ''

  // Countdown para reenvío de código
  useEffect(() => {
    if (countdown > 0) {
      const timer = setTimeout(() => setCountdown(countdown - 1), 1000)
      return () => clearTimeout(timer)
    }
  }, [countdown])

  const onEmailSubmit = async (data: EmailFormData) => {
    setIsLoading(true)
    setError('')

    try {
      // Verificar captcha
      const userAnswer = parseInt(data.captcha)
      if (userAnswer !== captcha.answer) {
        throw new Error('La operación matemática es incorrecta')
      }

      const response = await authService.requestPasswordRecovery(data.email)
      
      if (response.success) {
        setUserEmail(data.email)
        setCurrentStep('verification')
        setCountdown(60)
      } else {
        throw new Error(response.message || 'Error al enviar el email')
      }
    } catch (err) {
      if (err instanceof Error && err.message === 'La operación matemática es incorrecta') {
        setError('La operación matemática es incorrecta. Intente nuevamente.')
        generateCaptcha()
        emailForm.setValue('captcha', '')
      } else {
        setError(err instanceof Error ? err.message : 'Error al enviar el correo de recuperación. Intente nuevamente.')
      }
    } finally {
      setIsLoading(false)
    }
  }

  const onVerificationSubmit = async (data: VerificationFormData) => {
    setIsLoading(true)
    setError('')

    try {
      const response = await authService.verifyRecoveryCode(userEmail, data.verificationCode)
      
      if (response.valid && response.token_id) {
        setVerificationCode(data.verificationCode)
        setCurrentStep('newPassword')
      } else {
        throw new Error(response.message || 'Código de verificación incorrecto')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Código de verificación incorrecto. Intente nuevamente.')
    } finally {
      setIsLoading(false)
    }
  }

  const onPasswordSubmit = async (formData: NewPasswordFormData) => {
    setIsLoading(true)
    setError('')

    try {
      const response = await authService.changePasswordWithToken(
        userEmail,
        verificationCode,
        formData.newPassword
      )
      
      if (response.success) {
        setCurrentStep('success')
      } else {
        throw new Error(response.message || 'Error al cambiar la contraseña')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al actualizar la contraseña. Intente nuevamente.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleResendCode = async () => {
    setIsLoading(true)
    setError('')

    try {
      const response = await authService.resendRecoveryCode(userEmail)
      
      if (response.success) {
        setCountdown(60)
      } else {
        throw new Error(response.message || 'Error al reenviar el código')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Error al reenviar el código.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleRetry = () => {
    setCurrentStep('email')
    setError('')
    setUserEmail('')
    setVerificationCode('')
    setCountdown(0)
    generateCaptcha()
    emailForm.reset()
    verificationForm.reset()
    passwordForm.reset()
  }

  return (
    <div className={`space-y-6 ${className}`}>
      {error && (
        <Alert className="border-red-200 dark:border-red-700/50 bg-red-50 dark:bg-red-900/20">
          <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />
          <AlertDescription className="text-red-700 dark:text-red-300">
            {error}
          </AlertDescription>
        </Alert>
      )}

      {/* PASO 1: Solicitar Email */}
      {currentStep === 'email' && (
        <Form {...emailForm}>
          <form onSubmit={emailForm.handleSubmit(onEmailSubmit)} className="space-y-4">
            <FormField
              control={emailForm.control}
              name="email"
              render={({ field }) => (
                <FormItem>
                  <FormLabel htmlFor="recovery-email" className="text-sm font-medium text-[var(--auth-text-secondary)]">Correo Electrónico</FormLabel>
                  <FormControl>
                    <div className="relative">
                      <Mail className="absolute left-3 top-3 h-4 w-4" style={{ color: 'var(--auth-text-muted)' }} />
                      <Input
                        id="recovery-email"
                        type="email"
                        placeholder="usuario@empresa.com"
                        className="pl-10 auth-input rounded-lg h-12"
                        {...field}
                      />
                    </div>
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Captcha matemático */}
            <FormField
              control={emailForm.control}
              name="captcha"
              render={({ field }) => (
                <FormItem>
                  <FormLabel htmlFor="captcha-answer" className="text-sm font-medium" style={{ color: 'var(--auth-text-secondary)' }}>Verificación de Seguridad</FormLabel>
                  <FormControl>
                    <div className="space-y-3">
                      {/* Operación matemática */}
                      <div className="p-4 rounded-lg bg-[var(--auth-bg-inset)] border border-[var(--auth-border-subtle)]">
                        <div className="flex items-center justify-center space-x-3 text-lg font-semibold text-[var(--auth-text-secondary)]">
                          <Calculator className="h-5 w-5 text-[var(--auth-accent)]" />
                          <span>{captcha.num1}</span>
                          <span className="text-[var(--auth-accent)]">+</span>
                          <span>{captcha.num2}</span>
                          <span className="text-[var(--auth-accent)]">=</span>
                          <span className="text-[var(--auth-text-muted)]">?</span>
                          <Button
                            type="button"
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              generateCaptcha()
                              emailForm.setValue('captcha', '')
                            }}
                            className="ml-2 p-1 h-6 w-6 text-[var(--auth-text-muted)]"
                            aria-label="Generar nueva operación"
                          >
                            <RefreshCw className="h-3 w-3" />
                          </Button>
                        </div>
                      </div>
                      
                      {/* Campo de respuesta */}
                      <div className="relative">
                        <Calculator className="absolute left-3 top-3 h-4 w-4" style={{ color: 'var(--auth-text-muted)' }} />
                        <Input
                          id="captcha-answer"
                          type="text"
                          placeholder="Ingrese el resultado"
                          className="pl-10 text-center auth-input rounded-lg h-12"
                          {...field}
                          onChange={(e) => {
                            const value = e.target.value.replace(/\D/g, '')
                            field.onChange(value)
                          }}
                        />
                      </div>
                    </div>
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <Button
              type="submit"
              variant="default"
              className="w-full h-12 text-base mt-6"
              disabled={isLoading}
            >
              {isLoading ? (
                <>
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2" />
                  Enviando código...
                </>
              ) : (
                'Enviar código de verificación'
              )}
            </Button>
          </form>
        </Form>
      )}

      {/* PASO 2: Verificar Código */}
      {currentStep === 'verification' && (
        <>
          <div className="text-center mb-6">
            <div className="w-16 h-16 rounded-full mx-auto mb-4 bg-[var(--auth-accent-soft)]">
              <div className="w-full h-full flex items-center justify-center">
                <Key className="h-8 w-8 text-[var(--auth-accent)]" />
              </div>
            </div>
            <p className="text-sm text-[var(--auth-text-secondary)]">
              Ingresa el código de 6 dígitos que enviamos a<br />
              <strong className="text-[var(--auth-text)]">{userEmail}</strong>
            </p>
          </div>

          <Form {...verificationForm}>
            <form onSubmit={verificationForm.handleSubmit(onVerificationSubmit)} className="space-y-4">
              <FormField
                control={verificationForm.control}
                name="verificationCode"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel htmlFor="verification-code" className="text-sm font-medium" style={{ color: 'var(--auth-text-secondary)' }}>Código de Verificación</FormLabel>
                    <FormControl>
                      <div className="relative">
                        <Key className="absolute left-3 top-3 h-4 w-4" style={{ color: 'var(--auth-text-muted)' }} />
                        <Input
                          id="verification-code"
                          type="text"
                          placeholder="123456"
                          maxLength={6}
                          className="pl-10 text-center text-lg tracking-widest auth-input rounded-lg h-12"
                          {...field}
                          onChange={(e) => {
                            const value = e.target.value.replace(/\D/g, '').slice(0, 6)
                            field.onChange(value)
                          }}
                        />
                      </div>
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <Button
                type="submit"
                variant="default"
                className="w-full h-12 text-base mt-6 text-white bg-[var(--auth-accent)]"
                disabled={isLoading}
              >
                {isLoading ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2" />
                    Verificando código...
                  </>
                ) : (
                  'Verificar código'
                )}
              </Button>
            </form>
          </Form>

          {/* Reenvío de código */}
          <div className="text-center mt-6">
            {countdown > 0 ? (
              <p className="text-sm text-[var(--auth-text-muted)]">
                Reenviar código en {countdown} segundos
              </p>
            ) : (
              <Button
                variant="ghost"
                onClick={handleResendCode}
                disabled={isLoading}
                className="text-sm p-0 text-[var(--auth-accent)]"
              >
                ¿No recibiste el código? Reenviar
              </Button>
            )}
          </div>

          <div className="text-center mt-4">
            <Button
              variant="ghost"
              onClick={handleRetry}
              className="text-sm p-0 text-[var(--auth-text-muted)]"
            >
              Cambiar correo electrónico
            </Button>
          </div>
        </>
      )}

      {/* PASO 3: Nueva Contraseña */}
      {currentStep === 'newPassword' && (
        <>
          <div className="text-center mb-6">
            <div className="w-16 h-16 bg-green-100 dark:bg-green-900/30 rounded-full mx-auto mb-4">
              <div className="w-full h-full flex items-center justify-center">
                <Shield className="h-8 w-8 text-green-600 dark:text-green-400" />
              </div>
            </div>
            <p className="text-sm text-[var(--auth-text-secondary)]">
              Crea una nueva contraseña segura para tu cuenta
            </p>
          </div>

          <Form {...passwordForm}>
            <form onSubmit={passwordForm.handleSubmit(onPasswordSubmit)} className="space-y-4">
              <FormField
                control={passwordForm.control}
                name="newPassword"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel htmlFor="new-password" className="text-sm font-medium" style={{ color: 'var(--auth-text-secondary)' }}>Nueva Contraseña</FormLabel>
                    <FormControl>
                      <div className="relative">
                        <Shield className="absolute left-3 top-3 h-4 w-4" style={{ color: 'var(--auth-text-muted)' }} />
                        <Input
                          id="new-password"
                          type={showPassword ? 'text' : 'password'}
                          placeholder="Mínimo 8 caracteres"
                          className="pl-10 pr-10 auth-input rounded-lg h-12"
                          {...field}
                        />
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          className="absolute right-0 top-0 h-full px-3 py-2 hover:bg-transparent"
                          onClick={() => setShowPassword(!showPassword)}
                          aria-label={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                        >
                          {showPassword ? (
                            <EyeOff className="h-4 w-4" style={{ color: 'var(--auth-text-muted)' }} />
                          ) : (
                            <Eye className="h-4 w-4" style={{ color: 'var(--auth-text-muted)' }} />
                          )}
                        </Button>
                      </div>
                    </FormControl>
                    {/* Indicador de fortaleza en tiempo real */}
                    <PasswordStrengthIndicator password={watchNewPassword} className="mt-2" />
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
                      passwordForm.setValue('newPassword', pwd, { shouldValidate: true })
                      passwordForm.setValue('confirmPassword', pwd, { shouldValidate: true })
                      // Revelar la contraseña para que el usuario la vea y la anote
                      setShowPassword(true)
                      setShowConfirmPassword(true)
                      // Copiar al portapapeles automáticamente
                      navigator.clipboard?.writeText(pwd).catch(() => {/* no bloquear si falla */})
                    }}
                  />
                )}
              </div>

              <FormField
                control={passwordForm.control}
                name="confirmPassword"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel htmlFor="confirm-password" className="text-sm font-medium" style={{ color: 'var(--auth-text-secondary)' }}>Confirmar Contraseña</FormLabel>
                    <FormControl>
                      <div className="relative">
                        <Shield className="absolute left-3 top-3 h-4 w-4" style={{ color: 'var(--auth-text-muted)' }} />
                        <Input
                          id="confirm-password"
                          type={showConfirmPassword ? 'text' : 'password'}
                          placeholder="Repite la contraseña"
                          className="pl-10 pr-10 auth-input rounded-lg h-12"
                          {...field}
                        />
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          className="absolute right-0 top-0 h-full px-3 py-2 hover:bg-transparent"
                          onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                          aria-label={showConfirmPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                        >
                          {showConfirmPassword ? (
                            <EyeOff className="h-4 w-4" style={{ color: 'var(--auth-text-muted)' }} />
                          ) : (
                            <Eye className="h-4 w-4" style={{ color: 'var(--auth-text-muted)' }} />
                          )}
                        </Button>
                      </div>
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <Button
                type="submit"
                variant="default"
                className="w-full h-12 text-base mt-6 text-white bg-[var(--auth-accent)]"
                disabled={isLoading}
              >
                {isLoading ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2" />
                    Actualizando contraseña...
                  </>
                ) : (
                  'Actualizar contraseña'
                )}
              </Button>
            </form>
          </Form>
        </>
      )}

      {/* PASO 4: Éxito */}
      {currentStep === 'success' && (
        <div className="text-center space-y-6">
          <div className="w-16 h-16 bg-green-100 dark:bg-green-900/30 rounded-full mx-auto mb-4">
            <div className="w-full h-full flex items-center justify-center">
              <CheckCircle className="h-8 w-8 text-green-600 dark:text-green-400" />
            </div>
          </div>
          
          <div>
            <h3 className="text-xl font-semibold mb-2 text-[var(--auth-text)]">
              ¡Contraseña Actualizada!
            </h3>
            <p className="text-sm text-[var(--auth-text-secondary)]">
              Tu contraseña ha sido cambiada exitosamente. Ahora puedes iniciar sesión con tu nueva contraseña.
            </p>
          </div>

          <div className="space-y-3 pt-4">
            <Button
              onClick={() => window.location.href = '/auth/login'}
              variant="default"
              className="w-full h-12 text-base text-white bg-[var(--auth-accent)]"
            >
              Ir al inicio de sesión
            </Button>

            <Button
              variant="ghost"
              onClick={handleRetry}
              className="w-full text-[var(--auth-text-secondary)]"
            >
              Cambiar otra contraseña
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}