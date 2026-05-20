/**
 * Modal para confirmar pago
 * Transición simplificada: ELABORADO → PAGADO
 *
 * Permite cambiar el medio de pago al confirmar para cubrir contingencias:
 * si el portal bancario no está disponible el tesorero puede emitir un cheque
 * sin salir del flujo de confirmación.
 */
import React, { useEffect } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { Loader2, CheckCircle, AlertTriangle } from 'lucide-react'
import { useForm, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useConfirmarPago } from '../hooks/usePagos'
import { MedioPago, LABELS_MEDIO_PAGO, type PP } from '../types/pp.types'
import { toISODateString, getTodayISO } from '@/utils/dateUtils'
import { cn } from '@/lib/theme'
import { getWorkflowColors } from '@/lib/module-colors'
import { FechaHabilPicker } from '@/modules/configuracion'
import { BANCOS_COLOMBIA } from '../constants/bancos-colombia'

const pagoColors = getWorkflowColors('pago')

// ─── Schema ────────────────────────────────────────────────────────────────────
const confirmarPagoSchema = z.object({
  fecha_expedicion: z.string().min(1, 'La fecha de pago es requerida'),
  numero_comprobante: z.string().optional(),
  observaciones: z.string().optional(),
  medio_pago: z.nativeEnum(MedioPago).optional(),
  numero_cheque: z.string().nullable().optional(),
  banco: z.string().nullable().optional(),
  tipo_cuenta: z.enum(['AHORROS', 'CORRIENTE']).nullable().optional(),
  numero_cuenta: z.string().nullable().optional(),
  titular_cuenta: z.string().nullable().optional(),
}).superRefine((data, ctx) => {
  if (data.medio_pago === MedioPago.CHEQUE && !data.numero_cheque) {
    ctx.addIssue({
      code: z.ZodIssueCode.custom,
      message: 'El número de cheque es obligatorio',
      path: ['numero_cheque'],
    })
  }
  if (
    (data.medio_pago === MedioPago.TRANSFERENCIA ||
      data.medio_pago === MedioPago.CONSIGNACION) &&
    (!data.banco || !data.numero_cuenta)
  ) {
    ctx.addIssue({
      code: z.ZodIssueCode.custom,
      message: 'Banco y número de cuenta son obligatorios para transferencias/consignaciones',
      path: ['banco'],
    })
  }
})

type FormData = z.infer<typeof confirmarPagoSchema>

interface ConfirmarPagoModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess?: () => void
  pp: PP | null
}

export const ConfirmarPagoModal: React.FC<ConfirmarPagoModalProps> = ({
  isOpen,
  onClose,
  onSuccess,
  pp,
}) => {
  const confirmarPagoMutation = useConfirmarPago()

  const {
    register,
    control,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors },
  } = useForm<FormData>({
    resolver: zodResolver(confirmarPagoSchema),
    defaultValues: { fecha_expedicion: getTodayISO() },
  })

  const medioPagoSeleccionado = watch('medio_pago')
  const esCheque = medioPagoSeleccionado === MedioPago.CHEQUE
  const esTransferencia =
    medioPagoSeleccionado === MedioPago.TRANSFERENCIA ||
    medioPagoSeleccionado === MedioPago.CONSIGNACION
  // Indica que el tesorero cambió el medio respecto al original del PP
  const cambioMedio = pp && medioPagoSeleccionado && medioPagoSeleccionado !== pp.medio_pago

  useEffect(() => {
    if (isOpen && pp) {
      reset({
        fecha_expedicion: pp.fecha_expedicion || getTodayISO(),
        numero_comprobante: pp.numero_comprobante_pago || '',
        observaciones: '',
        medio_pago: pp.medio_pago,
        numero_cheque: pp.numero_cheque || '',
        banco: pp.banco || '',
        tipo_cuenta: pp.tipo_cuenta || undefined,
        numero_cuenta: pp.numero_cuenta || '',
        titular_cuenta: pp.titular_cuenta || '',
      })
    }
  }, [isOpen, pp, reset])

  const onSubmit = async (data: FormData) => {
    if (!pp) return
    try {
      const payload: Record<string, unknown> = {
        fecha_expedicion: toISODateString(data.fecha_expedicion),
        numero_comprobante: data.numero_comprobante,
        observaciones: data.observaciones,
      }
      if (data.medio_pago) payload.medio_pago = data.medio_pago
      if (data.medio_pago === MedioPago.CHEQUE) {
        payload.numero_cheque = data.numero_cheque
        payload.banco = data.banco
        payload.numero_cuenta = data.numero_cuenta
        payload.titular_cuenta = data.titular_cuenta
      }
      if (data.medio_pago === MedioPago.TRANSFERENCIA || data.medio_pago === MedioPago.CONSIGNACION) {
        payload.banco = data.banco
        payload.tipo_cuenta = data.tipo_cuenta
        payload.numero_cuenta = data.numero_cuenta
        payload.titular_cuenta = data.titular_cuenta
      }
      await confirmarPagoMutation.mutateAsync({ ppId: pp.id, data: payload as never })
      reset()
      onSuccess?.()
      onClose()
    } catch {
      // El hook ya maneja el toast de error
    }
  }

  const handleClose = () => {
    reset()
    onClose()
  }

  const formatCurrency = (amount: number): string => {
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2
    }).format(amount)
  }

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto bg-pres-bg-card transition-colors">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-pres-text transition-colors">
            <CheckCircle className="w-5 h-5 text-green-600" />
            Confirmar Pago
          </DialogTitle>
          <DialogDescription>
            Confirme que el pago ha sido realizado. Puede cambiar el medio de pago si es necesario.
          </DialogDescription>
        </DialogHeader>

        {pp && (
          <>
            {/* Resumen del PP */}
            <div className="border rounded-lg p-4 bg-pres-bg-inset border-pres-border text-sm">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <span className="text-pres-text-secondary">Número PP:</span>
                  <div className="font-semibold text-pres-text">{pp.numero_pp}</div>
                </div>
                <div>
                  <span className="text-pres-text-secondary">Número OP:</span>
                  <div className="font-semibold text-pres-text">{pp.numero_op}</div>
                </div>
                <div className="col-span-2">
                  <span className="text-pres-text-secondary">Beneficiario:</span>
                  <div className="font-semibold text-pres-text">
                    {pp.beneficiario_nombre} · {pp.beneficiario_documento}
                  </div>
                </div>
                <div>
                  <span className="text-pres-text-secondary">Valor a Pagar:</span>
                  <div className={cn('font-semibold text-lg', pagoColors.text)}>
                    {formatCurrency(pp.valor_pago)}
                  </div>
                </div>
                <div>
                  <span className="text-pres-text-secondary">Medio actual:</span>
                  <div className="font-semibold text-pres-text">{LABELS_MEDIO_PAGO[pp.medio_pago]}</div>
                </div>
              </div>
            </div>

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">

              {/* Fila: fecha + comprobante */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <FechaHabilPicker
                    label="Fecha del Pago *"
                    value={watch('fecha_expedicion') || ''}
                    onChange={(val) => setValue('fecha_expedicion', val)}
                    soloHabiles={true}
                    error={errors.fecha_expedicion?.message}
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="numero_comprobante">Número de Comprobante</Label>
                  <Input
                    id="numero_comprobante"
                    placeholder="Ej: CE-2025-001"
                    {...register('numero_comprobante')}
                  />
                </div>
              </div>

              {/* ─── Sección: Medio de Pago (contingencia) ─────────────────── */}
              <div className="border rounded-lg p-4 border-pres-border space-y-3">
                <div className="flex items-center gap-2">
                  <h4 className="font-semibold text-sm text-pres-text">Medio de Pago</h4>
                  <span className="text-xs text-pres-text-secondary">
                    — modifique si el método original no está disponible
                  </span>
                </div>

                {/* Alerta visual cuando cambia el medio */}
                {cambioMedio && (
                  <Alert className="border-amber-300 bg-amber-50 dark:bg-amber-950/30">
                    <AlertTriangle className="h-4 w-4 text-amber-600" />
                    <AlertDescription className="text-amber-800 dark:text-amber-200 text-xs">
                      Está cambiando el medio de pago de{' '}
                      <strong>{LABELS_MEDIO_PAGO[pp.medio_pago]}</strong> a{' '}
                      <strong>{LABELS_MEDIO_PAGO[medioPagoSeleccionado!]}</strong>.
                      Asegúrese de completar los datos correspondientes.
                    </AlertDescription>
                  </Alert>
                )}

                <div className="grid grid-cols-2 gap-4">
                  {/* Selector de medio de pago */}
                  <div className="space-y-2">
                    <Label>Medio de Pago</Label>
                    <Controller
                      name="medio_pago"
                      control={control}
                      render={({ field }) => (
                        <Select value={field.value ?? ''} onValueChange={field.onChange}>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccionar medio…" />
                          </SelectTrigger>
                          <SelectContent>
                            {Object.values(MedioPago).map((m) => (
                              <SelectItem key={m} value={m}>
                                {LABELS_MEDIO_PAGO[m]}
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      )}
                    />
                  </div>

                  {/* Número de cheque (solo si CHEQUE) */}
                  {esCheque && (
                    <div className="space-y-2">
                      <Label htmlFor="numero_cheque">Número de Cheque *</Label>
                      <Input
                        id="numero_cheque"
                        placeholder="Ej: 00123456"
                        {...register('numero_cheque')}
                        className={errors.numero_cheque ? 'border-red-500' : ''}
                      />
                      {errors.numero_cheque && (
                        <p className="text-xs text-red-600">{errors.numero_cheque.message}</p>
                      )}
                    </div>
                  )}
                </div>

                {/* Banco + datos bancarios */}
                {(esCheque || esTransferencia) && (
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label>Banco {esTransferencia ? '*' : ''}</Label>
                      <Controller
                        name="banco"
                        control={control}
                        render={({ field }) => (
                          <Select value={field.value ?? ''} onValueChange={field.onChange}>
                            <SelectTrigger className={errors.banco ? 'border-red-500' : ''}>
                              <SelectValue placeholder="Seleccionar banco…" />
                            </SelectTrigger>
                            <SelectContent>
                              {BANCOS_COLOMBIA.map((b) => (
                                <SelectItem key={b} value={b}>{b}</SelectItem>
                              ))}
                            </SelectContent>
                          </Select>
                        )}
                      />
                      {errors.banco && (
                        <p className="text-xs text-red-600">{errors.banco.message}</p>
                      )}
                    </div>

                    {esTransferencia && (
                      <div className="space-y-2">
                        <Label>Tipo de Cuenta *</Label>
                        <Controller
                          name="tipo_cuenta"
                          control={control}
                          render={({ field }) => (
                            <Select value={field.value ?? ''} onValueChange={field.onChange}>
                              <SelectTrigger>
                                <SelectValue placeholder="Seleccionar…" />
                              </SelectTrigger>
                              <SelectContent>
                                <SelectItem value="AHORROS">Ahorros</SelectItem>
                                <SelectItem value="CORRIENTE">Corriente</SelectItem>
                              </SelectContent>
                            </Select>
                          )}
                        />
                      </div>
                    )}

                    <div className="space-y-2">
                      <Label htmlFor="numero_cuenta">Número de Cuenta {esTransferencia ? '*' : ''}</Label>
                      <Input
                        id="numero_cuenta"
                        placeholder="Ej: 123-456789-00"
                        {...register('numero_cuenta')}
                      />
                    </div>

                    <div className="space-y-2">
                      <Label htmlFor="titular_cuenta">Titular de la Cuenta</Label>
                      <Input
                        id="titular_cuenta"
                        placeholder="Nombre del titular"
                        {...register('titular_cuenta')}
                      />
                    </div>
                  </div>
                )}
              </div>

              {/* Observaciones */}
              <div className="space-y-2">
                <Label htmlFor="observaciones">Observaciones</Label>
                <Textarea
                  id="observaciones"
                  placeholder="Observaciones adicionales del pago…"
                  rows={2}
                  {...register('observaciones')}
                />
              </div>

              <DialogFooter>
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleClose}
                  disabled={confirmarPagoMutation.isPending}
                >
                  Cancelar
                </Button>
                <Button
                  type="submit"
                  className="bg-green-600 hover:bg-green-700"
                  disabled={confirmarPagoMutation.isPending}
                >
                  {confirmarPagoMutation.isPending ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Confirmando…
                    </>
                  ) : (
                    <>
                      <CheckCircle className="mr-2 h-4 w-4" />
                      Confirmar Pago
                    </>
                  )}
                </Button>
              </DialogFooter>
            </form>
          </>
        )}
      </DialogContent>
    </Dialog>
  )
}
