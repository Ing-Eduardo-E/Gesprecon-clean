/**
 * Formulario para Registrar un Recaudo de Ingreso
 * Permite registrar el pago recibido contra un reconocimiento pendiente
 *
 * MEJORADO: Ahora incluye selector de reconocimientos pendientes de recaudo
 */
import React, { useState, useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { format } from 'date-fns'
import { es } from 'date-fns/locale'
import { Button } from '@/components/ui/button'
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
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
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from '@/components/ui/command'
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover'
import { Calendar } from '@/components/ui/calendar'
import { CalendarIcon, Loader2, AlertCircle, X, DollarSign, Check, ChevronsUpDown, FileText, User } from 'lucide-react'
import { Alert, AlertDescription } from '@/components/ui/alert'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { toast } from 'sonner'
import { toISODateString } from '@/utils/dateUtils'
import { MedioPago } from '../../types/enums'
import type { RegistrarRecaudoDTO } from '../../types/ingreso-recaudado.types'
import type { IngresoReconocidoList } from '../../types/ingreso-reconocido.types'
import { useRegistrarRecaudo } from '../../hooks/useRegistrarRecaudo'
import { useReconocimientosIngresos } from '../../hooks/useReconocimientosIngresos'
import { cn } from '@/lib/theme'
import { logger } from '@/utils/logger'

interface RegistrarRecaudoFormProps {
  onClose: () => void
  onSuccess?: () => void
  reconocimiento_id?: number
}

// Schema de validación
const registrarRecaudoSchema = z.object({
  reconocimiento: z.number().min(1, 'Debe seleccionar un reconocimiento válido'),
  valor_recaudado: z.string()
    .min(1, 'El valor recaudado es obligatorio')
    .refine((val) => !isNaN(parseFloat(val)) && parseFloat(val) > 0, {
      message: 'El valor debe ser mayor a 0',
    }),
  medio_pago: z.enum(MedioPago, { message: 'Debe seleccionar un medio de pago' }),
  fecha_recaudo: z.string().min(1, 'La fecha de recaudo es obligatoria'),
  banco: z.string().optional(),
  numero_transaccion: z.string().optional(),
  numero_cuenta: z.string().optional(),
  observaciones: z.string().optional(),
})

type RegistrarRecaudoFormData = z.infer<typeof registrarRecaudoSchema>

// Función para formatear valores monetarios
const formatCurrency = (value: string | number) => {
  const numValue = typeof value === 'string' ? parseFloat(value) : value
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
  }).format(numValue)
}

// Componente separado para el input de fecha con calendario
// Esto permite usar useState correctamente fuera de callbacks
interface FechaRecaudoInputProps {
  value: Date | undefined
  onChange: (date: Date | undefined) => void
}

function FechaRecaudoInput({ value, onChange }: FechaRecaudoInputProps) {
  const [inputValue, setInputValue] = useState(
    value ? format(value, 'dd-MM-yyyy') : ''
  )
  const [openCalendar, setOpenCalendar] = useState(false)

  // Sincronizar inputValue cuando cambia el value externo
  useEffect(() => {
    setInputValue(value ? format(value, 'dd-MM-yyyy') : '')
  }, [value])

  // Parsear fecha desde texto dd-MM-yyyy
  const parseManualDate = (text: string): Date | null => {
    const match = text.match(/^(\d{2})-(\d{2})-(\d{4})$/)
    if (match) {
      const [, day, month, year] = match
      const date = new Date(parseInt(year), parseInt(month) - 1, parseInt(day))
      if (!isNaN(date.getTime()) && date <= new Date()) {
        return date
      }
    }
    return null
  }

  // Cuando cambia el input manual
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const text = e.target.value
    setInputValue(text)

    // Intentar parsear la fecha
    const parsed = parseManualDate(text)
    if (parsed) {
      onChange(parsed)
    }
  }

  // Cuando se selecciona del calendario
  const handleCalendarSelect = (date: Date | undefined) => {
    if (date) {
      onChange(date)
      setInputValue(format(date, 'dd-MM-yyyy'))
      setOpenCalendar(false)
    }
  }

  return (
    <FormItem className="flex flex-col">
      <FormLabel>Fecha de Recaudo *</FormLabel>
      <div className="flex gap-2">
        <FormControl>
          <Input
            placeholder="dd-MM-aaaa"
            value={inputValue}
            onChange={handleInputChange}
            className="flex-1"
          />
        </FormControl>
        <Popover open={openCalendar} onOpenChange={setOpenCalendar}>
          <PopoverTrigger asChild>
            <Button type="button" variant="outline" size="icon">
              <CalendarIcon className="h-4 w-4" />
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-auto p-0" align="start">
            <Calendar
              mode="single"
              selected={value}
              onSelect={handleCalendarSelect}
              disabled={(date) => date > new Date() || date < new Date('1900-01-01')}
              initialFocus
            />
          </PopoverContent>
        </Popover>
      </div>
      <FormMessage />
    </FormItem>
  )
}

export const RegistrarRecaudoForm: React.FC<RegistrarRecaudoFormProps> = ({
  onClose,
  onSuccess,
  reconocimiento_id,
}) => {
  const registrarRecaudoMutation = useRegistrarRecaudo()
  
  // Cargar reconocimientos pendientes de recaudo
  const { data: reconocimientos, isLoading: loadingReconocimientos } = useReconocimientosIngresos()
  
  // Estado para el selector de reconocimiento
  const [openSelector, setOpenSelector] = useState(false)
  const [reconocimientoSeleccionado, setReconocimientoSeleccionado] = useState<IngresoReconocidoList | null>(null)

  const form = useForm<RegistrarRecaudoFormData>({
    resolver: zodResolver(registrarRecaudoSchema),
    defaultValues: {
      reconocimiento: reconocimiento_id || 0,
      valor_recaudado: '',
      medio_pago: undefined,
      fecha_recaudo: toISODateString(new Date())!,
      banco: '',
      numero_transaccion: '',
      numero_cuenta: '',
      observaciones: '',
    },
  })

  // Filtrar solo reconocimientos con saldo pendiente
  const reconocimientosPendientes = reconocimientos?.filter(
    (rec) => parseFloat(rec.saldo_por_recaudar) > 0 && rec.puede_recaudarse
  ) || []

  // Efecto para preseleccionar si viene con reconocimiento_id
  useEffect(() => {
    if (reconocimiento_id && reconocimientos) {
      const rec = reconocimientos.find(r => r.id === reconocimiento_id)
      if (rec) {
        setReconocimientoSeleccionado(rec)
        form.setValue('reconocimiento', rec.id)
      }
    }
  }, [reconocimiento_id, reconocimientos, form])

  // Cuando se selecciona un reconocimiento, actualizar el form
  const handleSelectReconocimiento = (rec: IngresoReconocidoList) => {
    setReconocimientoSeleccionado(rec)
    form.setValue('reconocimiento', rec.id)
    // Sugerir el saldo pendiente como valor a recaudar
    form.setValue('valor_recaudado', rec.saldo_por_recaudar)
    setOpenSelector(false)
  }

  const medioPagoSeleccionado = form.watch('medio_pago')

  // Lista completa de bancos vigilados en Colombia (Superintendencia Financiera)
  const BANCOS_COLOMBIA = [
    'Bancolombia',
    'Banco de Bogotá',
    'Banco Davivienda',
    'BBVA Colombia',
    'Banco Popular',
    'Banco Colpatria',
    'Banco GNB Sudameris',
    'Banco de Occidente',
    'Banco Caja Social',
    'Banco Agrario de Colombia',
    'Banco AV Villas',
    'Banco Pichincha',
    'Banco Cooperativo Coopcentral',
    'Banco Serfinanza',
    'Bancamía',
    'Banco Mundo Mujer',
    'Banco W',
    'Banco Falabella',
    'Banco Finandina',
    'Banco Santander de Negocios Colombia',
    'Banco J.P. Morgan Colombia',
    'Banco Itaú',
    'Scotiabank Colpatria',
    'Banco Credifinanciera',
    'Banco Multibank',
    'BNP Paribas Colombia',
    'Citibank Colombia',
    'Confiar Cooperativa Financiera',
    'Coofinep Cooperativa Financiera',
    'Cotrafa Cooperativa Financiera',
    'Daviplata',
    'Nequi',
    'Lulo Bank',
    'Rappipay',
    'Nu Colombia',
    'Otro',
  ].sort()

  // Determinar si se requieren campos bancarios
  const MEDIOS_BANCARIOS: readonly MedioPago[] = [
    MedioPago.TRANSFERENCIA,
    MedioPago.CHEQUE,
    MedioPago.PSE,
    MedioPago.CONSIGNACION,
  ]
  const requiereDatosBancarios = !!medioPagoSeleccionado && MEDIOS_BANCARIOS.includes(medioPagoSeleccionado)

  // Función de submit correcta usando react-hook-form
  const onSubmit = async (data: RegistrarRecaudoFormData) => {
    try {
      // Validar que el valor no exceda el saldo pendiente
      if (reconocimientoSeleccionado) {
        const valorRecaudar = parseFloat(data.valor_recaudado)
        const saldoPendiente = parseFloat(reconocimientoSeleccionado.saldo_por_recaudar)
        if (valorRecaudar > saldoPendiente) {
          toast.error('Valor excede el saldo pendiente', {
            description: `El saldo por recaudar es ${formatCurrency(saldoPendiente)}`,
          })
          return
        }
      }

      // Preparar el DTO para enviar al backend
      const dto: RegistrarRecaudoDTO = {
        reconocimiento_id: data.reconocimiento,
        valor_recaudado: parseFloat(data.valor_recaudado),
        medio_pago: data.medio_pago,
        fecha_recaudo: data.fecha_recaudo,
        banco: data.banco || undefined,
        numero_transaccion: data.numero_transaccion || undefined,
        numero_cuenta: data.numero_cuenta || undefined,
        observaciones: data.observaciones || undefined,
      }

      await registrarRecaudoMutation.mutateAsync(dto)
      
      toast.success('Recaudo registrado exitosamente', {
        description: `Valor recaudado: ${formatCurrency(parseFloat(data.valor_recaudado))}`,
        duration: 5000,
      })
      
      onSuccess?.()
      onClose()
    } catch (error) {
      logger.error('Error al registrar recaudo:', error)
      
      toast.error('Error al registrar recaudo', {
        description: error instanceof Error ? error.message : 'Por favor, intente nuevamente',
        duration: 5000,
      })
    }
  }

  return (
    <Card className="w-full bg-pres-bg">
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle className="flex items-center gap-2">
          <DollarSign className="h-5 w-5" />
          Registrar Recaudo
        </CardTitle>
        <Button variant="ghost" size="sm" onClick={onClose}>
          <X className="h-4 w-4" />
        </Button>
      </CardHeader>
      <CardContent>
        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
            {registrarRecaudoMutation.isError && (
              <Alert variant="destructive">
                <AlertCircle className="h-4 w-4" />
                <AlertDescription>
                  {registrarRecaudoMutation.error instanceof Error
                    ? registrarRecaudoMutation.error.message
                    : 'Error al registrar el recaudo. Por favor, intente nuevamente.'}
                </AlertDescription>
              </Alert>
            )}

            {/* Selector de Reconocimiento Pendiente */}
            <FormField
              control={form.control}
              name="reconocimiento"
              render={({ field }) => (
                <FormItem className="flex flex-col">
                  <FormLabel>Reconocimiento Pendiente *</FormLabel>
                  <Popover open={openSelector} onOpenChange={setOpenSelector}>
                    <PopoverTrigger asChild>
                      <FormControl>
                        <Button
                          variant="outline"
                          role="combobox"
                          aria-expanded={openSelector}
                          aria-controls="reconocimiento-selector-list"
                          className={cn(
                            "w-full justify-between h-auto min-h-[2.5rem] py-2",
                            !reconocimientoSeleccionado && "text-muted-foreground"
                          )}
                          disabled={!!reconocimiento_id}
                        >
                          {reconocimientoSeleccionado ? (
                            <div className="flex flex-col items-start text-left">
                              <div className="flex items-center gap-2">
                                <FileText className="h-4 w-4" />
                                <span className="font-medium">{reconocimientoSeleccionado.numero_reconocimiento}</span>
                                <Badge variant={reconocimientoSeleccionado.esta_vencido ? "destructive" : "secondary"}>
                                  {reconocimientoSeleccionado.esta_vencido ? "Vencido" : "Vigente"}
                                </Badge>
                              </div>
                              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                                <User className="h-3 w-3" />
                                <span>{reconocimientoSeleccionado.tercero_nombre}</span>
                                <span>•</span>
                                <span className="font-medium text-primary">
                                  Pendiente: {formatCurrency(reconocimientoSeleccionado.saldo_por_recaudar)}
                                </span>
                              </div>
                            </div>
                          ) : (
                            <span>Seleccionar reconocimiento pendiente...</span>
                          )}
                          <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
                        </Button>
                      </FormControl>
                    </PopoverTrigger>
                    <PopoverContent id="reconocimiento-selector-list" className="w-[500px] p-0" align="start">
                      <Command>
                        <CommandInput placeholder="Buscar por número, deudor o NIT..." />
                        <CommandList>
                          <CommandEmpty>
                            {loadingReconocimientos ? (
                              <div className="flex items-center justify-center py-6">
                                <Loader2 className="h-4 w-4 animate-spin mr-2" />
                                Cargando reconocimientos...
                              </div>
                            ) : (
                              "No hay reconocimientos pendientes de recaudo"
                            )}
                          </CommandEmpty>
                          <CommandGroup heading="Reconocimientos Pendientes">
                            {reconocimientosPendientes.map((rec) => (
                              <CommandItem
                                key={rec.id}
                                value={`${rec.numero_reconocimiento} ${rec.tercero_nombre} ${rec.tercero_nit}`}
                                onSelect={() => handleSelectReconocimiento(rec)}
                                className="flex flex-col items-start py-3"
                              >
                                <div className="flex items-center w-full">
                                  <Check
                                    className={cn(
                                      "mr-2 h-4 w-4",
                                      reconocimientoSeleccionado?.id === rec.id
                                        ? "opacity-100"
                                        : "opacity-0"
                                    )}
                                  />
                                  <div className="flex-1">
                                    <div className="flex items-center justify-between">
                                      <span className="font-medium">{rec.numero_reconocimiento}</span>
                                      <Badge variant={rec.esta_vencido ? "destructive" : "outline"} className="ml-2">
                                        {rec.esta_vencido ? `Vencido ${rec.dias_vencidos}d` : "Vigente"}
                                      </Badge>
                                    </div>
                                    <div className="text-sm text-muted-foreground mt-1">
                                      <span className="font-medium">{rec.tercero_nombre}</span>
                                      <span className="mx-1">•</span>
                                      <span>{rec.tercero_nit}</span>
                                    </div>
                                    <div className="flex justify-between text-sm mt-1">
                                      <span>Reconocido: {formatCurrency(rec.valor_reconocido)}</span>
                                      <span className="text-primary font-medium">
                                        Pendiente: {formatCurrency(rec.saldo_por_recaudar)}
                                      </span>
                                    </div>
                                  </div>
                                </div>
                              </CommandItem>
                            ))}
                          </CommandGroup>
                        </CommandList>
                      </Command>
                    </PopoverContent>
                  </Popover>
                  <FormDescription>
                    Seleccione el reconocimiento de ingreso al que aplicará este recaudo
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Información del reconocimiento seleccionado */}
            {reconocimientoSeleccionado && (
              <Alert>
                <FileText className="h-4 w-4" />
                <AlertDescription>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-2">
                    <div>
                      <span className="text-xs text-muted-foreground">Rubro</span>
                      <p className="text-sm font-medium">{reconocimientoSeleccionado.rubro_codigo}</p>
                    </div>
                    <div>
                      <span className="text-xs text-muted-foreground">Valor Reconocido</span>
                      <p className="text-sm font-medium">{formatCurrency(reconocimientoSeleccionado.valor_reconocido)}</p>
                    </div>
                    <div>
                      <span className="text-xs text-muted-foreground">Ya Recaudado</span>
                      <p className="text-sm font-medium text-green-600">{formatCurrency(reconocimientoSeleccionado.valor_recaudado)}</p>
                    </div>
                    <div>
                      <span className="text-xs text-muted-foreground">Saldo Pendiente</span>
                      <p className="text-sm font-medium text-primary">{formatCurrency(reconocimientoSeleccionado.saldo_por_recaudar)}</p>
                    </div>
                  </div>
                </AlertDescription>
              </Alert>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">

          {/* Valor Recaudado */}
          <FormField
            control={form.control}
            name="valor_recaudado"
            render={({ field }) => (
              <FormItem>
                <FormLabel>Valor Recaudado *</FormLabel>
                <FormControl>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="0.00"
                    {...field}
                  />
                </FormControl>
                <FormDescription>Monto recibido en COP</FormDescription>
                <FormMessage />
              </FormItem>
            )}
          />

          {/* Fecha de Recaudo - Input manual + Calendario */}
          <FormField
            control={form.control}
            name="fecha_recaudo"
            render={({ field }) => (
              <FormItem className="flex flex-col">
                <FormLabel>Fecha de Recaudo *</FormLabel>
                <FormControl>
                  <FechaRecaudoInput
                    value={field.value as Date | undefined}
                    onChange={field.onChange}
                  />
                </FormControl>
                <FormDescription>Escriba la fecha (dd-MM-aaaa) o use el calendario</FormDescription>
                <FormMessage />
              </FormItem>
            )}
          />

          {/* Medio de Pago */}
          <FormField
            control={form.control}
            name="medio_pago"
            render={({ field }) => (
              <FormItem className="md:col-span-2">
                <FormLabel>Medio de Pago *</FormLabel>
                <Select onValueChange={field.onChange} value={field.value || ""}>
                  <FormControl>
                    <SelectTrigger>
                      <SelectValue placeholder="Seleccione el medio de pago" />
                    </SelectTrigger>
                  </FormControl>
                  <SelectContent>
                    <SelectItem key="efectivo" value={MedioPago.EFECTIVO}>Efectivo</SelectItem>
                    <SelectItem key="transferencia" value={MedioPago.TRANSFERENCIA}>Transferencia Bancaria</SelectItem>
                    <SelectItem key="cheque" value={MedioPago.CHEQUE}>Cheque</SelectItem>
                    <SelectItem key="pse" value={MedioPago.PSE}>PSE</SelectItem>
                    <SelectItem key="datafono" value={MedioPago.DATAFONO}>Datáfono / Tarjeta</SelectItem>
                    <SelectItem key="consignacion" value={MedioPago.CONSIGNACION}>Consignación</SelectItem>
                    <SelectItem key="otro" value={MedioPago.OTROS}>Otro</SelectItem>
                  </SelectContent>
                </Select>
                <FormMessage />
              </FormItem>
            )}
          />

          {/* Campos bancarios (condicionales) */}
          {requiereDatosBancarios && (
            <>
              <FormField
                control={form.control}
                name="banco"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Banco {requiereDatosBancarios && '*'}</FormLabel>
                    <Select
                      onValueChange={field.onChange}
                      value={field.value}
                    >
                      <FormControl>
                        <SelectTrigger>
                          <SelectValue placeholder="Seleccione el banco" />
                        </SelectTrigger>
                      </FormControl>
                      <SelectContent className="max-h-[300px]">
                        {BANCOS_COLOMBIA.map((banco) => (
                          <SelectItem key={banco} value={banco}>
                            {banco}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="numero_transaccion"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>Número de Transacción</FormLabel>
                    <FormControl>
                      <Input placeholder="Número de referencia o transacción" {...field} />
                    </FormControl>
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
                      <Input placeholder="Cuenta bancaria receptora" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </>
          )}

          {/* Observaciones */}
          <FormField
            control={form.control}
            name="observaciones"
            render={({ field }) => (
              <FormItem className="md:col-span-2">
                <FormLabel>Observaciones</FormLabel>
                <FormControl>
                  <Textarea
                    placeholder="Notas adicionales sobre el recaudo..."
                    className="resize-none"
                    rows={3}
                    {...field}
                  />
                </FormControl>
                <FormMessage />
              </FormItem>
            )}
          />
        </div>

        {/* Botones de acción */}
        <div className="flex justify-end gap-3 pt-4 border-t">
          <Button
            type="button"
            variant="outline"
            onClick={onClose}
            disabled={registrarRecaudoMutation.isPending}
          >
            Cancelar
          </Button>
          <Button type="submit" disabled={registrarRecaudoMutation.isPending}>
            {registrarRecaudoMutation.isPending && (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            )}
            Registrar Recaudo
          </Button>
        </div>
          </form>
        </Form>
      </CardContent>
    </Card>
  )
}

export default RegistrarRecaudoForm
