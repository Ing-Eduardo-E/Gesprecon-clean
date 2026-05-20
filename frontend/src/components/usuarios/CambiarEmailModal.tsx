/**
 * Component: CambiarEmailModal
 * Sistema GESPRECON - Frontend
 * 
 * Modal para cambiar el email de un usuario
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
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, CheckCircle2, AlertCircle, AlertTriangle } from 'lucide-react'
import { usuariosService } from '@/services/usuarios.service'
import type { Usuario } from '@/types/usuario.types'

// ============================================================================
// TYPES
// ============================================================================

interface CambiarEmailModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  usuario: Usuario | null
  onSuccess: () => void
}

// ============================================================================
// COMPONENT
// ============================================================================

export const CambiarEmailModal: React.FC<CambiarEmailModalProps> = ({
  open,
  onOpenChange,
  usuario,
  onSuccess
}) => {
  // Estados del formulario
  const [nuevoEmail, setNuevoEmail] = useState('')
  const [confirmEmail, setConfirmEmail] = useState('')

  // Estados UI
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  // Resetear formulario cuando se abre/cierra el modal
  useEffect(() => {
    if (!open) {
      resetearFormulario()
    }
  }, [open])

  const resetearFormulario = () => {
    setNuevoEmail('')
    setConfirmEmail('')
    setError(null)
    setSuccess(false)
  }

  const validarDatos = (): string | null => {
    if (!nuevoEmail.trim()) return 'El nuevo email es requerido'
    if (!nuevoEmail.includes('@')) return 'Email inválido'
    if (nuevoEmail !== confirmEmail) return 'Los emails no coinciden'
    if (usuario && nuevoEmail === usuario.email) return 'El nuevo email debe ser diferente al actual'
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

      // Cambiar email
      const respuestaCambiar = await usuariosService.cambiarEmailUsuario(usuario.id, nuevoEmail)

      if (!respuestaCambiar.success) {
        throw new Error(respuestaCambiar.message)
      }

      setSuccess(true)
      
      // Mostrar mensaje de éxito
      alert('✅ Email cambiado exitosamente.\n\n' + respuestaCambiar.message)
      
      // Llamar a onSuccess inmediatamente para recargar la lista
      onSuccess()
      
      // Cerrar modal
      setTimeout(() => {
        onOpenChange(false)
      }, 500)

    } catch (err: unknown) {
      setError(getErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Cambiar Email de Usuario</DialogTitle>
          <DialogDescription>
            Cambiar el email de {usuario?.nombre_completo}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <Alert>
            <AlertTriangle className="h-4 w-4" />
            <AlertDescription className="text-sm">
              <strong>Email actual:</strong> {usuario?.email}
              {usuario?.is_first_login && (
                <p className="mt-2 text-amber-700 dark:text-amber-400">
                  ⚠️ Este usuario aún no ha activado su cuenta. Se enviará una nueva contraseña temporal al nuevo email.
                </p>
              )}
            </AlertDescription>
          </Alert>

          <div className="space-y-2">
            <Label htmlFor="nuevo_email">Nuevo Email *</Label>
            <Input
              id="nuevo_email"
              type="email"
              placeholder="nuevoemail@empresa.com"
              value={nuevoEmail}
              onChange={(e) => setNuevoEmail(e.target.value)}
              autoComplete="off"
            />
          </div>

          <div className="space-y-2">
            <Label htmlFor="confirm_email">Confirmar Nuevo Email *</Label>
            <Input
              id="confirm_email"
              type="email"
              placeholder="nuevoemail@empresa.com"
              value={confirmEmail}
              onChange={(e) => setConfirmEmail(e.target.value)}
              autoComplete="off"
            />
          </div>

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
                ¡Email cambiado exitosamente!
              </AlertDescription>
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
          
          <Button onClick={handleSubmit} disabled={loading || success}>
            {loading && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
            {success ? 'Email Cambiado' : 'Cambiar Email'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
