/**
 * Diálogo para activar/desactivar administrador
 * Sistema GESPRECON - Clean Architecture
 */

import { useState, useEffect } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { AlertTriangle, Loader2, UserCheck, UserX } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import type { UsuarioAdmin } from '../../types/superadmin.types'

interface ToggleEstadoUsuarioDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  usuario: UsuarioAdmin | null
  onConfirm: (motivo: string) => Promise<void>
  loading?: boolean
}

export function ToggleEstadoUsuarioDialog({
  open,
  onOpenChange,
  usuario,
  onConfirm,
  loading = false
}: ToggleEstadoUsuarioDialogProps) {
  const [motivo, setMotivo] = useState('')
  const [error, setError] = useState<string | null>(null)

  // Limpiar estado al abrir/cerrar
  useEffect(() => {
    if (!open) {
      setMotivo('')
      setError(null)
    }
  }, [open])

  if (!usuario) return null

  const nuevoEstado = !usuario.is_active
  const accion = nuevoEstado ? 'activar' : 'desactivar'
  const accionMayuscula = nuevoEstado ? 'Activar' : 'Desactivar'

  /**
   * Manejar confirmación
   */
  const handleConfirm = async () => {
    // Validar motivo
    if (!motivo.trim()) {
      setError('El motivo es obligatorio')
      return
    }

    if (motivo.trim().length < 10) {
      setError('El motivo debe tener al menos 10 caracteres')
      return
    }

    try {
      setError(null)
      await onConfirm(motivo.trim())
      // El padre cerrará el diálogo después del éxito
    } catch (err) {
      setError(err instanceof Error ? err.message : `Error al ${accion} administrador`)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[550px]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            {nuevoEstado ? (
              <UserCheck className="h-5 w-5 text-green-600" />
            ) : (
              <UserX className="h-5 w-5 text-red-600" />
            )}
            {accionMayuscula} administrador
          </DialogTitle>
          <DialogDescription>
            {nuevoEstado
              ? 'Active el acceso del administrador al sistema'
              : 'Desactive temporalmente el acceso del administrador al sistema'}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Información del usuario */}
          <div className="bg-gesprecon-neutral-50 rounded-lg p-4 space-y-2">
            <div className="flex justify-between">
              <span className="text-sm font-medium text-gesprecon-neutral-700">
                Administrador:
              </span>
              <span className="text-sm text-gesprecon-neutral-900 font-semibold">
                {usuario.nombre_completo}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-sm font-medium text-gesprecon-neutral-700">
                Email:
              </span>
              <span className="text-sm text-gesprecon-neutral-900">
                {usuario.email}
              </span>
            </div>
            {usuario.empresa_info && (
              <div className="flex justify-between">
                <span className="text-sm font-medium text-gesprecon-neutral-700">
                  Empresa:
                </span>
                <span className="text-sm text-gesprecon-neutral-900">
                  {usuario.empresa_info.nombre}
                </span>
              </div>
            )}
            <div className="flex justify-between">
              <span className="text-sm font-medium text-gesprecon-neutral-700">
                Estado actual:
              </span>
              <span
                className={`text-sm font-semibold ${
                  usuario.is_active ? 'text-green-600' : 'text-red-600'
                }`}
              >
                {usuario.is_active ? 'Activo' : 'Inactivo'}
              </span>
            </div>
          </div>

          {/* Advertencia para desactivación */}
          {!nuevoEstado && (
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>
                El administrador perderá acceso inmediato al sistema. No podrá iniciar sesión
                hasta que sea reactivado.
              </AlertDescription>
            </Alert>
          )}

          {/* Campo de motivo */}
          <div className="space-y-2">
            <Label htmlFor="motivo">
              Motivo <span className="text-red-500">*</span>
            </Label>
            <Textarea
              id="motivo"
              placeholder={`Indique el motivo para ${accion} este administrador...`}
              value={motivo}
              onChange={(e) => {
                setMotivo(e.target.value)
                if (error) setError(null)
              }}
              rows={4}
              disabled={loading}
              className={error ? 'border-red-500' : ''}
            />
            {error && (
              <p className="text-sm text-red-600">{error}</p>
            )}
            <p className="text-xs text-gesprecon-neutral-500">
              Mínimo 10 caracteres. Este motivo quedará registrado en auditoría.
            </p>
          </div>
        </div>

        <DialogFooter>
          <Button
            variant="outline"
            onClick={() => onOpenChange(false)}
            disabled={loading}
          >
            Cancelar
          </Button>
          <Button
            variant={nuevoEstado ? 'default' : 'destructive'}
            onClick={handleConfirm}
            disabled={loading || !motivo.trim()}
          >
            {loading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Procesando...
              </>
            ) : (
              <>
                {nuevoEstado ? (
                  <UserCheck className="mr-2 h-4 w-4" />
                ) : (
                  <UserX className="mr-2 h-4 w-4" />
                )}
                {accionMayuscula}
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
