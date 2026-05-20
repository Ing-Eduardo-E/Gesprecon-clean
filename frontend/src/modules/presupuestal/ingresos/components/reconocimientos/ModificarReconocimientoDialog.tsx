/**
 * Diálogo para modificar (adición/reducción) un reconocimiento de ingreso
 * Mantiene historial completo de modificaciones para auditoría
 */

import React, { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import * as z from 'zod'
import { formatISODate } from '@/utils/dateUtils'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Button } from '@/components/ui/button'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { 
  TrendingUp, 
  TrendingDown, 
  Edit3, 
  History, 
  CheckCircle2, 
  AlertCircle,
  Calendar,
  FileText,
  Loader2
} from 'lucide-react'
import { toast } from 'sonner'
import { toISODateString } from '@/utils/dateUtils'
import { useModificarReconocimiento, useHistorialModificaciones } from '../../hooks'
import type { IngresoReconocidoList, TipoModificacionReconocimiento, ModificacionReconocimiento } from '../../types'
import { FechaHabilPicker } from '@/modules/configuracion'
import { logger } from '@/utils/logger'

// Schema de validación
const TIPOS_MODIFICACION = ['ADICION', 'REDUCCION'] as const
const modificarSchema = z.object({
  tipo: z.enum(TIPOS_MODIFICACION, { message: 'Seleccione el tipo de modificación' }),
  valor_modificacion: z
    .number()
    .positive('El valor debe ser positivo')
    .min(1, 'El valor mínimo es $1'),
  fecha_modificacion: z.string().min(1, 'La fecha es requerida'),
  justificacion: z.string().min(10, 'La justificación debe tener al menos 10 caracteres'),
  documento_soporte: z.string().optional(),
})

type FormValues = z.infer<typeof modificarSchema>

interface ModificarReconocimientoDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  reconocimiento: IngresoReconocidoList | null
  onSuccess?: () => void
}

export const ModificarReconocimientoDialog: React.FC<ModificarReconocimientoDialogProps> = ({
  open,
  onOpenChange,
  reconocimiento,
  onSuccess,
}) => {
  const [activeTab, setActiveTab] = useState('modificar')
  const modificarMutation = useModificarReconocimiento()
  
  // Query para el historial (solo cuando se abre el tab)
  const { 
    data: historialData, 
    isLoading: historialLoading,
    refetch: refetchHistorial,
  } = useHistorialModificaciones(reconocimiento?.id ?? 0, open && !!reconocimiento)

  const form = useForm<FormValues>({
    resolver: zodResolver(modificarSchema),
    defaultValues: {
      tipo: 'ADICION',
      valor_modificacion: 0,
      fecha_modificacion: toISODateString(new Date())!,
      justificacion: '',
      documento_soporte: '',
    },
  })

  // Reset form cuando se abre el diálogo
  useEffect(() => {
    if (open) {
      form.reset({
        tipo: 'ADICION',
        valor_modificacion: 0,
        fecha_modificacion: toISODateString(new Date())!,
        justificacion: '',
        documento_soporte: '',
      })
      setActiveTab('modificar')
    }
  }, [open, form])

  const formatCurrency = (value: string | number) => {
    const numValue = typeof value === 'string' ? parseFloat(value) : value
    return new Intl.NumberFormat('es-CO', {
      style: 'currency',
      currency: 'COP',
      minimumFractionDigits: 2,
    }).format(numValue)
  }

  const formatDate = (dateString: string) => {
    return formatISODate(dateString, {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    })
  }

  const handleSubmit = async (values: FormValues) => {
    if (!reconocimiento) return

    try {
      await modificarMutation.mutateAsync({
        id: reconocimiento.id,
        dto: {
          tipo: values.tipo as TipoModificacionReconocimiento,
          valor_modificacion: values.valor_modificacion,
          fecha_modificacion: values.fecha_modificacion,
          justificacion: values.justificacion,
          documento_soporte: values.documento_soporte || undefined,
        },
      })

      const tipoLabel = values.tipo === 'ADICION' ? 'Adición' : 'Reducción'
      toast.success(`${tipoLabel} aplicada exitosamente`, {
        description: `${reconocimiento.numero_reconocimiento} modificado por ${formatCurrency(values.valor_modificacion)}`,
        duration: 5000,
      })

      refetchHistorial()
      onSuccess?.()
      onOpenChange(false)
    } catch (error) {
      logger.error('Error al modificar reconocimiento:', error)
      toast.error('Error al modificar reconocimiento', {
        description: error instanceof Error ? error.message : 'Por favor, intente nuevamente',
        duration: 5000,
      })
    }
  }

  const watchTipo = form.watch('tipo')
  const watchValor = form.watch('valor_modificacion')
  
  // Calcular nuevo valor proyectado
  const valorActual = reconocimiento ? parseFloat(reconocimiento.valor_reconocido) : 0
  const valorRecaudado = reconocimiento ? parseFloat(reconocimiento.valor_recaudado) : 0
  const valorModificacion = watchValor || 0
  const nuevoValor = watchTipo === 'ADICION' 
    ? valorActual + valorModificacion
    : valorActual - valorModificacion

  // Validar que reducción no sea mayor que el saldo
  const saldoDisponible = valorActual - valorRecaudado
  const reduccionInvalida = watchTipo === 'REDUCCION' && valorModificacion > saldoDisponible

  if (!reconocimiento) return null

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Edit3 className="h-5 w-5" />
            Modificar Reconocimiento
          </DialogTitle>
          <DialogDescription>
            {reconocimiento.numero_reconocimiento} - {reconocimiento.tercero_nombre}
          </DialogDescription>
        </DialogHeader>

        {/* Info del reconocimiento actual */}
        <div className="grid grid-cols-3 gap-4 p-4 bg-muted/50 rounded-lg">
          <div>
            <div className="text-sm text-muted-foreground">Valor Actual</div>
            <div className="text-lg font-bold">{formatCurrency(reconocimiento.valor_reconocido)}</div>
          </div>
          <div>
            <div className="text-sm text-muted-foreground">Recaudado</div>
            <div className="text-lg font-bold text-green-600">{formatCurrency(reconocimiento.valor_recaudado)}</div>
          </div>
          <div>
            <div className="text-sm text-muted-foreground">Saldo Pendiente</div>
            <div className="text-lg font-bold text-blue-600">{formatCurrency(reconocimiento.saldo_por_recaudar)}</div>
          </div>
        </div>

        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="modificar" className="flex items-center gap-2">
              <Edit3 className="h-4 w-4" />
              Modificar
            </TabsTrigger>
            <TabsTrigger value="historial" className="flex items-center gap-2">
              <History className="h-4 w-4" />
              Historial
              {reconocimiento.tiene_modificaciones && (
                <Badge variant="secondary" className="ml-1">
                  {historialData?.cantidad_modificaciones ?? '...'}
                </Badge>
              )}
            </TabsTrigger>
          </TabsList>

          <TabsContent value="modificar" className="space-y-4 mt-4">
            <Form {...form}>
              <form onSubmit={form.handleSubmit(handleSubmit)} className="space-y-4">
                {/* Tipo de modificación */}
                <FormField
                  control={form.control}
                  name="tipo"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Tipo de Modificación</FormLabel>
                      <Select onValueChange={field.onChange} defaultValue={field.value}>
                        <FormControl>
                          <SelectTrigger>
                            <SelectValue placeholder="Seleccione el tipo" />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          <SelectItem value="ADICION">
                            <div className="flex items-center gap-2">
                              <TrendingUp className="h-4 w-4 text-green-600" />
                              Adición (Incremento)
                            </div>
                          </SelectItem>
                          <SelectItem value="REDUCCION">
                            <div className="flex items-center gap-2">
                              <TrendingDown className="h-4 w-4 text-red-600" />
                              Reducción (Disminución)
                            </div>
                          </SelectItem>
                        </SelectContent>
                      </Select>
                      <FormDescription>
                        {watchTipo === 'ADICION' 
                          ? 'Incrementa el valor del reconocimiento (ej: presupuesto adicional)'
                          : 'Reduce el valor del reconocimiento (máximo: saldo pendiente)'}
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Valor de modificación */}
                <FormField
                  control={form.control}
                  name="valor_modificacion"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Valor de la Modificación</FormLabel>
                      <FormControl>
                        <Input
                          type="number"
                          min="1"
                          step="1"
                          placeholder="Ingrese el valor"
                          value={field.value ?? 0}
                          onChange={(e) => {
                            const nextValue = e.target.valueAsNumber
                            field.onChange(Number.isFinite(nextValue) ? nextValue : 0)
                          }}
                        />
                      </FormControl>
                      {watchTipo === 'REDUCCION' && (
                        <FormDescription>
                          Máximo reducción: {formatCurrency(saldoDisponible)} (saldo pendiente)
                        </FormDescription>
                      )}
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Alerta de reducción inválida */}
                {reduccionInvalida && (
                  <Alert variant="destructive">
                    <AlertCircle className="h-4 w-4" />
                    <AlertDescription>
                      No puede reducir más del saldo pendiente ({formatCurrency(saldoDisponible)}).
                      Ya se ha recaudado {formatCurrency(valorRecaudado)}.
                    </AlertDescription>
                  </Alert>
                )}

                {/* Previsualización del nuevo valor */}
                {valorModificacion > 0 && !reduccionInvalida && (
                  <Alert>
                    <CheckCircle2 className="h-4 w-4" />
                    <AlertDescription>
                      <div className="flex items-center gap-2">
                        <span>Nuevo valor reconocido:</span>
                        <span className="font-bold text-lg">{formatCurrency(nuevoValor)}</span>
                        <Badge variant={watchTipo === 'ADICION' ? 'default' : 'secondary'}>
                          {watchTipo === 'ADICION' ? '+' : '-'}{formatCurrency(valorModificacion)}
                        </Badge>
                      </div>
                    </AlertDescription>
                  </Alert>
                )}

                {/* Fecha de modificación */}
                <FormField
                  control={form.control}
                  name="fecha_modificacion"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="flex items-center gap-2">
                        <Calendar className="h-4 w-4" />
                        Fecha de Modificación
                      </FormLabel>
                      <FormControl>
                        <FechaHabilPicker
                          value={field.value || ''}
                          onChange={field.onChange}
                          soloHabiles={true}
                        />
                      </FormControl>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Justificación */}
                <FormField
                  control={form.control}
                  name="justificacion"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Justificación</FormLabel>
                      <FormControl>
                        <Textarea
                          placeholder="Ej: Incremento presupuestal por Resolución No. XXX del XX/XX/XXXX"
                          className="min-h-[80px]"
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>
                        Explique el motivo de la modificación (mínimo 10 caracteres)
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                {/* Documento soporte */}
                <FormField
                  control={form.control}
                  name="documento_soporte"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className="flex items-center gap-2">
                        <FileText className="h-4 w-4" />
                        Documento Soporte (Opcional)
                      </FormLabel>
                      <FormControl>
                        <Input
                          placeholder="Ej: Resolución No. 001-2025"
                          {...field}
                        />
                      </FormControl>
                      <FormDescription>
                        Número de resolución o documento que autoriza la modificación
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <DialogFooter>
                  <Button 
                    type="button" 
                    variant="outline" 
                    onClick={() => onOpenChange(false)}
                    disabled={modificarMutation.isPending}
                  >
                    Cancelar
                  </Button>
                  <Button 
                    type="submit" 
                    disabled={modificarMutation.isPending || reduccionInvalida}
                  >
                    {modificarMutation.isPending ? (
                      <>
                        <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                        Aplicando...
                      </>
                    ) : watchTipo === 'ADICION' ? (
                      <>
                        <TrendingUp className="h-4 w-4 mr-2" />
                        Aplicar Adición
                      </>
                    ) : (
                      <>
                        <TrendingDown className="h-4 w-4 mr-2" />
                        Aplicar Reducción
                      </>
                    )}
                  </Button>
                </DialogFooter>
              </form>
            </Form>
          </TabsContent>

          <TabsContent value="historial" className="space-y-4 mt-4">
            {historialLoading ? (
              <div className="flex items-center justify-center py-8">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                <span className="ml-2 text-muted-foreground">Cargando historial...</span>
              </div>
            ) : !historialData || historialData.modificaciones.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <History className="h-12 w-12 mx-auto mb-2 opacity-50" />
                <p>Este reconocimiento no tiene modificaciones registradas</p>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Resumen */}
                <div className="grid grid-cols-2 gap-4 p-4 bg-muted/50 rounded-lg">
                  <div>
                    <div className="text-sm text-muted-foreground">Valor Original</div>
                    <div className="text-lg font-bold">{formatCurrency(historialData.valor_original)}</div>
                  </div>
                  <div>
                    <div className="text-sm text-muted-foreground">Total Modificaciones</div>
                    <div className={`text-lg font-bold ${parseFloat(historialData.total_modificaciones) >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                      {parseFloat(historialData.total_modificaciones) >= 0 ? '+' : ''}{formatCurrency(historialData.total_modificaciones)}
                    </div>
                  </div>
                </div>

                {/* Lista de modificaciones */}
                <div className="space-y-2">
                  <h4 className="text-sm font-medium">
                    Modificaciones ({historialData.cantidad_modificaciones})
                  </h4>
                  <div className="space-y-2 max-h-64 overflow-y-auto">
                    {historialData.modificaciones.map((mod: ModificacionReconocimiento) => (
                      <div
                        key={mod.id}
                        className="p-3 border rounded-lg space-y-2"
                      >
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-sm">{mod.numero_modificacion}</span>
                            <Badge variant={mod.tipo === 'ADICION' ? 'default' : 'secondary'}>
                              {mod.tipo === 'ADICION' ? (
                                <><TrendingUp className="h-3 w-3 mr-1" /> Adición</>
                              ) : (
                                <><TrendingDown className="h-3 w-3 mr-1" /> Reducción</>
                              )}
                            </Badge>
                          </div>
                          <span className={`font-bold ${mod.tipo === 'ADICION' ? 'text-green-600' : 'text-red-600'}`}>
                            {mod.tipo === 'ADICION' ? '+' : '-'}{formatCurrency(mod.valor_modificacion)}
                          </span>
                        </div>
                        <div className="text-sm text-muted-foreground">
                          {formatCurrency(mod.valor_anterior)} → {formatCurrency(mod.valor_nuevo)}
                        </div>
                        <div className="text-sm">{mod.justificacion}</div>
                        {mod.documento_soporte && (
                          <div className="text-xs text-muted-foreground flex items-center gap-1">
                            <FileText className="h-3 w-3" />
                            {mod.documento_soporte}
                          </div>
                        )}
                        <div className="text-xs text-muted-foreground flex items-center justify-between">
                          <span>{formatDate(mod.fecha_modificacion)}</span>
                          <span>Por: {mod.modificado_por}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  )
}
