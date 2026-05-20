/**
 * Modal para registrar pago de una Orden de Pago No Presupuestal
 * Captura medio de pago, número de comprobante e información bancaria
 * Usa React Hook Form + Zod
 */
import React from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from '@/components/ui/dialog'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Loader2 } from 'lucide-react'
import { MedioPagoNP, LABELS_MEDIO_PAGO_NP } from '../types/pagos-no-presupuestales.types'
import type { OrdenPagoNoPresupuestal, PagarOrdenData } from '../types/pagos-no-presupuestales.types'

// ── Schema ─────────────────────────────────────────────────────────────

const pagarOrdenSchema = z.object({
  medio_pago: z.nativeEnum(
    // Zod nativeEnum no funciona con as const objects, usamos manual
    Object.fromEntries(Object.keys(MedioPagoNP).map((k) => [k, k])) as Record<string, string>,
    { required_error: 'Seleccione un medio de pago' },
  ).transform((val) => val as PagarOrdenData['medio_pago']),
  numero_comprobante: z.string().min(1, 'Número de comprobante requerido').max(50),
  banco: z.string().max(100).optional(),
  tipo_cuenta: z.enum(['AHORROS', 'CORRIENTE']).optional(),
  numero_cuenta: z.string().max(30).optional(),
  observaciones: z.string().max(500).optional(),
})

type PagarOrdenFormData = z.infer<typeof pagarOrdenSchema>

// ── Utilidades ─────────────────────────────────────────────────────────

const formatCurrency = (value: number): string =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(value)

// ── Props ──────────────────────────────────────────────────────────────

type PagarOrdenModalProps = {
  open: boolean
  onClose: () => void
  orden: OrdenPagoNoPresupuestal | null
  onPagar: (data: PagarOrdenData) => void
  isSubmitting: boolean
}

// ── Componente ─────────────────────────────────────────────────────────

export function PagarOrdenModal({
  open,
  onClose,
  orden,
  onPagar,
  isSubmitting,
}: PagarOrdenModalProps) {
  const form = useForm<PagarOrdenFormData>({
    resolver: zodResolver(pagarOrdenSchema),
    defaultValues: {
      medio_pago: undefined,
      numero_comprobante: '',
      banco: '',
      tipo_cuenta: undefined,
      numero_cuenta: '',
      observaciones: '',
    },
  })

  const medioPago = form.watch('medio_pago')
  const requiereBanco = medioPago === MedioPagoNP.TRANSFERENCIA || medioPago === MedioPagoNP.CONSIGNACION

  const handleSubmit = (data: PagarOrdenFormData) => {
    onPagar(data as PagarOrdenData)
  }

  if (!orden) return null

  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>Registrar Pago — {orden.numero_orden}</DialogTitle>
          <DialogDescription>
            Valor total: {formatCurrency(orden.valor_total)} · Beneficiario: {orden.beneficiario_nombre}
          </DialogDescription>
        </DialogHeader>

        <Form {...form}>
          <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
            {/* Medio de pago */}
            <FormField
              control={form.control}
              name="medio_pago"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Medio de Pago</FormLabel>
                  <Select onValueChange={field.onChange} value={field.value}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder="Seleccione medio de pago" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      {Object.entries(LABELS_MEDIO_PAGO_NP).map(([key, label]) => (
                        <SelectItem key={key} value={key}>
                          {label}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Número de comprobante */}
            <FormField
              control={form.control}
              name="numero_comprobante"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Número de Comprobante</FormLabel>
                  <FormControl>
                    <Input placeholder="Ej: CE-2026-001234" {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Campos bancarios (solo para transferencia/consignación) */}
            {requiereBanco && (
              <>
                <FormField
                  control={form.control}
                  name="banco"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Banco</FormLabel>
                      <FormControl>
                        <Input placeholder="Nombre del banco" {...field} />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <div className="grid grid-cols-2 gap-4">
                  <FormField
                    control={form.control}
                    name="tipo_cuenta"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Tipo de Cuenta</FormLabel>
                        <Select onValueChange={field.onChange} value={field.value}>
                          <FormControl>
                            <SelectTrigger>
                              <SelectValue placeholder="Tipo" />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            <SelectItem value="AHORROS">Ahorros</SelectItem>
                            <SelectItem value="CORRIENTE">Corriente</SelectItem>
                          </SelectContent>
                        </Select>
                        <FormMessage />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="numero_cuenta"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel>Número de Cuenta</FormLabel>
                        <FormControl>
                          <Input placeholder="Nº cuenta" {...field} />
                        </FormControl>
                        <FormMessage />
                      </FormItem>
                    )}
                  />
                </div>
              </>
            )}

            {/* Observaciones */}
            <FormField
              control={form.control}
              name="observaciones"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Observaciones (opcional)</FormLabel>
                  <FormControl>
                    <Textarea placeholder="Observaciones del pago..." rows={2} {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <DialogFooter>
              <Button type="button" variant="outline" onClick={onClose} disabled={isSubmitting}>
                Cancelar
              </Button>
              <Button type="submit" disabled={isSubmitting}>
                {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Confirmar Pago
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  )
}
