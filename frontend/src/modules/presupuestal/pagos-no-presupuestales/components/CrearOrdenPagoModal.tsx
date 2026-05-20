/**
 * Modal para crear Orden de Pago No Presupuestal
 * Selecciona deducciones acumuladas y crea la orden
 * Usa React Hook Form + Zod para validación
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
import { Textarea } from '@/components/ui/textarea'
import { Badge } from '@/components/ui/badge'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Loader2 } from 'lucide-react'
import { cn } from '@/lib/theme'
import {
  EstadoDeduccion,
  LABELS_TIPO_DEDUCCION,
} from '../types/pagos-no-presupuestales.types'
import type { DeduccionPresupuestal } from '../types/pagos-no-presupuestales.types'

// ── Schema ─────────────────────────────────────────────────────────────

const crearOrdenSchema = z.object({
  deduccion_ids: z.array(z.number()).min(1, 'Seleccione al menos una deducción'),
  observaciones: z.string().max(500, 'Máximo 500 caracteres').optional(),
})

type CrearOrdenFormData = z.infer<typeof crearOrdenSchema>

// ── Utilidades ─────────────────────────────────────────────────────────

const formatCurrency = (value: number): string =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(value)

// ── Props ──────────────────────────────────────────────────────────────

type CrearOrdenPagoModalProps = {
  open: boolean
  onClose: () => void
  deducciones: DeduccionPresupuestal[]
  onCrear: (data: CrearOrdenFormData) => void
  isSubmitting: boolean
}

// ── Componente ─────────────────────────────────────────────────────────

export function CrearOrdenPagoModal({
  open,
  onClose,
  deducciones,
  onCrear,
  isSubmitting,
}: CrearOrdenPagoModalProps) {
  const acumuladas = deducciones.filter((d) => d.estado === EstadoDeduccion.ACUMULADA)

  const form = useForm<CrearOrdenFormData>({
    resolver: zodResolver(crearOrdenSchema),
    defaultValues: {
      deduccion_ids: [],
      observaciones: '',
    },
  })

  const selectedIds = form.watch('deduccion_ids')

  const toggleDeduccion = (id: number) => {
    const current = form.getValues('deduccion_ids')
    const next = current.includes(id)
      ? current.filter((i) => i !== id)
      : [...current, id]
    form.setValue('deduccion_ids', next, { shouldValidate: true })
  }

  const toggleTodas = () => {
    if (selectedIds.length === acumuladas.length) {
      form.setValue('deduccion_ids', [], { shouldValidate: true })
    } else {
      form.setValue('deduccion_ids', acumuladas.map((d) => d.id), { shouldValidate: true })
    }
  }

  const totalSeleccionado = acumuladas
    .filter((d) => selectedIds.includes(d.id))
    .reduce((sum, d) => sum + d.valor, 0)

  const handleSubmit = (data: CrearOrdenFormData) => {
    onCrear(data)
  }

  return (
    <Dialog open={open} onOpenChange={(v) => !v && onClose()}>
      <DialogContent className="max-w-3xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Crear Orden de Pago No Presupuestal</DialogTitle>
          <DialogDescription>
            Seleccione las deducciones acumuladas para generar la orden de pago.
          </DialogDescription>
        </DialogHeader>

        <Form {...form}>
          <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
            {/* Tabla de deducciones acumuladas */}
            <FormField
              control={form.control}
              name="deduccion_ids"
              render={() => (
                <FormItem>
                  <FormLabel>Deducciones acumuladas</FormLabel>
                  <FormControl>
                    <div className="rounded-md border max-h-[300px] overflow-y-auto">
                      <Table>
                        <TableHeader>
                          <TableRow>
                            <TableHead className="w-[40px]">
                              <Checkbox
                                checked={acumuladas.length > 0 && selectedIds.length === acumuladas.length}
                                onCheckedChange={toggleTodas}
                              />
                            </TableHead>
                            <TableHead>Pago Origen</TableHead>
                            <TableHead>Tipo</TableHead>
                            <TableHead>Concepto</TableHead>
                            <TableHead className="text-right">Valor</TableHead>
                            <TableHead>Beneficiario</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {acumuladas.length === 0 ? (
                            <TableRow>
                              <TableCell colSpan={6} className="h-16 text-center text-muted-foreground">
                                No hay deducciones acumuladas disponibles
                              </TableCell>
                            </TableRow>
                          ) : (
                            acumuladas.map((d) => (
                              <TableRow
                                key={d.id}
                                className={cn(
                                  'cursor-pointer',
                                  selectedIds.includes(d.id) && 'bg-muted/50',
                                )}
                                onClick={() => toggleDeduccion(d.id)}
                              >
                                <TableCell>
                                  <Checkbox
                                    checked={selectedIds.includes(d.id)}
                                    onCheckedChange={() => toggleDeduccion(d.id)}
                                  />
                                </TableCell>
                                <TableCell className="font-medium">{d.pago_origen_numero}</TableCell>
                                <TableCell>
                                  <Badge variant="outline" className="text-xs">
                                    {LABELS_TIPO_DEDUCCION[d.tipo_deduccion]}
                                  </Badge>
                                </TableCell>
                                <TableCell className="max-w-[160px] truncate">{d.concepto}</TableCell>
                                <TableCell className="text-right tabular-nums">
                                  {formatCurrency(d.valor)}
                                </TableCell>
                                <TableCell className="max-w-[140px] truncate">
                                  {d.beneficiario_destino_nombre}
                                </TableCell>
                              </TableRow>
                            ))
                          )}
                        </TableBody>
                      </Table>
                    </div>
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Total */}
            {selectedIds.length > 0 && (
              <div className="flex items-center justify-between rounded-lg bg-muted/50 px-4 py-3">
                <span className="text-sm font-medium">
                  {selectedIds.length} deducción(es) seleccionada(s)
                </span>
                <span className="text-lg font-bold">{formatCurrency(totalSeleccionado)}</span>
              </div>
            )}

            {/* Observaciones */}
            <FormField
              control={form.control}
              name="observaciones"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Observaciones (opcional)</FormLabel>
                  <FormControl>
                    <Textarea
                      placeholder="Observaciones adicionales para la orden de pago..."
                      rows={3}
                      {...field}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            <DialogFooter>
              <Button type="button" variant="outline" onClick={onClose} disabled={isSubmitting}>
                Cancelar
              </Button>
              <Button type="submit" disabled={isSubmitting || selectedIds.length === 0}>
                {isSubmitting && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Crear Orden de Pago
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  )
}
