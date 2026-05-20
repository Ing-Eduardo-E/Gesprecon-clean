/**
 * Modal para Crear Cuenta Contable
 */
import React, { useState } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Loader2, AlertCircle, CheckCircle2 } from 'lucide-react'
import { catalogosContablesService } from '../services/catalogosContablesService'
import type { TipoEntidadContable } from '../types/catalogoContable.types'

interface CrearCuentaModalProps {
  isOpen: boolean
  onClose: () => void
  tipoEntidad: TipoEntidadContable
  onSuccess?: () => void
}

export const CrearCuentaModal: React.FC<CrearCuentaModalProps> = ({
  isOpen,
  onClose,
  tipoEntidad,
  onSuccess,
}) => {
  const [codigo, setCodigo] = useState('')
  const [denominacion, setDenominacion] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  const handleSubmit = async () => {
    if (!codigo.trim() || !denominacion.trim()) {
      setError('Código y denominación son requeridos')
      return
    }

    setIsLoading(true)
    setError(null)
    setSuccess(false)

    try {
      await catalogosContablesService.crearCuenta({
        tipo_entidad: tipoEntidad,
        codigo: codigo.trim(),
        denominacion: denominacion.trim(),
      })

      setSuccess(true)

      setTimeout(() => {
        if (onSuccess) onSuccess()
        handleClose()
      }, 1500)
    } catch (err: unknown) {
      const error = err as { response?: { data?: { error?: string } } }
      setError(error.response?.data?.error || 'Error al crear cuenta')
    } finally {
      setIsLoading(false)
    }
  }

  const handleClose = () => {
    setCodigo('')
    setDenominacion('')
    setError(null)
    setSuccess(false)
    onClose()
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Nueva Cuenta Contable</DialogTitle>
          <DialogDescription>
            Crear nueva cuenta para {tipoEntidad === 'PUBLICA' ? 'Entidades Públicas' : 'Empresas EICE'}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Código */}
          <div>
            <Label htmlFor="codigo">Código *</Label>
            <Input
              id="codigo"
              value={codigo}
              onChange={(e) => setCodigo(e.target.value)}
              placeholder="Ej: 1105, 110501, etc."
              disabled={isLoading || success}
            />
            <p className="text-xs text-gray-500 mt-1">
              El código debe contener solo números
            </p>
          </div>

          {/* Denominación */}
          <div>
            <Label htmlFor="denominacion">Denominación *</Label>
            <Input
              id="denominacion"
              value={denominacion}
              onChange={(e) => setDenominacion(e.target.value)}
              placeholder="Ej: CAJA"
              disabled={isLoading || success}
            />
          </div>

          {/* Información automática */}
          <Alert>
            <AlertCircle className="h-4 w-4" />
            <AlertTitle>Información</AlertTitle>
            <AlertDescription className="text-sm">
              Los campos clase, nivel y naturaleza se calcularán automáticamente
              basándose en el código de la cuenta.
            </AlertDescription>
          </Alert>

          {/* Error */}
          {error && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertTitle>Error</AlertTitle>
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {/* Success */}
          {success && (
            <Alert>
              <CheckCircle2 className="h-4 w-4" />
              <AlertTitle>Éxito</AlertTitle>
              <AlertDescription>Cuenta creada correctamente</AlertDescription>
            </Alert>
          )}
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={handleClose} disabled={isLoading}>
            Cancelar
          </Button>
          <Button onClick={handleSubmit} disabled={isLoading || success}>
            {isLoading ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Creando...
              </>
            ) : (
              'Crear Cuenta'
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
