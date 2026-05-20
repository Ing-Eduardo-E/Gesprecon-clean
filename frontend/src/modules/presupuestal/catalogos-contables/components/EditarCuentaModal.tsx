/**
 * Modal para Editar Cuenta Contable
 */
import React, { useState, useEffect } from 'react'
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
import { Badge } from '@/components/ui/badge'
import { Loader2, AlertCircle, CheckCircle2 } from 'lucide-react'
import { catalogosContablesService } from '../services/catalogosContablesService'
import type { CatalogoContable } from '../types/catalogoContable.types'

interface EditarCuentaModalProps {
  isOpen: boolean
  onClose: () => void
  cuenta: CatalogoContable
  onSuccess?: () => void
}

export const EditarCuentaModal: React.FC<EditarCuentaModalProps> = ({
  isOpen,
  onClose,
  cuenta,
  onSuccess,
}) => {
  const [codigo, setCodigo] = useState('')
  const [denominacion, setDenominacion] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    if (cuenta) {
      setCodigo(cuenta.codigo)
      setDenominacion(cuenta.denominacion)
    }
  }, [cuenta])

  const handleSubmit = async () => {
    if (!codigo.trim() || !denominacion.trim()) {
      setError('Código y denominación son requeridos')
      return
    }

    setIsLoading(true)
    setError(null)
    setSuccess(false)

    try {
      await catalogosContablesService.actualizarCuenta(cuenta.id, {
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
      setError(error.response?.data?.error || 'Error al actualizar cuenta')
    } finally {
      setIsLoading(false)
    }
  }

  const handleClose = () => {
    setError(null)
    setSuccess(false)
    onClose()
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>Editar Cuenta Contable</DialogTitle>
          <DialogDescription>
            Modificar cuenta existente
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          {/* Información de cuenta */}
          <div className="bg-gray-50 p-4 rounded-lg space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">ID:</span>
              <span className="text-sm font-medium">{cuenta.id}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">Tipo:</span>
              <Badge>{cuenta.tipo_entidad}</Badge>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">Clase:</span>
              <Badge variant="outline">{cuenta.clase_contable}</Badge>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">Nivel:</span>
              <span className="text-sm">{cuenta.nivel}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">Naturaleza:</span>
              <Badge className={cuenta.naturaleza === 'DEBITO' ? 'bg-blue-600' : 'bg-green-600'}>
                {cuenta.naturaleza}
              </Badge>
            </div>
          </div>

          {/* Código */}
          <div>
            <Label htmlFor="codigo">Código *</Label>
            <Input
              id="codigo"
              value={codigo}
              onChange={(e) => setCodigo(e.target.value)}
              disabled={isLoading || success}
            />
          </div>

          {/* Denominación */}
          <div>
            <Label htmlFor="denominacion">Denominación *</Label>
            <Input
              id="denominacion"
              value={denominacion}
              onChange={(e) => setDenominacion(e.target.value)}
              disabled={isLoading || success}
            />
          </div>

          {/* Advertencia */}
          <Alert>
            <AlertCircle className="h-4 w-4" />
            <AlertTitle>Advertencia</AlertTitle>
            <AlertDescription className="text-sm">
              Al cambiar el código, la clase, nivel y naturaleza se recalcularán
              automáticamente.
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
              <AlertDescription>Cuenta actualizada correctamente</AlertDescription>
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
                Guardando...
              </>
            ) : (
              'Guardar Cambios'
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
