/**
 * NuevaComisionPage — Formulario de nueva comisión de servicio con viáticos
 *
 * Campos basados en normativa colombiana:
 * - Decreto 1042/1978, Decreto 1950/1973
 * - Catálogo presupuestal 02-02-02-010 (viáticos < 180 días)
 * - Regla del 50% por no pernocta
 * - CDP obligatorio antes de comprometer recursos
 */

import { useState, useEffect, useMemo } from 'react'
import { useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { toast } from 'sonner'
import { logger } from '@/utils/logger'
import {
  Form,
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
  FormDescription,
} from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Switch } from '@/components/ui/switch'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Separator } from '@/components/ui/separator'
import { cn } from '@/lib/utils'
import { v } from '@/modules/viaticos/styles/viaticos-classes'
import type { TipoDestino, TipoTransporte } from '@/modules/viaticos/types/viaticos.types'
import { EmpleadoSelector } from '@/modules/nomina/components/EmpleadoSelector'
import type { EmpleadoListItem } from '@/modules/nomina/types/empleado.types'
import { useDepartamentos, useMunicipios } from '@/modules/viaticos/hooks/useUbicacion'
import {
  Plane,
  ArrowLeft,
  Save,
  SendHorizontal,
  User,
  MapPin,
  Calendar,
  DollarSign,
  FileText,
  AlertTriangle,
  Info,
  Calculator,
} from 'lucide-react'

// ─────────────────────────────────────────────────────────────────────────────
// Zod Schema
// ─────────────────────────────────────────────────────────────────────────────

const nuevaComisionSchema = z
  .object({
    // § 1 — Datos del funcionario
    empleado_id: z.coerce.number({ required_error: 'Seleccione un funcionario' }).int().positive('Seleccione un funcionario'),

    // § 2 — Datos de la comisión
    objeto_comision: z
      .string()
      .min(20, 'El objeto debe tener al menos 20 caracteres')
      .max(1000, 'Máximo 1000 caracteres'),
    tipo_destino: z.enum(['DENTRO_DEPTO', 'FUERA_DEPTO'] as const, {
      required_error: 'Seleccione el tipo de destino',
    }),
    departamento_destino: z.string().min(1, 'Ingrese el departamento de destino'),
    municipio_destino: z.string().min(1, 'Ingrese el municipio de destino'),
    fecha_inicio: z.string().min(1, 'Ingrese la fecha de inicio'),
    fecha_fin: z.string().min(1, 'Ingrese la fecha de finalización'),
    pernocta: z.boolean(),

    // § 3 — Transporte
    incluye_transporte: z.boolean(),
    tipo_transporte: z.string().optional(),
    valor_transporte: z.coerce.number().min(0).optional(),

    // § 4 — Datos presupuestales
    numero_cdp: z.string().optional(),

    // § 5 — Resolución (opcional al crear — se asigna al aprobar)
    numero_resolucion: z.string().optional(),
    fecha_resolucion: z.string().optional(),

    // § 6 — Observaciones
    observaciones: z.string().max(2000).optional(),
  })
  .refine(
    (d) => {
      if (!d.fecha_inicio || !d.fecha_fin) return true
      return new Date(d.fecha_fin) >= new Date(d.fecha_inicio)
    },
    { message: 'La fecha fin debe ser igual o posterior a la fecha inicio', path: ['fecha_fin'] }
  )
  .refine(
    (d) => {
      if (d.incluye_transporte && (!d.tipo_transporte || d.tipo_transporte === '')) return false
      return true
    },
    { message: 'Seleccione el tipo de transporte', path: ['tipo_transporte'] }
  )

type NuevaComisionFormData = z.infer<typeof nuevaComisionSchema>

// ─────────────────────────────────────────────────────────────────────────────
// Helpers
// ─────────────────────────────────────────────────────────────────────────────

function calcularDias(inicio: string, fin: string): number {
  if (!inicio || !fin) return 0
  const diffMs = new Date(fin).getTime() - new Date(inicio).getTime()
  return Math.max(0, Math.ceil(diffMs / (1000 * 60 * 60 * 24)) + 1)
}

function formatCurrency(value: number) {
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    maximumFractionDigits: 2,
  }).format(value)
}

// ─────────────────────────────────────────────────────────────────────────────
// Componente
// ─────────────────────────────────────────────────────────────────────────────

export function NuevaComisionPage() {
  const navigate = useNavigate()
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [empleadoSeleccionado, setEmpleadoSeleccionado] = useState<EmpleadoListItem | null>(null)
  const [departamentoId, setDepartamentoId] = useState<number | null>(null)

  const { data: departamentos = [], isLoading: cargandoDeptos } = useDepartamentos()
  const { data: municipios = [], isLoading: cargandoMunis } = useMunicipios(departamentoId)

  const form = useForm<NuevaComisionFormData>({
    resolver: zodResolver(nuevaComisionSchema),
    defaultValues: {
      empleado_id: undefined,
      objeto_comision: '',
      tipo_destino: undefined,
      departamento_destino: '',
      municipio_destino: '',
      fecha_inicio: '',
      fecha_fin: '',
      pernocta: true,
      incluye_transporte: false,
      tipo_transporte: '',
      valor_transporte: 0,
      numero_cdp: '',
      numero_resolucion: '',
      fecha_resolucion: '',
      observaciones: '',
    },
  })

  const watchFechaInicio = form.watch('fecha_inicio')
  const watchFechaFin = form.watch('fecha_fin')
  const watchPernocta = form.watch('pernocta')
  const watchIncluyeTransporte = form.watch('incluye_transporte')
  const watchValorTransporte = form.watch('valor_transporte')
  const watchTipoDestino = form.watch('tipo_destino')

  const diasComision = useMemo(
    () => calcularDias(watchFechaInicio, watchFechaFin),
    [watchFechaInicio, watchFechaFin]
  )

  // Valores simulados — se reemplazarán con cálculo del backend vía React Query
  const valorDiarioBase = 150000
  const factorPernocta = watchPernocta ? 1 : 0.5
  const subtotalViaticos = valorDiarioBase * factorPernocta * diasComision
  const valorTransporte = watchIncluyeTransporte ? (watchValorTransporte ?? 0) : 0
  const valorTotal = subtotalViaticos + valorTransporte

  // ── Guardar como borrador ──
  const handleGuardarBorrador = async (data: NuevaComisionFormData) => {
    setIsSubmitting(true)
    try {
      // TODO: Llamar al servicio de API para crear comisión en estado BORRADOR
      logger.debug('📝 Guardando borrador de comisión:', {
        ...data,
        dias_comision: diasComision,
        factor_pernoctacion: factorPernocta,
        subtotal_viaticos: subtotalViaticos,
        valor_transporte: valorTransporte,
        valor_total: valorTotal,
        estado: 'BORRADOR',
      })
      toast.success('Comisión guardada como borrador', { duration: 3000 })
      navigate('/dashboard/viaticos/comisiones')
    } catch {
      toast.error('Error al guardar la comisión')
    } finally {
      setIsSubmitting(false)
    }
  }

  // ── Enviar solicitud ──
  const handleEnviarSolicitud = async (data: NuevaComisionFormData) => {
    setIsSubmitting(true)
    try {
      // TODO: Llamar al servicio de API para crear y enviar a aprobación
      logger.debug('🚀 Enviando solicitud de comisión:', {
        ...data,
        dias_comision: diasComision,
        factor_pernoctacion: factorPernocta,
        subtotal_viaticos: subtotalViaticos,
        valor_transporte: valorTransporte,
        valor_total: valorTotal,
        estado: 'SOLICITADO',
      })
      toast.success('Solicitud de comisión enviada correctamente', { duration: 3000 })
      navigate('/dashboard/viaticos/comisiones')
    } catch {
      toast.error('Error al enviar la solicitud')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      {/* ── Header ──────────────────────────────────────────── */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-3">
          <Button
            variant="ghost"
            size="icon"
            onClick={() => navigate('/dashboard/viaticos/comisiones')}
            className={v.btnGhost}
          >
            <ArrowLeft className="h-5 w-5" />
          </Button>
          <div>
            <h1 className={v.pageTitle}>
              <Plane className="h-6 w-6 text-emerald-600 dark:text-emerald-400" />
              Nueva Comisión de Servicio
            </h1>
            <p className={v.pageSubtitle}>
              Registre los datos de la comisión según Decreto 1042/1978 y normativa vigente
            </p>
          </div>
        </div>
      </div>

      <Form {...form}>
        <form className="space-y-6">
          {/* ── § 1 — Datos del Funcionario ─────────────────── */}
          <Card className={v.card}>
            <CardHeader className="pb-4">
              <CardTitle className={v.sectionTitleLg}>
                <User className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
                Funcionario Comisionado
              </CardTitle>
              <CardDescription className="text-xs">
                Seleccione el empleado que realizará la comisión de servicios
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="empleado_id"
                render={({ field }) => (
                  <FormItem className="sm:col-span-2">
                    <FormLabel className={v.label}>Funcionario *</FormLabel>
                    <FormControl>
                      <EmpleadoSelector
                        value={field.value}
                        onChange={(empleado) => {
                          field.onChange(empleado ? empleado.id : undefined)
                          setEmpleadoSeleccionado(empleado)
                        }}
                        placeholder="Buscar por nombre, documento o código..."
                        soloActivos
                      />
                    </FormControl>
                    <FormDescription className={v.hint}>
                      Busque por nombre completo, número de identificación o código del empleado
                    </FormDescription>
                    <FormMessage className={v.fieldError} />
                  </FormItem>
                )}
              />

              {empleadoSeleccionado && (
                <div className={cn(v.cardInset, 'p-3 sm:col-span-2 animate-in fade-in slide-in-from-top-1 duration-300')}>
                  <div className="grid gap-3 sm:grid-cols-3">
                    <div>
                      <span className={v.labelSm}>Cargo</span>
                      <p className="text-sm text-viat-text font-medium mt-0.5">
                        {empleadoSeleccionado.cargo || '—'}
                      </p>
                    </div>
                    <div>
                      <span className={v.labelSm}>Dependencia</span>
                      <p className="text-sm text-viat-text font-medium mt-0.5">
                        {empleadoSeleccionado.dependencia || '—'}
                      </p>
                    </div>
                    <div>
                      <span className={v.labelSm}>Asignación básica mensual</span>
                      <p className="text-sm text-viat-text font-medium mt-0.5">
                        {formatCurrency(empleadoSeleccionado.salario_base)}
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>

          {/* ── § 2 — Datos de la Comisión ──────────────────── */}
          <Card className={v.card}>
            <CardHeader className="pb-4">
              <CardTitle className={v.sectionTitleLg}>
                <FileText className="h-5 w-5 text-emerald-600 dark:text-emerald-400" />
                Datos de la Comisión
              </CardTitle>
              <CardDescription className="text-xs">
                Objeto, destino y duración del desplazamiento
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4">
              {/* Objeto de la comisión */}
              <FormField
                control={form.control}
                name="objeto_comision"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className={v.label}>Objeto de la comisión *</FormLabel>
                    <FormControl>
                      <Textarea
                        placeholder="Describa detalladamente el objetivo de la comisión, las actividades a realizar y la justificación del desplazamiento..."
                        rows={4}
                        className={cn(v.input, 'resize-none')}
                        {...field}
                      />
                    </FormControl>
                    <div className="flex justify-between">
                      <FormDescription className={v.hint}>
                        Debe ser claro y específico — arts. 65-67, Decreto 1042/1978
                      </FormDescription>
                      <span className={cn(v.labelSm, field.value.length > 900 && 'text-amber-600')}>
                        {field.value.length}/1000
                      </span>
                    </div>
                    <FormMessage className={v.fieldError} />
                  </FormItem>
                )}
              />

              {/* Tipo de destino + Departamento + Municipio */}
              <div className="grid gap-4 sm:grid-cols-3">
                <FormField
                  control={form.control}
                  name="tipo_destino"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className={v.label}>Tipo de destino *</FormLabel>
                      <Select onValueChange={field.onChange} value={field.value}>
                        <FormControl>
                          <SelectTrigger className={v.select}>
                            <SelectValue placeholder="Seleccione..." />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          <SelectItem value="DENTRO_DEPTO">Dentro del departamento</SelectItem>
                          <SelectItem value="FUERA_DEPTO">Fuera del departamento</SelectItem>
                        </SelectContent>
                      </Select>
                      <FormMessage className={v.fieldError} />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="departamento_destino"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className={v.label}>Departamento destino *</FormLabel>
                      <Select
                        onValueChange={(val) => {
                          field.onChange(val)
                          const deptoId = departamentos.find(d => d.nombre === val)?.id ?? null
                          setDepartamentoId(deptoId)
                          form.setValue('municipio_destino', '')
                        }}
                        value={field.value}
                      >
                        <FormControl>
                          <SelectTrigger className={v.select}>
                            <SelectValue placeholder={cargandoDeptos ? 'Cargando...' : 'Seleccione departamento'} />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {departamentos.map((d) => (
                            <SelectItem key={d.id} value={d.nombre}>
                              {d.nombre}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormMessage className={v.fieldError} />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="municipio_destino"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className={v.label}>Municipio destino *</FormLabel>
                      <Select
                        onValueChange={field.onChange}
                        value={field.value}
                        disabled={!departamentoId}
                      >
                        <FormControl>
                          <SelectTrigger className={v.select}>
                            <SelectValue placeholder={
                              !departamentoId
                                ? 'Seleccione departamento primero'
                                : cargandoMunis
                                  ? 'Cargando...'
                                  : 'Seleccione municipio'
                            } />
                          </SelectTrigger>
                        </FormControl>
                        <SelectContent>
                          {municipios.map((m) => (
                            <SelectItem key={m.id} value={m.nombre}>
                              {m.nombre}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      <FormMessage className={v.fieldError} />
                    </FormItem>
                  )}
                />
              </div>

              {/* Fechas */}
              <div className="grid gap-4 sm:grid-cols-3">
                <FormField
                  control={form.control}
                  name="fecha_inicio"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className={v.label}>Fecha de inicio *</FormLabel>
                      <FormControl>
                        <Input type="date" className={v.input} {...field} />
                      </FormControl>
                      <FormMessage className={v.fieldError} />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="fecha_fin"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel className={v.label}>Fecha de finalización *</FormLabel>
                      <FormControl>
                        <Input type="date" className={v.input} {...field} />
                      </FormControl>
                      <FormMessage className={v.fieldError} />
                    </FormItem>
                  )}
                />

                <div className="flex flex-col justify-end">
                  <div className={cn(v.cardInset, 'p-3')}>
                    <span className={v.labelSm}>Duración</span>
                    <p className="text-lg font-bold text-viat-text mt-0.5">
                      {diasComision} {diasComision === 1 ? 'día' : 'días'}
                    </p>
                    {diasComision > 30 && (
                      <p className="text-xs text-amber-600 dark:text-amber-400 flex items-center gap-1 mt-1">
                        <AlertTriangle className="h-3 w-3" />
                        Máximo 30 días hábiles (prorrogable)
                      </p>
                    )}
                  </div>
                </div>
              </div>

              {/* Pernocta */}
              <FormField
                control={form.control}
                name="pernocta"
                render={({ field }) => (
                  <FormItem className="flex items-center justify-between rounded-lg border border-viat-border p-4 transition-colors">
                    <div className="space-y-0.5">
                      <FormLabel className="text-sm font-medium text-viat-text cursor-pointer">
                        ¿El funcionario debe pernoctar en el lugar de destino?
                      </FormLabel>
                      <FormDescription className={v.hint}>
                        Si no pernocta, se reconoce solo el 50% del viático diario (Decreto 1042/1978)
                      </FormDescription>
                    </div>
                    <FormControl>
                      <Switch
                        checked={field.value}
                        onCheckedChange={field.onChange}
                      />
                    </FormControl>
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          {/* ── § 3 — Transporte ────────────────────────────── */}
          <Card className={v.card}>
            <CardHeader className="pb-4">
              <CardTitle className={v.sectionTitleLg}>
                <MapPin className="h-5 w-5 text-teal-600 dark:text-teal-400" />
                Gastos de Transporte
              </CardTitle>
              <CardDescription className="text-xs">
                Tiquetes y desplazamiento (se pagan separados de los viáticos)
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4">
              <FormField
                control={form.control}
                name="incluye_transporte"
                render={({ field }) => (
                  <FormItem className="flex items-center justify-between rounded-lg border border-viat-border p-4 transition-colors">
                    <div className="space-y-0.5">
                      <FormLabel className="text-sm font-medium text-viat-text cursor-pointer">
                        ¿Incluye gastos de transporte?
                      </FormLabel>
                      <FormDescription className={v.hint}>
                        Tiquetes terrestres, aéreos o marítimos en clase económica
                      </FormDescription>
                    </div>
                    <FormControl>
                      <Switch
                        checked={field.value}
                        onCheckedChange={field.onChange}
                      />
                    </FormControl>
                  </FormItem>
                )}
              />

              {watchIncluyeTransporte && (
                <div className="grid gap-4 sm:grid-cols-2 animate-in slide-in-from-top-2 duration-300">
                  <FormField
                    control={form.control}
                    name="tipo_transporte"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className={v.label}>Tipo de transporte *</FormLabel>
                        <Select onValueChange={field.onChange} value={field.value}>
                          <FormControl>
                            <SelectTrigger className={v.select}>
                              <SelectValue placeholder="Seleccione..." />
                            </SelectTrigger>
                          </FormControl>
                          <SelectContent>
                            <SelectItem value="TERRESTRE">Terrestre</SelectItem>
                            <SelectItem value="AEREO">Aéreo</SelectItem>
                            <SelectItem value="OTRO">Otro</SelectItem>
                          </SelectContent>
                        </Select>
                        <FormMessage className={v.fieldError} />
                      </FormItem>
                    )}
                  />

                  <FormField
                    control={form.control}
                    name="valor_transporte"
                    render={({ field }) => (
                      <FormItem>
                        <FormLabel className={v.label}>Valor del transporte ($)</FormLabel>
                        <FormControl>
                          <Input
                            type="number"
                            min={0}
                            placeholder="0"
                            className={v.input}
                            {...field}
                            value={field.value ?? ''}
                          />
                        </FormControl>
                        <FormMessage className={v.fieldError} />
                      </FormItem>
                    )}
                  />
                </div>
              )}
            </CardContent>
          </Card>

          {/* ── § 4 — Datos Presupuestales ──────────────────── */}
          <Card className={v.card}>
            <CardHeader className="pb-4">
              <CardTitle className={v.sectionTitleLg}>
                <DollarSign className="h-5 w-5 text-teal-600 dark:text-teal-400" />
                Información Presupuestal
              </CardTitle>
              <CardDescription className="text-xs">
                Respaldo presupuestal según catálogo 02-02-02-010 (Viáticos funcionarios en comisión)
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4">
              <FormField
                control={form.control}
                name="numero_cdp"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className={v.label}>Número de CDP (opcional al crear)</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="Se puede asociar después antes de aprobar"
                        className={v.input}
                        {...field}
                      />
                    </FormControl>
                    <FormDescription className={v.hint}>
                      El CDP es obligatorio antes de aprobar la comisión. Sin CDP no se puede comprometer el gasto.
                    </FormDescription>
                    <FormMessage className={v.fieldError} />
                  </FormItem>
                )}
              />

              {/* Resumen de liquidación */}
              <div className={cn(v.cardAccent, 'p-4')}>
                <h4 className="text-sm font-semibold text-emerald-700 dark:text-emerald-400 flex items-center gap-2 mb-3">
                  <Calculator className="h-4 w-4" />
                  Liquidación estimada de viáticos
                </h4>
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                  <div>
                    <span className={v.labelSm}>Valor diario base</span>
                    <p className="text-sm font-semibold text-viat-text mt-0.5">
                      {formatCurrency(valorDiarioBase)}
                    </p>
                  </div>
                  <div>
                    <span className={v.labelSm}>Factor pernocta</span>
                    <p className="text-sm font-semibold text-viat-text mt-0.5">
                      {watchPernocta ? '100%' : '50%'}
                      {!watchPernocta && (
                        <span className="text-xs text-amber-600 dark:text-amber-400 ml-1">(sin pernocta)</span>
                      )}
                    </p>
                  </div>
                  <div>
                    <span className={v.labelSm}>Días × Viático</span>
                    <p className="text-sm font-semibold text-viat-text mt-0.5">
                      {diasComision} × {formatCurrency(valorDiarioBase * factorPernocta)}
                    </p>
                  </div>
                  <div>
                    <span className={v.labelSm}>Subtotal viáticos</span>
                    <p className="text-sm font-bold text-emerald-700 dark:text-emerald-300 mt-0.5">
                      {formatCurrency(subtotalViaticos)}
                    </p>
                  </div>
                </div>

                {watchIncluyeTransporte && valorTransporte > 0 && (
                  <>
                    <Separator className="my-3 bg-emerald-200 dark:bg-emerald-800/40" />
                    <div className="flex items-center justify-between">
                      <span className={v.labelSm}>Gastos de transporte</span>
                      <p className="text-sm font-semibold text-viat-text">
                        {formatCurrency(valorTransporte)}
                      </p>
                    </div>
                  </>
                )}

                <Separator className="my-3 bg-emerald-200 dark:bg-emerald-800/40" />
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-emerald-700 dark:text-emerald-400 uppercase">
                    Valor Total
                  </span>
                  <p className="text-xl font-bold text-emerald-700 dark:text-emerald-300">
                    {formatCurrency(valorTotal)}
                  </p>
                </div>
              </div>

              {/* Alerta normativa */}
              <div className={cn(v.alertInfo, 'p-3 flex items-start gap-2')}>
                <Info className={cn(v.alertInfoIcon, 'h-4 w-4 shrink-0 mt-0.5')} />
                <div className="text-xs space-y-1">
                  <p>
                    <strong>Cuenta presupuestal:</strong> 02-02-02-010 — Viáticos de los funcionarios en comisión
                    (comisiones &lt; 180 días).
                  </p>
                  <p>
                    <strong>Cuenta contable anticipo:</strong> 142011 — Avances para viáticos y gastos de viaje.
                    Se legaliza con facturas y soportes al finalizar la comisión.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* ── § 5 — Resolución (opcional) ─────────────────── */}
          <Card className={v.card}>
            <CardHeader className="pb-4">
              <CardTitle className={v.sectionTitleLg}>
                <FileText className="h-5 w-5 text-sky-600 dark:text-sky-400" />
                Acto Administrativo
              </CardTitle>
              <CardDescription className="text-xs">
                Resolución que autoriza la comisión (puede completarse después)
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-4 sm:grid-cols-2">
              <FormField
                control={form.control}
                name="numero_resolucion"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className={v.label}>Número de resolución</FormLabel>
                    <FormControl>
                      <Input
                        placeholder="Ej: RES-2026-0045"
                        className={v.input}
                        {...field}
                      />
                    </FormControl>
                    <FormMessage className={v.fieldError} />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="fecha_resolucion"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel className={v.label}>Fecha de resolución</FormLabel>
                    <FormControl>
                      <Input type="date" className={v.input} {...field} />
                    </FormControl>
                    <FormMessage className={v.fieldError} />
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          {/* ── § 6 — Observaciones ─────────────────────────── */}
          <Card className={v.card}>
            <CardHeader className="pb-4">
              <CardTitle className={v.sectionTitleLg}>
                <FileText className="h-5 w-5 text-viat-text-muted" />
                Observaciones adicionales
              </CardTitle>
            </CardHeader>
            <CardContent>
              <FormField
                control={form.control}
                name="observaciones"
                render={({ field }) => (
                  <FormItem>
                    <FormControl>
                      <Textarea
                        placeholder="Información adicional relevante para la comisión..."
                        rows={3}
                        className={cn(v.input, 'resize-none')}
                        {...field}
                      />
                    </FormControl>
                    <FormMessage className={v.fieldError} />
                  </FormItem>
                )}
              />
            </CardContent>
          </Card>

          {/* ── Actions Bar ─────────────────────────────────── */}
          <div className="flex flex-col-reverse sm:flex-row sm:justify-between gap-3 pt-2">
            <Button
              type="button"
              variant="outline"
              className={v.btnOutline}
              onClick={() => navigate('/dashboard/viaticos/comisiones')}
              disabled={isSubmitting}
            >
              <ArrowLeft className="h-4 w-4 mr-1.5" />
              Cancelar
            </Button>

            <div className="flex gap-3">
              <Button
                type="button"
                variant="outline"
                className={v.btnOutline}
                disabled={isSubmitting}
                onClick={form.handleSubmit(handleGuardarBorrador)}
              >
                <Save className="h-4 w-4 mr-1.5" />
                Guardar Borrador
              </Button>
              <Button
                type="button"
                className={v.btnPrimary}
                disabled={isSubmitting}
                onClick={form.handleSubmit(handleEnviarSolicitud)}
              >
                {isSubmitting ? (
                  <span className="flex items-center gap-2">
                    <span className={cn(v.spinner, 'h-4 w-4 border-2 border-white border-r-transparent rounded-full')} />
                    Enviando...
                  </span>
                ) : (
                  <>
                    <SendHorizontal className="h-4 w-4 mr-1.5" />
                    Enviar Solicitud
                  </>
                )}
              </Button>
            </div>
          </div>
        </form>
      </Form>
    </div>
  )
}

export default NuevaComisionPage
