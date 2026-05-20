/**
 * Diálogo para cambiar email de administrador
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
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { AlertTriangle, Loader2, Mail } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import type { UsuarioAdmin } from '../../types/superadmin.types'

interface CambiarEmailUsuarioDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  usuario: UsuarioAdmin | null
  onConfirm: (nuevoEmail: string, motivo: string) => Promise<void>
  loading?: boolean
}

export function CambiarEmailUsuarioDialog({
  open,
  onOpenChange,
  usuario,
  onConfirm,
  loading = false
}: CambiarEmailUsuarioDialogProps) {
  const [nuevoEmail, setNuevoEmail] = useState('')
  const [motivo, setMotivo] = useState('')
  const [errors, setErrors] = useState<{
    nuevoEmail?: string
    motivo?: string
    general?: string
  }>({})

  // Limpiar estado al abrir/cerrar
  useEffect(() => {
    if (!open) {
      setNuevoEmail('')
      setMotivo('')
      setErrors({})
    }
  }, [open])

  if (!usuario) return null

  /**
   * Validar email
   */
  const validateEmail = (email: string): boolean => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
    return emailRegex.test(email)
  }

  /**
   * Manejar confirmación
   */
  const handleConfirm = async () => {
    const newErrors: typeof errors = {}

    // Validar nuevo email
    if (!nuevoEmail.trim()) {
      newErrors.nuevoEmail = 'El nuevo email es obligatorio'
    } else if (!validateEmail(nuevoEmail.trim())) {
      newErrors.nuevoEmail = 'El email no tiene un formato válido'
    } else if (nuevoEmail.trim().toLowerCase() === usuario.email.toLowerCase()) {
      newErrors.nuevoEmail = 'El nuevo email debe ser diferente al actual'
    }

    // Validar motivo
    if (!motivo.trim()) {
      newErrors.motivo = 'El motivo es obligatorio'
    } else if (motivo.trim().length < 10) {
      newErrors.motivo = 'El motivo debe tener al menos 10 caracteres'
    }

    // Si hay errores, mostrarlos y detener
    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors)
      return
    }

    try {
      setErrors({})
      await onConfirm(nuevoEmail.trim(), motivo.trim())
      // El padre cerrará el diálogo después del éxito
    } catch (err) {
      setErrors({
        general: err instanceof Error ? err.message : 'Error al cambiar email'
      })
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[550px]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Mail className="h-5 w-5 text-gesprecon-primary-600" />
            Cambiar email de administrador
          </DialogTitle>
          <DialogDescription>
            Actualice el email del administrador. Esta acción quedará registrada en auditoría.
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
                Email actual:
              </span>
              <span className="text-sm text-gesprecon-neutral-900 font-mono">
                {usuario.email}
              </span>
            </div>
          </div>

          {/* Advertencia */}
          <Alert>
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription>
              El administrador deberá usar el nuevo email para iniciar sesión. Asegúrese de
              que el email sea correcto y esté activo.
            </AlertDescription>
          </Alert>

          {/* Campo de nuevo email */}
          <div className="space-y-2">
            <Label htmlFor="nuevoEmail">
              Nuevo email <span className="text-red-500">*</span>
            </Label>
            <Input
              id="nuevoEmail"
              type="email"
              placeholder="nuevo.email@ejemplo.com"
              value={nuevoEmail}
              onChange={(e) => {
                setNuevoEmail(e.target.value)
                if (errors.nuevoEmail) {
                  setErrors({ ...errors, nuevoEmail: undefined })
                }
              }}
              disabled={loading}
              className={errors.nuevoEmail ? 'border-red-500' : ''}
            />
            {errors.nuevoEmail && (
              <p className="text-sm text-red-600">{errors.nuevoEmail}</p>
            )}
          </div>

          {/* Campo de motivo */}
          <div className="space-y-2">
            <Label htmlFor="motivo">
              Motivo del cambio <span className="text-red-500">*</span>
            </Label>
            <Textarea
              id="motivo"
              placeholder="Indique el motivo del cambio de email..."
              value={motivo}
              onChange={(e) => {
                setMotivo(e.target.value)
                if (errors.motivo) {
                  setErrors({ ...errors, motivo: undefined })
                }
              }}
              rows={4}
              disabled={loading}
              className={errors.motivo ? 'border-red-500' : ''}
            />
            {errors.motivo && (
              <p className="text-sm text-red-600">{errors.motivo}</p>
            )}
            <p className="text-xs text-gesprecon-neutral-500">
              Mínimo 10 caracteres. Este motivo quedará registrado en auditoría.
            </p>
          </div>

          {/* Error general */}
          {errors.general && (
            <Alert variant="destructive">
              <AlertTriangle className="h-4 w-4" />
              <AlertDescription>{errors.general}</AlertDescription>
            </Alert>
          )}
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
            onClick={handleConfirm}
            disabled={loading || !nuevoEmail.trim() || !motivo.trim()}
          >
            {loading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Procesando...
              </>
            ) : (
              <>
                <Mail className="mr-2 h-4 w-4" />
                Cambiar email
              </>
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
