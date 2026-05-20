/**
 * Página: Perfil de Usuario
 * Sistema GESPRECON - Frontend
 * 
 * Permite al usuario ver y editar su información personal y cambiar su contraseña
 */

import React, { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { 
  User, 
  Mail, 
  Building2, 
  Shield, 
  Calendar,
  Lock,
  CheckCircle2,
  AlertCircle,
  Loader2,
  ArrowLeft
} from 'lucide-react'
import { useAuth } from '@/modules/autenticacion/hooks/useAuth'
import { useDashboard } from '../hooks/useDashboard'
import { authService } from '@/modules/autenticacion/services/authService'
import { cn, gespreconTheme } from '@/lib/theme'
import axios from 'axios'
import { logger } from '@/utils/logger'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api'

export const PerfilUsuario: React.FC = () => {
  const { user, logout } = useAuth()
  const { setCurrentView } = useDashboard()
  
  // Estados para cambio de contraseña
  const [showPasswordForm, setShowPasswordForm] = useState(false)
  const [passwordData, setPasswordData] = useState({
    current_password: '',
    new_password: '',
    confirm_password: ''
  })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)
    setSuccess(false)

    // Validaciones
    if (!passwordData.current_password) {
      setError('La contraseña actual es requerida')
      return
    }

    if (!passwordData.new_password) {
      setError('La nueva contraseña es requerida')
      return
    }

    if (passwordData.new_password.length < 8) {
      setError('La nueva contraseña debe tener al menos 8 caracteres')
      return
    }

    if (passwordData.new_password !== passwordData.confirm_password) {
      setError('Las contraseñas no coinciden')
      return
    }

    if (passwordData.current_password === passwordData.new_password) {
      setError('La nueva contraseña debe ser diferente a la actual')
      return
    }

    try {
      setLoading(true)

      const token = authService.getToken()
      const response = await axios.post(
        `${API_BASE}/auth/usuarios/cambiar-password/`,
        {
          current_password: passwordData.current_password,
          new_password: passwordData.new_password
        },
        {
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`
          }
        }
      )

      if (import.meta.env.DEV) {
        // eslint-disable-next-line no-console
        logger.debug('Response:', response.data)
      }

      // Verificar si la respuesta indica éxito
      if (response.status === 200) {
        setSuccess(true)
        setLoading(false)
        
        // Mostrar mensaje de éxito
        alert('✅ Contraseña cambiada exitosamente.\n\n🔒 Por seguridad, tu sesión se cerrará automáticamente.\nDebes iniciar sesión nuevamente con tu nueva contraseña.')
        
        // Cerrar sesión automáticamente por seguridad
        setTimeout(() => {
          logout()
        }, 1000)
      }

    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    } catch (err: any) {
      logger.error('Error al cambiar contraseña:', err)
      if (err.response?.data?.errors) {
        const errors = err.response.data.errors
        if (errors.current_password) {
          setError(errors.current_password[0])
        } else if (errors.new_password) {
          setError(errors.new_password[0])
        } else {
          setError('Error al cambiar la contraseña')
        }
      } else {
        setError(err.response?.data?.error || 'Error al cambiar la contraseña')
      }
      setLoading(false)
    }
  }

  const resetPasswordForm = () => {
    setPasswordData({
      current_password: '',
      new_password: '',
      confirm_password: ''
    })
    setError(null)
    setSuccess(false)
    setShowPasswordForm(false)
  }

  if (!user) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader2 className="h-8 w-8 animate-spin text-primary" />
      </div>
    )
  }

  return (
    <div className="container max-w-4xl mx-auto py-6 space-y-6">
      {/* Botón de regreso */}
      <Button
        variant="ghost"
        onClick={() => setCurrentView('dashboard')}
        className="mb-4"
      >
        <ArrowLeft className="h-4 w-4 mr-2" />
        Volver al Dashboard
      </Button>

      {/* Header */}
      <div>
        <h1 className={cn(gespreconTheme.text.title, "text-3xl font-bold")}>
          Mi Perfil
        </h1>
        <p className={gespreconTheme.text.description}>
          Información personal y configuración de cuenta
        </p>
      </div>

      {/* Información Personal */}
      <Card className="gesprecon-card">
        <CardHeader>
          <CardTitle className={gespreconTheme.text.title}>
            Información Personal
          </CardTitle>
          <CardDescription className={gespreconTheme.text.description}>
            Datos de tu cuenta en GESPRECON
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Nombre completo */}
            <div className="space-y-2">
              <Label className={gespreconTheme.text.label}>
                <User className="inline h-4 w-4 mr-2" />
                Nombre Completo
              </Label>
              <Input
                value={`${user.first_name} ${user.last_name}`}
                disabled
                className="bg-muted"
              />
            </div>

            {/* Email */}
            <div className="space-y-2">
              <Label className={gespreconTheme.text.label}>
                <Mail className="inline h-4 w-4 mr-2" />
                Email
              </Label>
              <Input
                value={user.email}
                disabled
                className="bg-muted"
              />
            </div>

            {/* Empresa */}
            <div className="space-y-2">
              <Label className={gespreconTheme.text.label}>
                <Building2 className="inline h-4 w-4 mr-2" />
                Empresa
              </Label>
              <Input
                value={user.empresa?.nombre || 'No asignada'}
                disabled
                className="bg-muted"
              />
            </div>

            {/* Tipo de Empresa */}
            <div className="space-y-2">
              <Label className={gespreconTheme.text.label}>
                <Building2 className="inline h-4 w-4 mr-2" />
                Tipo de Empresa
              </Label>
              <Input
                value={user.empresa?.tipo === 'PUBLICA' ? 'Entidad Pública' : user.empresa?.tipo === 'EICE' ? 'EICE' : 'No especificado'}
                disabled
                className="bg-muted"
              />
            </div>

            {/* Rol */}
            <div className="space-y-2">
              <Label className={gespreconTheme.text.label}>
                <Shield className="inline h-4 w-4 mr-2" />
                Rol
              </Label>
              <div className="flex items-center gap-2">
                <Badge variant="outline" className="text-sm py-2 px-3">
                  {user.rol?.nombre || 'Sin rol'}
                </Badge>
                {user.is_staff && (
                  <Badge variant="default" className="text-sm py-2 px-3 bg-amber-500">
                    Staff
                  </Badge>
                )}
              </div>
            </div>

            {/* Estado de la cuenta */}
            <div className="space-y-2">
              <Label className={gespreconTheme.text.label}>
                <Calendar className="inline h-4 w-4 mr-2" />
                Estado de la cuenta
              </Label>
              <div className="flex items-center gap-2">
                <Badge 
                  variant={user.is_active ? "default" : "destructive"} 
                  className={cn("text-sm py-2 px-3", user.is_active ? "bg-green-600" : "")}
                >
                  {user.is_active ? 'Activa' : 'Inactiva'}
                </Badge>
              </div>
            </div>
          </div>

          <Alert className="bg-blue-50 border-blue-200 dark:bg-blue-950/20">
            <AlertCircle className="h-4 w-4 text-blue-600" />
            <AlertDescription className="text-blue-800 dark:text-blue-200">
              Si necesitas actualizar tu información personal, contacta al administrador de tu empresa.
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>

      {/* Seguridad - Cambiar Contraseña */}
      <Card className="gesprecon-card">
        <CardHeader>
          <CardTitle className={gespreconTheme.text.title}>
            Seguridad de la Cuenta
          </CardTitle>
          <CardDescription className={gespreconTheme.text.description}>
            Gestiona la seguridad de tu cuenta
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {!showPasswordForm ? (
            <div className="flex items-center justify-between p-4 border rounded-lg">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-primary/10 rounded-lg">
                  <Lock className="h-5 w-5 text-primary" />
                </div>
                <div>
                  <p className={cn(gespreconTheme.text.label, "font-medium")}>
                    Contraseña
                  </p>
                  <p className={gespreconTheme.text.muted}>
                    ••••••••••••
                  </p>
                </div>
              </div>
              <Button
                onClick={() => setShowPasswordForm(true)}
                variant="outline"
              >
                Cambiar Contraseña
              </Button>
            </div>
          ) : (
            <form onSubmit={handlePasswordChange} className="space-y-4">
              <Separator />
              
              <div className="space-y-4 p-4 border rounded-lg bg-muted/50">
                <h3 className={cn(gespreconTheme.text.label, "font-semibold")}>
                  Cambiar Contraseña
                </h3>

                {/* Contraseña actual */}
                <div className="space-y-2">
                  <Label htmlFor="current_password">
                    Contraseña Actual *
                  </Label>
                  <Input
                    id="current_password"
                    type="password"
                    value={passwordData.current_password}
                    onChange={(e) => setPasswordData({ ...passwordData, current_password: e.target.value })}
                    placeholder="Ingresa tu contraseña actual"
                    disabled={loading || success}
                  />
                </div>

                {/* Nueva contraseña */}
                <div className="space-y-2">
                  <Label htmlFor="new_password">
                    Nueva Contraseña *
                  </Label>
                  <Input
                    id="new_password"
                    type="password"
                    value={passwordData.new_password}
                    onChange={(e) => setPasswordData({ ...passwordData, new_password: e.target.value })}
                    placeholder="Mínimo 8 caracteres"
                    disabled={loading || success}
                  />
                </div>

                {/* Confirmar contraseña */}
                <div className="space-y-2">
                  <Label htmlFor="confirm_password">
                    Confirmar Nueva Contraseña *
                  </Label>
                  <Input
                    id="confirm_password"
                    type="password"
                    value={passwordData.confirm_password}
                    onChange={(e) => setPasswordData({ ...passwordData, confirm_password: e.target.value })}
                    placeholder="Repite la nueva contraseña"
                    disabled={loading || success}
                  />
                </div>

                {/* Mensajes de error/éxito */}
                {error && (
                  <Alert variant="destructive">
                    <AlertCircle className="h-4 w-4" />
                    <AlertDescription>{error}</AlertDescription>
                  </Alert>
                )}

                {success && (
                  <Alert className="bg-green-50 border-green-200 dark:bg-green-950/20">
                    <CheckCircle2 className="h-4 w-4 text-green-600" />
                    <AlertDescription className="text-green-800 dark:text-green-200">
                      ¡Contraseña cambiada exitosamente! Por seguridad, cierra sesión e inicia sesión nuevamente con tu nueva contraseña.
                    </AlertDescription>
                  </Alert>
                )}

                {/* Botones */}
                <div className="flex gap-2 pt-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={resetPasswordForm}
                    disabled={loading || success}
                  >
                    Cancelar
                  </Button>
                  <Button
                    type="submit"
                    disabled={loading || success}
                  >
                    {loading && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
                    {success ? 'Contraseña Cambiada' : 'Guardar Nueva Contraseña'}
                  </Button>
                </div>
              </div>

              <Alert>
                <AlertCircle className="h-4 w-4" />
                <AlertDescription className="text-sm">
                  <strong>Recomendaciones de seguridad:</strong>
                  <ul className="list-disc list-inside mt-2 space-y-1">
                    <li>Usa al menos 8 caracteres</li>
                    <li>Combina letras mayúsculas y minúsculas</li>
                    <li>Incluye números y símbolos</li>
                    <li>No uses información personal fácil de adivinar</li>
                  </ul>
                </AlertDescription>
              </Alert>
            </form>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
