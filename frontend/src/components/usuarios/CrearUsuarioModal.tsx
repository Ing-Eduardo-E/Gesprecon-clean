/**
 * Component: CrearUsuarioModal
 * Sistema GESPRECON - Frontend
 * 
 * Modal para crear nuevos usuarios y asignar permisos
 */

import React, { useState, useEffect } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Loader2, UserPlus, CheckCircle2, AlertCircle, Eye, EyeOff, Lock } from 'lucide-react'
import { Checkbox } from '@/components/ui/checkbox'
import { AsignadorPermisos } from './AsignadorPermisos'
import { usuariosService, rolesService, permisosUsuarioService } from '@/services/usuarios.service'
import type { Rol, CrearUsuarioDTO } from '@/types/usuario.types'
import type { PermisosMap } from '@/types/permisos.types'
import { logger } from '@/utils/logger'

// ============================================================================
// TYPES
// ============================================================================

interface CrearUsuarioModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess: () => void
}

// ============================================================================
// COMPONENT
// ============================================================================

export const CrearUsuarioModal: React.FC<CrearUsuarioModalProps> = ({
  open,
  onOpenChange,
  onSuccess
}) => {
  // Estados del formulario
  const [datosUsuario, setDatosUsuario] = useState<CrearUsuarioDTO>({
    email: '',
    first_name: '',
    last_name: '',
    telefono: '',
    rol: 0
  })
  const [generarPasswordAuto, setGenerarPasswordAuto] = useState(true)
  const [password, setPassword] = useState('')
  const [passwordConfirm, setPasswordConfirm] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [permisosSeleccionados, setPermisosSeleccionados] = useState<string[]>([])

  // Estados de datos
  const [roles, setRoles] = useState<Rol[]>([])
  const [permisosDisponibles, setPermisosDisponibles] = useState<PermisosMap | null>(null)
  const [rolSeleccionado, setRolSeleccionado] = useState<Rol | null>(null)

  // Estados UI
  const [loading, setLoading] = useState(false)
  const [loadingData, setLoadingData] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)
  const [tab, setTab] = useState('datos')

  // Cargar datos iniciales
  useEffect(() => {
    if (open) {
      cargarDatosIniciales()
    } else {
      resetearFormulario()
    }
  }, [open])

  const cargarDatosIniciales = async () => {
    try {
      setLoadingData(true)
      setError(null)

      const [rolesRes, permisosRes] = await Promise.all([
        rolesService.listarRoles(),
        permisosUsuarioService.listarPermisosDisponibles()
      ])

      if (rolesRes.success) {
        setRoles(rolesRes.data)
      }

      setPermisosDisponibles(permisosRes.permisos)
    } catch (err) {
      setError('Error al cargar datos iniciales')
      logger.error(err)
    } finally {
      setLoadingData(false)
    }
  }

  const resetearFormulario = () => {
    setDatosUsuario({
      email: '',
      first_name: '',
      last_name: '',
      telefono: '',
      rol: 0
    })
    setGenerarPasswordAuto(true)
    setPassword('')
    setPasswordConfirm('')
    setShowPassword(false)
    setPermisosSeleccionados([])
    setRolSeleccionado(null)
    setError(null)
    setSuccess(false)
    setTab('datos')
  }

  const handleRolChange = (rolId: string) => {
    const id = parseInt(rolId)
    const rol = roles.find(r => r.id === id)
    setDatosUsuario({ ...datosUsuario, rol: id })
    setRolSeleccionado(rol || null)
  }

  const esAdminGeneral = rolSeleccionado?.codigo === 'ADMIN_GENERAL'

  const validarDatos = (): string | null => {
    if (!datosUsuario.email.trim()) return 'El email es requerido'
    if (!datosUsuario.email.includes('@')) return 'Email inválido'
    if (!datosUsuario.first_name.trim()) return 'El nombre es requerido'
    if (!datosUsuario.last_name.trim()) return 'El apellido es requerido'
    if (!datosUsuario.rol) return 'Debes seleccionar un rol'
    if (!generarPasswordAuto) {
      if (!password.trim()) return 'La contraseña es requerida'
      if (password.length < 8) return 'La contraseña debe tener al menos 8 caracteres'
      if (password !== passwordConfirm) return 'Las contraseñas no coinciden'
    }
    if (!esAdminGeneral && permisosSeleccionados.length === 0) {
      return 'Debes asignar al menos un permiso al usuario'
    }
    return null
  }

  const handleSubmit = async () => {
    const errorValidacion = validarDatos()
    if (errorValidacion) {
      setError(errorValidacion)
      return
    }

    try {
      setLoading(true)
      setError(null)

      // Crear usuario
      const payload: CrearUsuarioDTO = {
        ...datosUsuario,
        generar_password_automatica: generarPasswordAuto,
        ...(generarPasswordAuto ? {} : { password, password_confirm: passwordConfirm }),
      }
      const respuestaCrear = await usuariosService.crearUsuario(payload)

      if (!respuestaCrear.success) {
        throw new Error(respuestaCrear.message)
      }

      const usuarioId = respuestaCrear.data.id

      // Asignar permisos si no es Admin General
      if (!esAdminGeneral && permisosSeleccionados.length > 0) {
        await permisosUsuarioService.asignarPermisos(usuarioId, {
          permisos: permisosSeleccionados
        })
      }

      setSuccess(true)
      
      // Llamar a onSuccess inmediatamente para recargar la lista
      onSuccess()
      
      // Cerrar modal después de 2 segundos para que el usuario vea el mensaje de éxito
      setTimeout(() => {
        onOpenChange(false)
      }, 2000)

    } catch (err: unknown) {
      const error = err as { response?: { data?: { message?: string } }; message?: string }
      setError(error.response?.data?.message || error.message || 'Error al crear usuario')
    } finally {
      setLoading(false)
    }
  }

  const puedeAvanzar = () => {
    return datosUsuario.email && datosUsuario.first_name && datosUsuario.last_name && datosUsuario.rol
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <UserPlus className="h-5 w-5" />
            Crear Nuevo Usuario
          </DialogTitle>
          <DialogDescription>
            Completa los datos del usuario y asigna los permisos correspondientes
          </DialogDescription>
        </DialogHeader>

        {loadingData ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
          </div>
        ) : (
          <>
            <Tabs value={tab} onValueChange={setTab} className="w-full">
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="datos">Datos del Usuario</TabsTrigger>
                <TabsTrigger value="permisos" disabled={!puedeAvanzar()}>
                  Permisos
                </TabsTrigger>
              </TabsList>

              {/* TAB: Datos del Usuario */}
              <TabsContent value="datos" className="space-y-4 mt-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="email">Email *</Label>
                    <Input
                      id="email"
                      type="email"
                      placeholder="usuario@empresa.com"
                      value={datosUsuario.email}
                      onChange={(e) => setDatosUsuario({ ...datosUsuario, email: e.target.value })}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="telefono">Teléfono</Label>
                    <Input
                      id="telefono"
                      type="tel"
                      placeholder="3001234567"
                      value={datosUsuario.telefono}
                      onChange={(e) => setDatosUsuario({ ...datosUsuario, telefono: e.target.value })}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="first_name">Nombre *</Label>
                    <Input
                      id="first_name"
                      placeholder="Juan"
                      value={datosUsuario.first_name}
                      onChange={(e) => setDatosUsuario({ ...datosUsuario, first_name: e.target.value })}
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="last_name">Apellido *</Label>
                    <Input
                      id="last_name"
                      placeholder="Pérez"
                      value={datosUsuario.last_name}
                      onChange={(e) => setDatosUsuario({ ...datosUsuario, last_name: e.target.value })}
                    />
                  </div>

                  <div className="space-y-2 col-span-2">
                    <Label htmlFor="rol">Rol *</Label>
                    <Select
                      value={datosUsuario.rol ? datosUsuario.rol.toString() : ''}
                      onValueChange={handleRolChange}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Selecciona un rol" />
                      </SelectTrigger>
                      <SelectContent>
                        {roles.map((rol) => (
                          <SelectItem key={rol.id} value={rol.id.toString()}>
                            {rol.nombre}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    {rolSeleccionado?.descripcion && (
                      <p className="text-xs text-muted-foreground mt-1">
                        {rolSeleccionado.descripcion}
                      </p>
                    )}
                  </div>
                </div>

                {/* Sección contraseña */}
                <div className="border rounded-lg p-4 space-y-3 bg-muted/30">
                  <div className="flex items-center gap-3">
                    <Lock className="h-4 w-4 text-muted-foreground" />
                    <span className="text-sm font-medium">Contraseña de acceso</span>
                  </div>
                  <div className="flex items-center space-x-2">
                    <Checkbox
                      id="generar_auto"
                      checked={generarPasswordAuto}
                      onCheckedChange={(checked) => {
                        setGenerarPasswordAuto(checked === true)
                        if (checked) {
                          setPassword('')
                          setPasswordConfirm('')
                        }
                      }}
                    />
                    <Label htmlFor="generar_auto" className="text-sm cursor-pointer">
                      Generar contraseña automáticamente y enviar por email
                    </Label>
                  </div>

                  {!generarPasswordAuto && (
                    <div className="grid grid-cols-2 gap-3 mt-2">
                      <div className="space-y-1">
                        <Label htmlFor="password">Contraseña *</Label>
                        <div className="relative">
                          <Input
                            id="password"
                            type={showPassword ? 'text' : 'password'}
                            placeholder="Mínimo 8 caracteres"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            className="pr-9"
                          />
                          <button
                            type="button"
                            onClick={() => setShowPassword(!showPassword)}
                            className="absolute inset-y-0 right-0 flex items-center pr-3 text-muted-foreground hover:text-foreground"
                            tabIndex={-1}
                          >
                            {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                          </button>
                        </div>
                      </div>
                      <div className="space-y-1">
                        <Label htmlFor="password_confirm">Confirmar contraseña *</Label>
                        <Input
                          id="password_confirm"
                          type={showPassword ? 'text' : 'password'}
                          placeholder="Repite la contraseña"
                          value={passwordConfirm}
                          onChange={(e) => setPasswordConfirm(e.target.value)}
                        />
                      </div>
                      {password && passwordConfirm && password !== passwordConfirm && (
                        <p className="col-span-2 text-xs text-destructive">Las contraseñas no coinciden</p>
                      )}
                    </div>
                  )}
                </div>
              </TabsContent>

              {/* TAB: Permisos */}
              <TabsContent value="permisos" className="mt-4">
                {permisosDisponibles && (
                  <AsignadorPermisos
                    permisosDisponibles={permisosDisponibles}
                    permisosAsignados={permisosSeleccionados}
                    onChange={setPermisosSeleccionados}
                    usuarioEsAdmin={esAdminGeneral}
                  />
                )}
              </TabsContent>
            </Tabs>

            {/* Errores */}
            {error && (
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>{error}</AlertDescription>
              </Alert>
            )}

            {/* Éxito */}
            {success && (
              <Alert className="bg-green-50 border-green-200 dark:bg-green-950/20">
                <CheckCircle2 className="h-4 w-4 text-green-600" />
                <AlertDescription className="text-green-800 dark:text-green-200">
                  ¡Usuario creado exitosamente! Se ha enviado un email con las credenciales.
                </AlertDescription>
              </Alert>
            )}
          </>
        )}

        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={loading}
          >
            Cancelar
          </Button>
          
          {tab === 'datos' && puedeAvanzar() && (
            <Button onClick={() => setTab('permisos')} disabled={loading}>
              Siguiente: Permisos
            </Button>
          )}
          
          {tab === 'permisos' && (
            <>
              <Button
                variant="outline"
                onClick={() => setTab('datos')}
                disabled={loading}
              >
                Atrás
              </Button>
              <Button onClick={handleSubmit} disabled={loading || success}>
                {loading && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
                {success ? 'Usuario Creado' : 'Crear Usuario'}
              </Button>
            </>
          )}
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
