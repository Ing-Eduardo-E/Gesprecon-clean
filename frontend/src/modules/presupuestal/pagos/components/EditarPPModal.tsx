/**
 * Modal para editar un Pago Presupuestal (PP)
 * Solo permite edición cuando el PP está en estado ELABORADO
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
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Loader2, AlertCircle, Pencil } from 'lucide-react'
import { useForm, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { MedioPago, type PP, type EditarPPData } from '../types/pp.types'
import { useEditarPP } from '../hooks/usePagos'
import { BANCOS_COLOMBIA } from '../constants/bancos-colombia'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'
import { logger } from '@/utils/logger'

// Labels para medios de pago
const LABELS_MEDIO_PAGO: Record<MedioPago, string> = {
  [MedioPago.TRANSFERENCIA]: 'Transferencia',
  [MedioPago.CHEQUE]: 'Cheque',
  [MedioPago.EFECTIVO]: 'Efectivo',
  [MedioPago.CONSIGNACION]: 'Consignación',
  [MedioPago.NOTA_CREDITO]: 'Nota Crédito'
}

const pagoColors = getWorkflowColors('pago')

// Schema de validación
const editarPPSchema = z.object({
  valor_pago: z.string()
    .min(1, 'El valor es requerido')
    .refine((val) => !isNaN(Number(val)) && Number(val) > 0, 'Debe ser un valor mayor a cero'),
  concepto_pago: z.string()
    .min(10, 'El concepto debe tener al menos 10 caracteres')
    .max(2000, 'El concepto no puede exceder 2000 caracteres'),
  medio_pago: z.nativeEnum(MedioPago, { message: 'Debe seleccionar un medio de pago' }),
  banco: z.string().nullable().optional(),
  tipo_cuenta: z.enum(['AHORROS', 'CORRIENTE']).nullable().optional(),
  numero_cuenta: z.string().nullable().optional(),
  titular_cuenta: z.string().nullable().optional(),
  numero_cheque: z.string().nullable().optional(),
  observaciones: z.string().nullable().optional(),
}).refine((data) => {
  // Si el medio de pago es TRANSFERENCIA o CONSIGNACIÓN, validar campos bancarios
  if (data.medio_pago === MedioPago.TRANSFERENCIA || data.medio_pago === MedioPago.CONSIGNACION) {
    return !!(data.banco && data.tipo_cuenta && data.numero_cuenta)
  }
  return true
}, {
  message: 'Para transferencias/consignaciones debe proporcionar: banco, tipo de cuenta y número de cuenta',
  path: ['banco'],
}).refine((data) => {
  // Si el medio de pago es CHEQUE, validar banco, número de cuenta y número de cheque
  if (data.medio_pago === MedioPago.CHEQUE) {
    return !!(data.banco && data.numero_cuenta && data.numero_cheque)
  }
  return true
}, {
  message: 'Para cheques debe proporcionar: banco, número de cuenta y número de cheque',
  path: ['numero_cheque'],
})

type FormData = z.infer<typeof editarPPSchema>

interface EditarPPModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  pp: PP | null
}

export const EditarPPModal: React.FC<EditarPPModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  pp,
}) => {
  const editarPPMutation = useEditarPP()
  const [mostrarCuentaBancaria, setMostrarCuentaBancaria] = useState(false)
  const [mostrarCamposCheque, setMostrarCamposCheque] = useState(false)

  const {
    register,
    control,
    handleSubmit,
    watch,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<FormData>({
    resolver: zodResolver(editarPPSchema),
    defaultValues: {
      valor_pago: pp?.valor_pago?.toString() || '',
      concepto_pago: pp?.concepto_pago || '',
      medio_pago: pp?.medio_pago || MedioPago.TRANSFERENCIA,
      banco: pp?.banco || undefined,
      tipo_cuenta: pp?.tipo_cuenta || undefined,
      numero_cuenta: pp?.numero_cuenta || undefined,
      titular_cuenta: pp?.titular_cuenta || undefined,
      numero_cheque: pp?.numero_cheque || undefined,
      observaciones: pp?.observaciones || undefined,
    },
  })

  const medioPago = watch('medio_pago')

  // Reiniciar formulario cuando cambia el PP
  useEffect(() => {
    if (pp) {
      reset({
        valor_pago: pp.valor_pago?.toString() || '',
        concepto_pago: pp.concepto_pago || '',
        medio_pago: pp.medio_pago || MedioPago.TRANSFERENCIA,
        banco: pp.banco || undefined,
        tipo_cuenta: pp.tipo_cuenta || undefined,
        numero_cuenta: pp.numero_cuenta || undefined,
        titular_cuenta: pp.titular_cuenta || undefined,
        numero_cheque: pp.numero_cheque || undefined,
        observaciones: pp.observaciones || undefined,
      })
    }
  }, [pp, reset])

  // Actualizar visibilidad de campos según medio de pago
  useEffect(() => {
    setMostrarCuentaBancaria(
      medioPago === MedioPago.TRANSFERENCIA ||
      medioPago === MedioPago.CONSIGNACION
    )
    setMostrarCamposCheque(medioPago === MedioPago.CHEQUE)
  }, [medioPago])

  const formatCurrency = (value: number) => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(value)
  }

  const onSubmit = handleSubmit(
    async (data: FormData) => {
      if (!pp) return

      try {
      const payload: EditarPPData = {
        valor_pago: Number(data.valor_pago),
        concepto_pago: data.concepto_pago.toUpperCase(),
        medio_pago: data.medio_pago,
        observaciones: data.observaciones,
      }

      // Agregar datos bancarios si aplica (Transferencia o Consignación)
      if (
        data.medio_pago === MedioPago.TRANSFERENCIA ||
        data.medio_pago === MedioPago.CONSIGNACION
      ) {
        payload.banco = data.banco
        payload.tipo_cuenta = data.tipo_cuenta
        payload.numero_cuenta = data.numero_cuenta
        payload.titular_cuenta = data.titular_cuenta
      }

      // Agregar datos del cheque si aplica
      if (data.medio_pago === MedioPago.CHEQUE) {
        payload.banco = data.banco
        payload.numero_cuenta = data.numero_cuenta
        payload.numero_cheque = data.numero_cheque
      }

      await editarPPMutation.mutateAsync({ ppId: pp.id, data: payload })
      
      reset()
      onSuccess?.()
      onClose()
    } catch (error: unknown) {
      logger.error('Error al editar PP:', error)
    }
  })

  const handleClose = () => {
    reset()
    onClose()
  }

  if (!pp) return null

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-3xl max-h-[90vh] overflow-y-auto bg-pres-bg-card transition-colors">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-pres-text transition-colors">
            <Pencil className={cn('w-5 h-5', pagoColors.icon)} />
            Editar Pago Presupuestal
          </DialogTitle>
          <DialogDescription>
            Modifique los datos del PP {pp.numero_pp}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={onSubmit} className="space-y-4">
          {/* Información de la OP (solo lectura) */}
          <div className="border rounded-lg p-4 bg-pres-bg-inset border-pres-border">
            <h3 className="font-semibold text-sm mb-3 text-pres-text transition-colors">Información de la OP (No editable)</h3>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <Label className="text-xs text-muted-foreground">Número PP</Label>
                <p className="font-medium text-pres-text transition-colors">{pp.numero_pp}</p>
              </div>
              <div>
                <Label className="text-xs text-muted-foreground">OP Asociada</Label>
                <p className="font-medium text-pres-text transition-colors">{pp.numero_op}</p>
              </div>
              <div>
                <Label className="text-xs text-muted-foreground">Beneficiario</Label>
                <p className="font-medium text-pres-text transition-colors">{pp.beneficiario_nombre}</p>
              </div>
              <div>
                <Label className="text-xs text-muted-foreground">Documento</Label>
                <p className="font-medium text-pres-text transition-colors">{pp.beneficiario_documento}</p>
              </div>
            </div>
          </div>

          {/* Datos del pago (editables) */}
          <div className="space-y-4">
            <h3 className="font-semibold text-sm text-pres-text transition-colors">Datos del Pago</h3>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <Label htmlFor="valor_pago">Valor a Pagar *</Label>
                <Input
                  id="valor_pago"
                  type="number"
                  step="0.01"
                  {...register('valor_pago')}
                  placeholder="0.00"
                />
                {errors.valor_pago && (
                  <p className="text-sm text-red-600 mt-1">{errors.valor_pago.message}</p>
                )}
              </div>

              <div>
                <Label htmlFor="medio_pago">Medio de Pago *</Label>
                <Controller
                  name="medio_pago"
                  control={control}
                  render={({ field }) => (
                    <Select
                      value={field.value ?? ''}
                      onValueChange={field.onChange}
                    >
                      <SelectTrigger>
                        <SelectValue placeholder="Seleccione medio de pago" />
                      </SelectTrigger>
                      <SelectContent>
                        {Object.values(MedioPago).map((medio) => (
                          <SelectItem key={medio} value={medio}>
                            {LABELS_MEDIO_PAGO[medio]}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                />
                {errors.medio_pago && (
                  <p className="text-sm text-red-600 mt-1">{errors.medio_pago.message}</p>
                )}
              </div>
            </div>

            <div>
              <Label htmlFor="concepto_pago">Concepto del Pago *</Label>
              <Textarea
                id="concepto_pago"
                {...register('concepto_pago')}
                placeholder="Describa el concepto del pago..."
                rows={3}
                className="uppercase"
              />
              {errors.concepto_pago && (
                <p className="text-sm text-red-600 mt-1">{errors.concepto_pago.message}</p>
              )}
            </div>

            <div>
              <Label htmlFor="observaciones">Observaciones</Label>
              <Textarea
                id="observaciones"
                {...register('observaciones')}
                placeholder="Observaciones adicionales (opcional)..."
                rows={2}
              />
            </div>
          </div>

          {/* Información bancaria (condicional) */}
          {mostrarCuentaBancaria && (
            <div className="border rounded-lg p-4 bg-blue-50 dark:bg-blue-900/20 dark:border-blue-800">
              <h3 className="font-semibold text-sm mb-3 text-pres-text transition-colors">Información Bancaria</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="banco">Banco *</Label>
                  <Controller
                    name="banco"
                    control={control}
                    render={({ field }) => (
                      <Select
                        value={field.value}
                        onValueChange={field.onChange}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccione el banco" />
                        </SelectTrigger>
                        <SelectContent className="max-h-[300px]">
                          {BANCOS_COLOMBIA.map((banco) => (
                            <SelectItem key={banco} value={banco}>
                              {banco}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  />
                  {errors.banco && (
                    <p className="text-sm text-red-600 mt-1">{errors.banco.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="tipo_cuenta">Tipo de Cuenta *</Label>
                  <Controller
                    name="tipo_cuenta"
                    control={control}
                    render={({ field }) => (
                      <Select
                        value={field.value}
                        onValueChange={field.onChange}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Tipo de cuenta" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="AHORROS">Ahorros</SelectItem>
                          <SelectItem value="CORRIENTE">Corriente</SelectItem>
                        </SelectContent>
                      </Select>
                    )}
                  />
                  {errors.tipo_cuenta && (
                    <p className="text-sm text-red-600 mt-1">{errors.tipo_cuenta.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="numero_cuenta">Número de Cuenta *</Label>
                  <Input
                    id="numero_cuenta"
                    {...register('numero_cuenta')}
                    placeholder="Número de cuenta bancaria"
                  />
                  {errors.numero_cuenta && (
                    <p className="text-sm text-red-600 mt-1">{errors.numero_cuenta.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="titular_cuenta">Titular de la Cuenta</Label>
                  <Input
                    id="titular_cuenta"
                    {...register('titular_cuenta')}
                    placeholder="Nombre del titular"
                  />
                </div>
              </div>
            </div>
          )}

          {/* Información de Cheque (condicional) */}
          {mostrarCamposCheque && (
            <div className="border rounded-lg p-4 bg-amber-50 dark:bg-amber-900/20 dark:border-amber-800">
              <h3 className="font-semibold text-sm mb-3 text-pres-text transition-colors">Información del Cheque</h3>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <Label htmlFor="banco_cheque">Banco *</Label>
                  <Controller
                    name="banco"
                    control={control}
                    render={({ field }) => (
                      <Select
                        value={field.value}
                        onValueChange={field.onChange}
                      >
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccione el banco" />
                        </SelectTrigger>
                        <SelectContent className="max-h-[300px]">
                          {BANCOS_COLOMBIA.map((banco) => (
                            <SelectItem key={banco} value={banco}>
                              {banco}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    )}
                  />
                  {errors.banco && (
                    <p className="text-sm text-red-600 mt-1">{errors.banco.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="numero_cuenta_cheque">Número de Cuenta *</Label>
                  <Input
                    id="numero_cuenta_cheque"
                    {...register('numero_cuenta')}
                    placeholder="Número de cuenta del cheque"
                  />
                  {errors.numero_cuenta && (
                    <p className="text-sm text-red-600 mt-1">{errors.numero_cuenta.message}</p>
                  )}
                </div>

                <div>
                  <Label htmlFor="numero_cheque">Número de Cheque *</Label>
                  <Input
                    id="numero_cheque"
                    {...register('numero_cheque')}
                    placeholder="Número del cheque"
                  />
                  {errors.numero_cheque && (
                    <p className="text-sm text-red-600 mt-1">{errors.numero_cheque.message}</p>
                  )}
                </div>
              </div>
            </div>
          )}

          {/* Error general */}
          {editarPPMutation.isError && (
            <Alert variant="destructive">
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                {editarPPMutation.error?.message || 'Error al editar el PP'}
              </AlertDescription>
            </Alert>
          )}

          <DialogFooter>
            <Button
              type="button"
              variant="outline"
              onClick={handleClose}
              disabled={isSubmitting}
            >
              Cancelar
            </Button>
            <Button
              type="submit"
              disabled={isSubmitting}
              className={cn('bg-gradient-to-r text-white transition-all', pagoColors.gradient)}
            >
              {isSubmitting && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
              Guardar Cambios
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
