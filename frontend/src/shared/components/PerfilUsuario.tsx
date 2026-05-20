/**
 * Componente de Perfil de Usuario - GESPRECON
 *
 * Muestra información completa del usuario:
 * - Datos personales
 * - Información de empresa y rol
 * - Módulos accesibles
 * - Cambio de contraseña
 *
 * Diseñado para ser embebido en dashboards
 */

import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import {
  User,
  Mail,
  Building2,
  Shield,
  Key,
  Eye,
  EyeOff,
  ChevronDown,
  ChevronUp,
  Check,
  AlertCircle,
  X,
  LayoutGrid,
  FileText,
  Users,
  Calculator,
  Briefcase,
  Wallet,
  DollarSign,
  Settings,
  Loader2
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { cn, gespreconTheme, formComponents } from '@/lib/theme'

// ============================================================================
// TIPOS Y ESQUEMAS
// ============================================================================

interface PerfilUsuarioProps {
  onClose?: () => void
  embedded?: boolean // Si es true, no muestra el fondo completo
}

const passwordSchema = z.object({
  currentPassword: z.string().min(1, 'La contraseña actual es requerida'),
  newPassword: z.string()
    .min(8, 'La nueva contraseña debe tener al menos 8 caracteres')
    .regex(/[A-Z]/, 'Debe contener al menos una mayúscula')
    .regex(/[a-z]/, 'Debe contener al menos una minúscula')
    .regex(/[0-9]/, 'Debe contener al menos un número'),
  confirmPassword: z.string().min(1, 'Confirma la nueva contraseña')
}).refine((data) => data.newPassword === data.confirmPassword, {
  message: 'Las contraseñas no coinciden',
  path: ['confirmPassword'],
})

type PasswordFormData = z.infer<typeof passwordSchema>

// ============================================================================
// MAPEO DE ICONOS POR MÓDULO
// ============================================================================

const MODULE_ICONS: Record<string, React.ElementType> = {
  presupuestal: Calculator,
  contabilidad: FileText,
  beneficiarios: Users,
  nomina: Briefcase,
  tesoreria: Wallet,
  facturacion: DollarSign,
  configuracion: Settings,
  default: LayoutGrid
}

const MODULE_COLORS: Record<string, string> = {
  presupuestal: 'bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300',
  contabilidad: 'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300',
  beneficiarios: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300',
  nomina: 'bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300',
  tesoreria: 'bg-teal-100 text-teal-700 dark:bg-teal-900/30 dark:text-teal-300',
  facturacion: 'bg-rose-100 text-rose-700 dark:bg-rose-900/30 dark:text-rose-300',
  configuracion: 'bg-slate-100 text-slate-700 dark:bg-slate-700/50 dark:text-slate-300',
  default: 'bg-gray-100 text-gray-700 dark:bg-gray-800/50 dark:text-gray-300'
}

// ============================================================================
// COMPONENTES AUXILIARES
// ============================================================================

interface InfoRowProps {
  icon: React.ElementType
  label: string
  value: string | React.ReactNode
}

const InfoRow: React.FC<InfoRowProps> = ({ icon: Icon, label, value }) => (
  <div className="flex items-start gap-3 py-2">
    <Icon className="h-5 w-5 text-slate-400 dark:text-slate-500 mt-0.5 flex-shrink-0" />
    <div className="flex-1 min-w-0">
      <p className="text-xs font-medium text-slate-500 dark:text-slate-400 uppercase tracking-wide">
        {label}
      </p>
      <div className="text-sm font-medium text-slate-900 dark:text-white mt-0.5">
        {value || <span className="text-slate-400 dark:text-slate-500 italic">No especificado</span>}
      </div>
    </div>
  </div>
)

interface ModuleBadgeProps {
  moduleName: string
}

const ModuleBadge: React.FC<ModuleBadgeProps> = ({ moduleName }) => {
  const normalizedName = moduleName.toLowerCase()
  const Icon = MODULE_ICONS[normalizedName] || MODULE_ICONS.default
  const colorClass = MODULE_COLORS[normalizedName] || MODULE_COLORS.default

  return (
    <div className={cn(
      'inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs font-medium',
      colorClass
    )}>
      <Icon className="h-3.5 w-3.5" />
      <span className="capitalize">{moduleName}</span>
    </div>
  )
}

// ============================================================================
// COMPONENTE PRINCIPAL
// ============================================================================

export const PerfilUsuario: React.FC<PerfilUsuarioProps> = ({
  onClose,
  embedded = false
}) => {
  const { user, changePassword, isLoading: authLoading } = useAuth()
  const navigate = useNavigate()

  // Estados locales
  const [showPasswordSection, setShowPasswordSection] = useState(false)
  const [showPassword, setShowPassword] = useState(false)
  const [showNewPassword, setShowNewPassword] = useState(false)
  const [showConfirmPassword, setShowConfirmPassword] = useState(false)
  const [passwordSuccess, setPasswordSuccess] = useState(false)
  const [passwordError, setPasswordError] = useState<string | null>(null)
  const [isChangingPassword, setIsChangingPassword] = useState(false)

  // Formulario de cambio de contraseña
  const form = useForm<PasswordFormData>({
    resolver: zodResolver(passwordSchema),
    defaultValues: {
      currentPassword: '',
      newPassword: '',
      confirmPassword: ''
    }
  })

  const handleClose = () => {
    if (onClose) {
      onClose()
    } else {
      navigate(-1)
    }
  }

  const onPasswordSubmit = async (data: PasswordFormData) => {
    setPasswordError(null)
    setPasswordSuccess(false)
    setIsChangingPassword(true)

    try {
      await changePassword({
        currentPassword: data.currentPassword,
        newPassword: data.newPassword
      })
      setPasswordSuccess(true)
      form.reset()
      // Cerrar sección después de 3 segundos
      setTimeout(() => {
        setShowPasswordSection(false)
        setPasswordSuccess(false)
      }, 3000)
    } catch (error) {
      const errorMessage = error instanceof Error
        ? error.message
        : 'Error al cambiar la contraseña. Verifica tu contraseña actual.'
      setPasswordError(errorMessage)
    } finally {
      setIsChangingPassword(false)
    }
  }

  // Extraer información del usuario
  const fullName = [user?.first_name, user?.last_name].filter(Boolean).join(' ')
  const roleName = user?.rol?.nombre || 'Sin rol asignado'
  const roleCode = user?.rol?.codigo
  const roleLevel = user?.rol?.nivel_jerarquico
  const isStaff = user?.is_staff
  const isActive = user?.is_active

  // Determinar módulos accesibles
  // SuperAdmin y Admin General tienen acceso a todos los módulos
  const isFullAccessRole = roleCode === 'SUPERADMIN' || roleCode === 'ADMIN_GENERAL'
  const ALL_MODULES = ['presupuestal', 'contabilidad', 'beneficiarios', 'nomina', 'tesoreria', 'facturacion', 'configuracion']
  const modules = isFullAccessRole
    ? ALL_MODULES
    : (user?.rol?.modulos || [])

  // Contenedor condicional
  const containerClass = embedded
    ? 'w-full'
    : 'min-h-screen bg-slate-50 dark:bg-slate-950 p-6 transition-colors'

  const innerContainerClass = embedded
    ? 'space-y-6'
    : 'max-w-4xl mx-auto space-y-6'

  return (
    <div className={containerClass}>
      <div className={innerContainerClass}>
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className={cn(gespreconTheme.text.title, 'text-2xl font-bold')}>
              Mi Perfil
            </h1>
            <p className={cn(gespreconTheme.text.muted, 'text-sm mt-1')}>
              Gestiona tu información personal y configuración de cuenta
            </p>
          </div>
          <Button
            variant="ghost"
            size="icon"
            onClick={handleClose}
            className="h-9 w-9 hover:bg-slate-100 dark:hover:bg-slate-800"
          >
            <X className="h-5 w-5" />
          </Button>
        </div>

        {/* Grid de tarjetas */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">

          {/* === INFORMACIÓN PERSONAL === */}
          <Card className={formComponents.container.card}>
            <CardHeader className="pb-3">
              <div className="flex items-center gap-2">
                <div className="p-2 rounded-lg bg-blue-100 dark:bg-blue-900/30">
                  <User className="h-5 w-5 text-blue-600 dark:text-blue-400" />
                </div>
                <div>
                  <CardTitle className={cn(gespreconTheme.text.title, 'text-lg')}>
                    Información Personal
                  </CardTitle>
                  <CardDescription className={gespreconTheme.text.muted}>
                    Datos de tu cuenta
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-1 pt-0">
              <InfoRow
                icon={User}
                label="Nombre Completo"
                value={fullName}
              />
              <InfoRow
                icon={Mail}
                label="Correo Electrónico"
                value={user?.email}
              />
              <div className="flex items-center gap-2 pt-2">
                <Badge
                  variant={isActive ? 'default' : 'secondary'}
                  className={isActive
                    ? 'bg-green-100 text-green-700 dark:bg-green-900/30 dark:text-green-300'
                    : 'bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-300'
                  }
                >
                  {isActive ? 'Cuenta Activa' : 'Cuenta Inactiva'}
                </Badge>
                {isStaff && (
                  <Badge className="bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300">
                    Administrador
                  </Badge>
                )}
              </div>
            </CardContent>
          </Card>

          {/* === EMPRESA Y ROL === */}
          <Card className={formComponents.container.card}>
            <CardHeader className="pb-3">
              <div className="flex items-center gap-2">
                <div className="p-2 rounded-lg bg-emerald-100 dark:bg-emerald-900/30">
                  <Building2 className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
                </div>
                <div>
                  <CardTitle className={cn(gespreconTheme.text.title, 'text-lg')}>
                    Empresa y Rol
                  </CardTitle>
                  <CardDescription className={gespreconTheme.text.muted}>
                    Tu organización y permisos
                  </CardDescription>
                </div>
              </div>
            </CardHeader>
            <CardContent className="space-y-1 pt-0">
              <InfoRow
                icon={Building2}
                label="Empresa"
                value={
                  <div>
                    <span>{user?.empresa?.nombre}</span>
                    {user?.empresa?.tipo && (
                      <Badge
                        variant="outline"
                        className="ml-2 text-xs"
                      >
                        {user.empresa.tipo}
                      </Badge>
                    )}
                  </div>
                }
              />
              <InfoRow
                icon={Shield}
                label="Rol"
                value={
                  <div className="flex items-center gap-2">
                    <span>{roleName}</span>
                    {roleLevel && (
                      <span className="text-xs text-slate-500 dark:text-slate-400">
                        (Nivel {roleLevel})
                      </span>
                    )}
                  </div>
                }
              />
              {user?.rol?.descripcion && (
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-2 pl-8">
                  {user.rol.descripcion}
                </p>
              )}
            </CardContent>
          </Card>
        </div>

        {/* === MÓDULOS ACCESIBLES === */}
        <Card className={formComponents.container.card}>
          <CardHeader className="pb-3">
            <div className="flex items-center gap-2">
              <div className="p-2 rounded-lg bg-amber-100 dark:bg-amber-900/30">
                <LayoutGrid className="h-5 w-5 text-amber-600 dark:text-amber-400" />
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <CardTitle className={cn(gespreconTheme.text.title, 'text-lg')}>
                    Módulos Accesibles
                  </CardTitle>
                  {isFullAccessRole && (
                    <Badge className="bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300 text-xs">
                      Acceso Completo
                    </Badge>
                  )}
                </div>
                <CardDescription className={gespreconTheme.text.muted}>
                  {isFullAccessRole
                    ? 'Como Administrador, tienes acceso a todos los módulos del sistema'
                    : 'Áreas del sistema a las que tienes acceso según tu rol'
                  }
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent className="pt-0">
            {modules.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {modules.map((module, index) => (
                  <ModuleBadge key={index} moduleName={module} />
                ))}
              </div>
            ) : (
              <div className="text-center py-6">
                <LayoutGrid className="h-12 w-12 text-slate-300 dark:text-slate-600 mx-auto mb-2" />
                <p className="text-sm text-slate-500 dark:text-slate-400">
                  No hay módulos asignados a tu rol
                </p>
                <p className="text-xs text-slate-400 dark:text-slate-500 mt-1">
                  Contacta al administrador para obtener acceso
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* === SEGURIDAD - CAMBIO DE CONTRASEÑA === */}
        <Card className={formComponents.container.card}>
          <Collapsible open={showPasswordSection} onOpenChange={setShowPasswordSection}>
            <CollapsibleTrigger asChild>
              <CardHeader className="cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors rounded-t-lg pb-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="p-2 rounded-lg bg-rose-100 dark:bg-rose-900/30">
                      <Key className="h-5 w-5 text-rose-600 dark:text-rose-400" />
                    </div>
                    <div>
                      <CardTitle className={cn(gespreconTheme.text.title, 'text-lg')}>
                        Seguridad
                      </CardTitle>
                      <CardDescription className={gespreconTheme.text.muted}>
                        Cambia tu contraseña de acceso
                      </CardDescription>
                    </div>
                  </div>
                  <Button variant="ghost" size="icon" className="h-8 w-8">
                    {showPasswordSection ? (
                      <ChevronUp className="h-4 w-4" />
                    ) : (
                      <ChevronDown className="h-4 w-4" />
                    )}
                  </Button>
                </div>
              </CardHeader>
            </CollapsibleTrigger>

            <CollapsibleContent>
              <CardContent className="pt-0">
                {/* Mensajes de estado */}
                {passwordSuccess && (
                  <Alert className="mb-4 border-green-200 bg-green-50 dark:border-green-800 dark:bg-green-950">
                    <Check className="h-4 w-4 text-green-600 dark:text-green-400" />
                    <AlertDescription className="text-green-700 dark:text-green-300">
                      ¡Contraseña actualizada exitosamente!
                    </AlertDescription>
                  </Alert>
                )}

                {passwordError && (
                  <Alert className="mb-4 border-red-200 bg-red-50 dark:border-red-800 dark:bg-red-950">
                    <AlertCircle className="h-4 w-4 text-red-600 dark:text-red-400" />
                    <AlertDescription className="text-red-700 dark:text-red-300">
                      {passwordError}
                    </AlertDescription>
                  </Alert>
                )}

                <Form {...form}>
                  <form onSubmit={form.handleSubmit(onPasswordSubmit)} className="space-y-4">
                    {/* Contraseña actual */}
                    <FormField
                      control={form.control}
                      name="currentPassword"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className={formComponents.label.default}>
                            Contraseña Actual
                          </FormLabel>
                          <FormControl>
                            <div className="relative">
                              <Input
                                type={showPassword ? 'text' : 'password'}
                                placeholder="••••••••"
                                className="pr-10"
                                {...field}
                              />
                              <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                className="absolute right-0 top-0 h-full px-3 hover:bg-transparent"
                                onClick={() => setShowPassword(!showPassword)}
                              >
                                {showPassword ? (
                                  <EyeOff className="h-4 w-4 text-slate-400" />
                                ) : (
                                  <Eye className="h-4 w-4 text-slate-400" />
                                )}
                              </Button>
                            </div>
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    {/* Nueva contraseña */}
                    <FormField
                      control={form.control}
                      name="newPassword"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className={formComponents.label.default}>
                            Nueva Contraseña
                          </FormLabel>
                          <FormControl>
                            <div className="relative">
                              <Input
                                type={showNewPassword ? 'text' : 'password'}
                                placeholder="••••••••"
                                className="pr-10"
                                {...field}
                              />
                              <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                className="absolute right-0 top-0 h-full px-3 hover:bg-transparent"
                                onClick={() => setShowNewPassword(!showNewPassword)}
                              >
                                {showNewPassword ? (
                                  <EyeOff className="h-4 w-4 text-slate-400" />
                                ) : (
                                  <Eye className="h-4 w-4 text-slate-400" />
                                )}
                              </Button>
                            </div>
                          </FormControl>
                          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                            Mínimo 8 caracteres, con mayúscula, minúscula y número
                          </p>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    {/* Confirmar contraseña */}
                    <FormField
                      control={form.control}
                      name="confirmPassword"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className={formComponents.label.default}>
                            Confirmar Nueva Contraseña
                          </FormLabel>
                          <FormControl>
                            <div className="relative">
                              <Input
                                type={showConfirmPassword ? 'text' : 'password'}
                                placeholder="••••••••"
                                className="pr-10"
                                {...field}
                              />
                              <Button
                                type="button"
                                variant="ghost"
                                size="sm"
                                className="absolute right-0 top-0 h-full px-3 hover:bg-transparent"
                                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                              >
                                {showConfirmPassword ? (
                                  <EyeOff className="h-4 w-4 text-slate-400" />
                                ) : (
                                  <Eye className="h-4 w-4 text-slate-400" />
                                )}
                              </Button>
                            </div>
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    {/* Botón de submit */}
                    <div className="flex justify-end pt-2">
                      <Button
                        type="submit"
                        disabled={isChangingPassword || authLoading}
                        className="min-w-[160px]"
                      >
                        {isChangingPassword ? (
                          <>
                            <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                            Cambiando...
                          </>
                        ) : (
                          <>
                            <Key className="h-4 w-4 mr-2" />
                            Cambiar Contraseña
                          </>
                        )}
                      </Button>
                    </div>
                  </form>
                </Form>
              </CardContent>
            </CollapsibleContent>
          </Collapsible>
        </Card>

        {/* Información adicional */}
        <div className="text-center text-xs text-slate-400 dark:text-slate-500 pb-4">
          <p>
            Si necesitas modificar tu información personal o permisos,
            contacta al administrador del sistema.
          </p>
        </div>
      </div>
    </div>
  )
}

export default PerfilUsuario
