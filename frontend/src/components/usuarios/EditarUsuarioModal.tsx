/**
 * Component: EditarUsuarioModal
 * Sistema GESPRECON - Frontend
 * 
 * Modal para editar información de usuarios existentes
 */

import React, { useState, useEffect } from 'react'
import { getErrorMessage } from '@/utils/getErrorMessage'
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
import { Loader2, CheckCircle2, AlertCircle } from 'lucide-react'
import { usuariosService, rolesService } from '@/services/usuarios.service'
import type { Usuario, Rol } from '@/types/usuario.types'
import { logger } from '@/utils/logger'

// ============================================================================
// TYPES
// ============================================================================

interface EditarUsuarioModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  usuario: Usuario | null
  onSuccess: () => void
}

// ============================================================================
// COMPONENT
// ============================================================================

export const EditarUsuarioModal: React.FC<EditarUsuarioModalProps> = ({
  open,
  onOpenChange,
  usuario,
  onSuccess
}) => {
  // Estados del formulario
  const [datosUsuario, setDatosUsuario] = useState({
    first_name: '',
    last_name: '',
    telefono: '',
    rol: 0
  })

  // Estados de datos
  const [roles, setRoles] = useState<Rol[]>([])

  // Estados UI
  const [loading, setLoading] = useState(false)
  const [loadingData, setLoadingData] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  // Cargar datos iniciales
  useEffect(() => {
    if (open && usuario) {
      cargarDatosIniciales()
      setDatosUsuario({
        first_name: usuario.first_name,
        last_name: usuario.last_name,
        telefono: usuario.telefono || '',
        rol: usuario.rol.id
      })
    } else {
      resetearFormulario()
    }
  }, [open, usuario])

  const cargarDatosIniciales = async () => {
    try {
      setLoadingData(true)
      setError(null)

      const rolesRes = await rolesService.listarRoles()

      if (rolesRes.success) {
        setRoles(rolesRes.data)
      }
    } catch (err) {
      setError('Error al cargar datos iniciales')
      logger.error(err)
    } finally {
      setLoadingData(false)
    }
  }

  const resetearFormulario = () => {
    setDatosUsuario({
      first_name: '',
      last_name: '',
      telefono: '',
      rol: 0
    })
    setError(null)
    setSuccess(false)
  }

  const validarDatos = (): string | null => {
    if (!datosUsuario.first_name.trim()) return 'El nombre es requerido'
    if (!datosUsuario.last_name.trim()) return 'El apellido es requerido'
    if (!datosUsuario.rol) return 'Debes seleccionar un rol'
    return null
  }

  const handleSubmit = async () => {
    if (!usuario) return

    const errorValidacion = validarDatos()
    if (errorValidacion) {
      setError(errorValidacion)
      return
    }

    try {
      setLoading(true)
      setError(null)

      // Editar usuario
      const respuestaEditar = await usuariosService.editarUsuario(usuario.id, datosUsuario)

      if (!respuestaEditar.success) {
        throw new Error(respuestaEditar.message)
      }

      setSuccess(true)
      
      // Llamar a onSuccess inmediatamente para recargar la lista
      onSuccess()
      
      // Cerrar modal después de 1.5 segundos para que el usuario vea el mensaje de éxito
      setTimeout(() => {
        onOpenChange(false)
      }, 1500)

    } catch (err: unknown) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Editar Usuario</DialogTitle>
          <DialogDescription>
            Modifica los datos del usuario {usuario?.nombre_completo}
          </DialogDescription>
        </DialogHeader>

        {loadingData ? (
          <div className="flex items-center justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
          </div>
        ) : (
          <>
            <div className="grid grid-cols-2 gap-4">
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
                <Label htmlFor="rol">Rol *</Label>
                <Select
                  value={datosUsuario.rol ? datosUsuario.rol.toString() : ''}
                  onValueChange={(value) => setDatosUsuario({ ...datosUsuario, rol: parseInt(value) })}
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
              </div>
            </div>

            <Alert>
              <AlertDescription className="text-sm">
                El email del usuario se puede cambiar desde la opción "Cambiar Email" en el menú de acciones.
              </AlertDescription>
            </Alert>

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
                  ¡Usuario actualizado exitosamente!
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
          
          <Button onClick={handleSubmit} disabled={loading || success || loadingData}>
            {loading && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
            {success ? 'Usuario Actualizado' : 'Guardar Cambios'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
