/**
 * RetroactivoDetalleModal
 * Modal de detalle de una simulación de retroactivo aplicada.
 * Muestra servicios personales, aportes patronales, documentos presupuestales
 * y permite generar los comprobantes de egreso TP1 y TP2.
 */
import React, { useState, useEffect, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import {
  Loader2,
  FileText,
  Briefcase,
  Building2,
  FolderOpen,
  TrendingUp,
} from 'lucide-react'
import { ComprobanteEgresoUniversal } from '@/components/shared/comprobante-egreso'
import {
  empresaADatosEntidad,
  crearComprobanteEgreso,
} from '@/components/shared/comprobante-egreso/adaptadores'
import type { ComprobanteEgresoData } from '@/components/shared/comprobante-egreso/comprobante-egreso.types'
import { retroactivoService } from '../services/prestacionesService'
import type { SimulacionRetroactivo, DetalleSimulacionRetroactivo } from '../types'
import { empresaService } from '@/modules/gestion-empresas/services/empresa.service'
import type { Empresa } from '@/modules/gestion-empresas/types/empresa.types'
import { getTodayISO } from '@/utils/dateUtils'

interface RetroactivoDetalleModalProps {
  simulacionId: number | null
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Si es true, al cargar los datos muestra directamente el CE TP1 */
  autoShowCE?: boolean
}

const fmt = (v: number | string | undefined | null) =>
  new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(v) || 0)

/** DRF devuelve DecimalField como strings — siempre parsear antes de operar */
const n = (v: unknown): number => Number(v) || 0

function TotalRow({ label, valor }: { label: string; valor: number }) {
  return (
    <TableRow className="font-semibold bg-muted/30 border-t-2">
      <TableCell colSpan={1}>{label}</TableCell>
      <TableCell className="text-right font-mono">{fmt(valor)}</TableCell>
      <TableCell className="text-right font-mono" />
      <TableCell className="text-right font-mono" />
      <TableCell className="text-right font-mono" />
      <TableCell className="text-right font-mono" />
      <TableCell className="text-right font-mono" />
      <TableCell className="text-right font-mono" />
    </TableRow>
  )
}

function DocChip({ label, value }: { label: string; value?: string }) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-[10px] uppercase tracking-wide text-muted-foreground">{label}</span>
      <span className={`font-mono text-sm ${value ? 'text-foreground' : 'text-muted-foreground'}`}>
        {value ?? '—'}
      </span>
    </div>
  )
}

function buildCETP1(
  simulacion: SimulacionRetroactivo,
  detalles: DetalleSimulacionRetroactivo[],
  empresa: Empresa | null,
): ComprobanteEgresoData {
  const entidad = empresaADatosEntidad(empresa)
  const items = detalles.map((d) => ({
    codigo: d.empleado_codigo,
    nombre: d.empleado_nombre,
    doc_afectado: 'Obligación Pptal.',
    numero_doc: simulacion.op_numero,
    credito: d.total_retroactivo,
    contracredito: d.total_deducciones,
  }))
  const descuentos = detalles.flatMap((d) => {
    const ds = []
    if (d.deduccion_salud) ds.push({ concepto: `Salud empleado (${d.empleado_nombre})`, valor: d.deduccion_salud })
    if (d.deduccion_pension) ds.push({ concepto: `Pensión empleado (${d.empleado_nombre})`, valor: d.deduccion_pension })
    if (d.fsp_solidaridad) ds.push({ concepto: `FSP solidaridad (${d.empleado_nombre})`, valor: d.fsp_solidaridad })
    if (d.fsp_subsistencia) ds.push({ concepto: `FSP subsistencia (${d.empleado_nombre})`, valor: d.fsp_subsistencia })
    return ds
  })
  const neto = detalles.reduce((s, d) => s + d.total_neto, 0)
  return crearComprobanteEgreso({
    entidad,
    numero_comprobante: `RET-TP1-${simulacion.id}`,
    fecha: simulacion.fecha_aplicacion ?? getTodayISO(),
    tercero: {
      nombre: entidad.razon_social,
      identificacion: entidad.nit,
    },
    numero_egreso_presupuestal: simulacion.pp_numero,
    items,
    tipo_descuentos: 'APORTES_EMPLEADOS',
    descuentos,
    neto_pagar: neto,
    firmantes: [{ nombre: '___________________________', cargo: 'Ordenador del Gasto' }],
  })
}

function buildCETP2(
  simulacion: SimulacionRetroactivo,
  detalles: DetalleSimulacionRetroactivo[],
  empresa: Empresa | null,
): ComprobanteEgresoData {
  const entidad = empresaADatosEntidad(empresa)
  const items = detalles
    .filter((d) => d.total_aportes_patronales > 0)
    .flatMap((d) => [
      { codigo: 'SALUD-PAT', nombre: `Salud patronal — ${d.empleado_nombre}`, credito: d.aporte_salud_patronal, contracredito: 0 },
      { codigo: 'PENSION-PAT', nombre: `Pensión patronal — ${d.empleado_nombre}`, credito: d.aporte_pension_patronal, contracredito: 0 },
      d.aporte_arl > 0 ? { codigo: 'ARL', nombre: `ARL — ${d.empleado_nombre}`, credito: d.aporte_arl, contracredito: 0 } : null,
      d.aporte_caja > 0 ? { codigo: 'CAJA', nombre: `Caja Compensación — ${d.empleado_nombre}`, credito: d.aporte_caja, contracredito: 0 } : null,
      d.aporte_icbf > 0 ? { codigo: 'ICBF', nombre: `ICBF — ${d.empleado_nombre}`, credito: d.aporte_icbf, contracredito: 0 } : null,
      d.aporte_sena > 0 ? { codigo: 'SENA', nombre: `SENA — ${d.empleado_nombre}`, credito: d.aporte_sena, contracredito: 0 } : null,
      d.aporte_esap > 0 ? { codigo: 'ESAP', nombre: `ESAP — ${d.empleado_nombre}`, credito: d.aporte_esap, contracredito: 0 } : null,
      d.aporte_men > 0 ? { codigo: 'MEN', nombre: `Min. Educación — ${d.empleado_nombre}`, credito: d.aporte_men, contracredito: 0 } : null,
    ].filter(Boolean) as { codigo: string; nombre: string; credito: number; contracredito: number }[])
  const neto = detalles.reduce((s, d) => s + d.total_aportes_patronales, 0)
  return crearComprobanteEgreso({
    entidad,
    numero_comprobante: `RET-TP2-${simulacion.id}`,
    fecha: simulacion.fecha_aplicacion ?? getTodayISO(),
    tercero: {
      nombre: entidad.razon_social,
      identificacion: entidad.nit,
    },
    numero_egreso_presupuestal: simulacion.pp_patronal_numero,
    items,
    tipo_descuentos: 'NINGUNO',
    descuentos: [],
    neto_pagar: neto,
    firmantes: [{ nombre: '___________________________', cargo: 'Ordenador del Gasto' }],
  })
}

export function RetroactivoDetalleModal({
  simulacionId,
  open,
  onOpenChange,
  autoShowCE = false,
}: RetroactivoDetalleModalProps) {
  const [empresa, setEmpresa] = useState<Empresa | null>(null)
  const [ceActivo, setCeActivo] = useState<ComprobanteEgresoData | null>(null)

  useEffect(() => {
    empresaService.getEmpresa().then(setEmpresa).catch(() => {})
  }, [])

  const { data: simulacion, isLoading } = useQuery<SimulacionRetroactivo>({
    queryKey: ['retroactivo-detalle', simulacionId],
    queryFn: () => retroactivoService.obtener(simulacionId!),
    enabled: open && simulacionId !== null,
    staleTime: 5 * 60 * 1000,
  })

  const detalles = simulacion?.detalles ?? []

  // Auto-mostrar CE al abrir desde el botón de comprobante
  useEffect(() => {
    if (autoShowCE && simulacion && detalles.length > 0 && !ceActivo) {
      setCeActivo(buildCETP1(simulacion, detalles, empresa))
    }
  }, [autoShowCE, simulacion, detalles.length, empresa]) // eslint-disable-line react-hooks/exhaustive-deps

  const totalesTP1 = useMemo(() => ({
    salarial: detalles.reduce((s, d) => s + n(d.diferencia_mensual) * n(d.meses_retroactivo), 0),
    transporte: detalles.reduce((s, d) => s + n(d.diferencia_auxilio_transporte), 0),
    alimentacion: detalles.reduce((s, d) => s + n(d.diferencia_subsidio_alimentacion), 0),
    conectividad: detalles.reduce((s, d) => s + n(d.diferencia_auxilio_conectividad), 0),
    auxilios: detalles.reduce((s, d) =>
      s + n(d.diferencia_auxilio_transporte) + n(d.diferencia_subsidio_alimentacion) + n(d.diferencia_auxilio_conectividad), 0),
    bruto: detalles.reduce((s, d) => s + n(d.total_retroactivo), 0),
    deducciones: detalles.reduce((s, d) => s + n(d.total_deducciones), 0),
    neto: detalles.reduce((s, d) => s + n(d.total_neto), 0),
  }), [detalles])

  const totalesTP2 = useMemo(() => ({
    salud: detalles.reduce((s, d) => s + n(d.aporte_salud_patronal), 0),
    pension: detalles.reduce((s, d) => s + n(d.aporte_pension_patronal), 0),
    arl: detalles.reduce((s, d) => s + n(d.aporte_arl), 0),
    caja: detalles.reduce((s, d) => s + n(d.aporte_caja), 0),
    icbf: detalles.reduce((s, d) => s + n(d.aporte_icbf), 0),
    sena: detalles.reduce((s, d) => s + n(d.aporte_sena), 0),
    esap: detalles.reduce((s, d) => s + n(d.aporte_esap), 0),
    men: detalles.reduce((s, d) => s + n(d.aporte_men), 0),
    total: detalles.reduce((s, d) => s + n(d.total_aportes_patronales), 0),
  }), [detalles])

  const hayTP2 = totalesTP2.total > 0
  const hayDocs = !!(simulacion?.cdp_numero || simulacion?.cdp_patronal_numero)

  if (!open) return null

  return (
    <>
      <Dialog open={open && !ceActivo} onOpenChange={onOpenChange}>
        <DialogContent className="max-w-5xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-nomin-accent-copper" />
              Detalle del Retroactivo
            </DialogTitle>
            <DialogDescription>
              {simulacion
                ? `${simulacion.nombre} — ${simulacion.fecha_desde} → ${simulacion.fecha_hasta}`
                : 'Cargando…'}
            </DialogDescription>
          </DialogHeader>

          {isLoading && (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="h-6 w-6 animate-spin mr-2 text-muted-foreground" />
              Cargando detalle…
            </div>
          )}

          {simulacion && !isLoading && (
            <div className="space-y-4">
              {/* Resumen superior */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                {[
                  { label: 'Total Retroactivo Bruto', value: fmt(simulacion.total_retroactivo), color: 'text-green-400' },
                  { label: 'Deducciones Empleados', value: fmt(simulacion.total_deducciones_empleado), color: 'text-red-400' },
                  { label: 'Aportes Patronales', value: fmt(simulacion.total_aportes), color: 'text-amber-400' },
                  { label: 'Meses Retroactivo', value: String(simulacion.meses_retroactivo), color: 'text-blue-400' },
                ].map(({ label, value, color }) => (
                  <div key={label} className="rounded-lg border bg-card p-3 space-y-1">
                    <p className="text-xs text-muted-foreground">{label}</p>
                    <p className={`text-base font-semibold font-mono ${color}`}>{value}</p>
                  </div>
                ))}
              </div>

              <Separator />

              <Tabs defaultValue="sp">
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <TabsList>
                    <TabsTrigger value="sp" className="gap-1.5">
                      <Briefcase className="h-3.5 w-3.5" />
                      Servicios Personales
                    </TabsTrigger>
                    <TabsTrigger value="ap" className="gap-1.5">
                      <Building2 className="h-3.5 w-3.5" />
                      Aportes Patronales
                    </TabsTrigger>
                    <TabsTrigger value="docs" className="gap-1.5" disabled={!hayDocs}>
                      <FolderOpen className="h-3.5 w-3.5" />
                      Documentos Pptal.
                    </TabsTrigger>
                  </TabsList>

                  {/* Botones de comprobantes */}
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      className="gap-1.5 text-xs"
                      onClick={() => setCeActivo(buildCETP1(simulacion, detalles, empresa))}
                      disabled={detalles.length === 0}
                    >
                      <FileText className="h-3.5 w-3.5" />
                      CE Servicios Personales
                    </Button>
                    {hayTP2 && (
                      <Button
                        size="sm"
                        variant="outline"
                        className="gap-1.5 text-xs"
                        onClick={() => setCeActivo(buildCETP2(simulacion, detalles, empresa))}
                      >
                        <FileText className="h-3.5 w-3.5" />
                        CE Aportes Patronales
                      </Button>
                    )}
                  </div>
                </div>

                {/* ── TAB: Servicios Personales ── */}
                <TabsContent value="sp" className="mt-4">
                  <div className="rounded-md border overflow-x-auto">
                    <Table>
                      <TableHeader>
                        <TableRow className="text-xs">
                          <TableHead>Empleado</TableHead>
                          <TableHead className="text-right">Sal. Anterior</TableHead>
                          <TableHead className="text-right">Sal. Nuevo</TableHead>
                          <TableHead className="text-right">Dif. Mensual</TableHead>
                          <TableHead className="text-right">Meses</TableHead>
                          <TableHead className="text-right">Retroact. Salarial</TableHead>
                          <TableHead className="text-right">Total Bruto</TableHead>
                          <TableHead className="text-right">Aux/Subsidios</TableHead>
                          <TableHead className="text-right">Ded. Empleado</TableHead>
                          <TableHead className="text-right">Total Neto</TableHead>
                        </TableRow>
                      </TableHeader>
                      <TableBody>
                        {detalles.map((d) => {
                          const auxTransporte = n(d.diferencia_auxilio_transporte)
                          const auxAlimentacion = n(d.diferencia_subsidio_alimentacion)
                          const auxConectividad = n(d.diferencia_auxilio_conectividad)
                          const auxilios = auxTransporte + auxAlimentacion + auxConectividad
                          const salarial = n(d.diferencia_mensual) * n(d.meses_retroactivo)
                          return (
                            <TableRow key={d.id} className="text-xs">
                              <TableCell>
                                <div>
                                  <p className="font-medium">{d.empleado_nombre}</p>
                                  <p className="text-muted-foreground font-mono">{d.empleado_codigo}</p>
                                </div>
                              </TableCell>
                              <TableCell className="text-right font-mono">{fmt(d.salario_anterior)}</TableCell>
                              <TableCell className="text-right font-mono">{fmt(d.salario_nuevo)}</TableCell>
                              <TableCell className="text-right font-mono">{fmt(d.diferencia_mensual)}</TableCell>
                              <TableCell className="text-right">{n(d.meses_retroactivo)}</TableCell>
                              <TableCell className="text-right font-mono">
                                <div className="flex flex-col items-end gap-0.5">
                                  <span className="text-green-400">{fmt(salarial)}</span>
                                  {auxilios > 0 && (
                                    <span className="text-sky-400 text-[10px]">+{fmt(auxilios)} aux.</span>
                                  )}
                                </div>
                              </TableCell>
                              <TableCell className="text-right font-mono text-green-400 font-semibold">{fmt(d.total_retroactivo)}</TableCell>
                              <TableCell className="text-right font-mono text-sky-400">
                                {auxilios > 0 ? (
                                  <div className="flex flex-col items-end gap-0.5">
                                    <span>{fmt(auxilios)}</span>
                                    {auxAlimentacion > 0 && (
                                      <span className="text-[10px] text-muted-foreground">Alim. {fmt(auxAlimentacion)}</span>
                                    )}
                                    {auxTransporte > 0 && (
                                      <span className="text-[10px] text-muted-foreground">Trans. {fmt(auxTransporte)}</span>
                                    )}
                                    {auxConectividad > 0 && (
                                      <span className="text-[10px] text-muted-foreground">Conec. {fmt(auxConectividad)}</span>
                                    )}
                                  </div>
                                ) : '—'}
                              </TableCell>
                              <TableCell className="text-right font-mono text-red-400">{fmt(d.total_deducciones)}</TableCell>
                              <TableCell className="text-right font-mono font-semibold">{fmt(d.total_neto)}</TableCell>
                            </TableRow>
                          )
                        })}
                      </TableBody>
                      {detalles.length > 0 && (
                        <tfoot>
                          <TableRow className="font-semibold bg-muted/30 text-xs border-t-2">
                            <TableCell>TOTALES</TableCell>
                            <TableCell />
                            <TableCell />
                            <TableCell />
                            <TableCell />
                            <TableCell className="text-right font-mono text-green-400">{fmt(totalesTP1.salarial)}</TableCell>
                            <TableCell className="text-right font-mono text-green-400">{fmt(totalesTP1.bruto)}</TableCell>
                            <TableCell className="text-right font-mono text-sky-400">
                              {totalesTP1.auxilios > 0 ? fmt(totalesTP1.auxilios) : '—'}
                            </TableCell>
                            <TableCell className="text-right font-mono text-red-400">{fmt(totalesTP1.deducciones)}</TableCell>
                            <TableCell className="text-right font-mono">{fmt(totalesTP1.neto)}</TableCell>
                          </TableRow>
                        </tfoot>
                      )}
                    </Table>
                  </div>

                  {/* Desglose auxilios por empleado */}
                  {totalesTP1.auxilios > 0 && (
                    <details className="mt-3 text-xs">
                      <summary className="cursor-pointer text-muted-foreground hover:text-foreground select-none">
                        Ver desglose de auxilios y subsidios por empleado
                      </summary>
                      <div className="mt-2 rounded-md border overflow-x-auto">
                        <Table>
                          <TableHeader>
                            <TableRow className="text-xs">
                              <TableHead>Empleado</TableHead>
                              <TableHead className="text-right">Auxilio Transporte</TableHead>
                              <TableHead className="text-right">Subsidio Alimentación</TableHead>
                              <TableHead className="text-right">Auxilio Conectividad</TableHead>
                              <TableHead className="text-right">Total Auxilios</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {detalles.map((d) => {
                              const t = n(d.diferencia_auxilio_transporte)
                              const a = n(d.diferencia_subsidio_alimentacion)
                              const c = n(d.diferencia_auxilio_conectividad)
                              return (
                                <TableRow key={d.id} className="text-xs">
                                  <TableCell>{d.empleado_nombre}</TableCell>
                                  <TableCell className="text-right font-mono">{t > 0 ? fmt(t) : '—'}</TableCell>
                                  <TableCell className="text-right font-mono">{a > 0 ? fmt(a) : '—'}</TableCell>
                                  <TableCell className="text-right font-mono">{c > 0 ? fmt(c) : '—'}</TableCell>
                                  <TableCell className="text-right font-mono text-sky-400">{fmt(t + a + c)}</TableCell>
                                </TableRow>
                              )
                            })}
                          </TableBody>
                          <tfoot>
                            <TableRow className="font-semibold bg-muted/30 text-xs border-t-2">
                              <TableCell>TOTALES</TableCell>
                              <TableCell className="text-right font-mono">{totalesTP1.transporte > 0 ? fmt(totalesTP1.transporte) : '—'}</TableCell>
                              <TableCell className="text-right font-mono">{totalesTP1.alimentacion > 0 ? fmt(totalesTP1.alimentacion) : '—'}</TableCell>
                              <TableCell className="text-right font-mono">{totalesTP1.conectividad > 0 ? fmt(totalesTP1.conectividad) : '—'}</TableCell>
                              <TableCell className="text-right font-mono text-sky-400">{fmt(totalesTP1.auxilios)}</TableCell>
                            </TableRow>
                          </tfoot>
                        </Table>
                      </div>
                    </details>
                  )}

                  {/* Desglose deducciones por empleado */}
                  {detalles.some(d => d.deduccion_salud || d.deduccion_pension || d.fsp_solidaridad) && (
                    <details className="mt-3 text-xs">
                      <summary className="cursor-pointer text-muted-foreground hover:text-foreground select-none">
                        Ver desglose de deducciones por empleado
                      </summary>
                      <div className="mt-2 rounded-md border overflow-x-auto">
                        <Table>
                          <TableHeader>
                            <TableRow className="text-xs">
                              <TableHead>Empleado</TableHead>
                              <TableHead className="text-right">Salud 4%</TableHead>
                              <TableHead className="text-right">Pensión 4%</TableHead>
                              <TableHead className="text-right">FSP Solidaridad</TableHead>
                              <TableHead className="text-right">FSP Subsistencia</TableHead>
                              <TableHead className="text-right">Total Ded.</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {detalles.map((d) => (
                              <TableRow key={d.id} className="text-xs">
                                <TableCell>{d.empleado_nombre}</TableCell>
                                <TableCell className="text-right font-mono">{fmt(d.deduccion_salud)}</TableCell>
                                <TableCell className="text-right font-mono">{fmt(d.deduccion_pension)}</TableCell>
                                <TableCell className="text-right font-mono">{n(d.fsp_solidaridad) > 0 ? fmt(d.fsp_solidaridad) : '—'}</TableCell>
                                <TableCell className="text-right font-mono">{n(d.fsp_subsistencia) > 0 ? fmt(d.fsp_subsistencia) : '—'}</TableCell>
                                <TableCell className="text-right font-mono text-red-400">{fmt(d.total_deducciones)}</TableCell>
                              </TableRow>
                            ))}
                          </TableBody>
                        </Table>
                      </div>
                    </details>
                  )}
                </TabsContent>

                {/* ── TAB: Aportes Patronales ── */}
                <TabsContent value="ap" className="mt-4">
                  {!hayTP2 ? (
                    <p className="text-center text-muted-foreground py-8 text-sm">
                      Este retroactivo no generó aportes patronales.
                    </p>
                  ) : (
                    <div className="rounded-md border overflow-x-auto">
                      <Table>
                        <TableHeader>
                          <TableRow className="text-xs">
                            <TableHead>Empleado</TableHead>
                            <TableHead className="text-right">Salud Pat.</TableHead>
                            <TableHead className="text-right">Pensión Pat.</TableHead>
                            <TableHead className="text-right">ARL</TableHead>
                            <TableHead className="text-right">Caja</TableHead>
                            <TableHead className="text-right">ICBF</TableHead>
                            <TableHead className="text-right">SENA</TableHead>
                            <TableHead className="text-right">ESAP</TableHead>
                            <TableHead className="text-right">MEN</TableHead>
                            <TableHead className="text-right">Total</TableHead>
                          </TableRow>
                        </TableHeader>
                        <TableBody>
                          {detalles.filter(d => n(d.total_aportes_patronales) > 0).map((d) => (
                            <TableRow key={d.id} className="text-xs">
                              <TableCell>
                                <div>
                                  <p className="font-medium">{d.empleado_nombre}</p>
                                  <p className="text-muted-foreground font-mono">{d.empleado_codigo}</p>
                                </div>
                              </TableCell>
                              <TableCell className="text-right font-mono">{fmt(d.aporte_salud_patronal)}</TableCell>
                              <TableCell className="text-right font-mono">{fmt(d.aporte_pension_patronal)}</TableCell>
                              <TableCell className="text-right font-mono">{n(d.aporte_arl) > 0 ? fmt(d.aporte_arl) : '—'}</TableCell>
                              <TableCell className="text-right font-mono">{n(d.aporte_caja) > 0 ? fmt(d.aporte_caja) : '—'}</TableCell>
                              <TableCell className="text-right font-mono">{n(d.aporte_icbf) > 0 ? fmt(d.aporte_icbf) : '—'}</TableCell>
                              <TableCell className="text-right font-mono">{n(d.aporte_sena) > 0 ? fmt(d.aporte_sena) : '—'}</TableCell>
                              <TableCell className="text-right font-mono">{n(d.aporte_esap) > 0 ? fmt(d.aporte_esap) : '—'}</TableCell>
                              <TableCell className="text-right font-mono">{n(d.aporte_men) > 0 ? fmt(d.aporte_men) : '—'}</TableCell>
                              <TableCell className="text-right font-mono font-semibold text-amber-400">{fmt(d.total_aportes_patronales)}</TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                        <tfoot>
                          <TableRow className="font-semibold bg-muted/30 text-xs border-t-2">
                            <TableCell>TOTALES</TableCell>
                            <TableCell className="text-right font-mono">{fmt(totalesTP2.salud)}</TableCell>
                            <TableCell className="text-right font-mono">{fmt(totalesTP2.pension)}</TableCell>
                            <TableCell className="text-right font-mono">{totalesTP2.arl > 0 ? fmt(totalesTP2.arl) : '—'}</TableCell>
                            <TableCell className="text-right font-mono">{totalesTP2.caja > 0 ? fmt(totalesTP2.caja) : '—'}</TableCell>
                            <TableCell className="text-right font-mono">{totalesTP2.icbf > 0 ? fmt(totalesTP2.icbf) : '—'}</TableCell>
                            <TableCell className="text-right font-mono">{totalesTP2.sena > 0 ? fmt(totalesTP2.sena) : '—'}</TableCell>
                            <TableCell className="text-right font-mono">{totalesTP2.esap > 0 ? fmt(totalesTP2.esap) : '—'}</TableCell>
                            <TableCell className="text-right font-mono">{totalesTP2.men > 0 ? fmt(totalesTP2.men) : '—'}</TableCell>
                            <TableCell className="text-right font-mono text-amber-400">{fmt(totalesTP2.total)}</TableCell>
                          </TableRow>
                        </tfoot>
                      </Table>
                    </div>
                  )}
                </TabsContent>

                {/* ── TAB: Documentos Presupuestales ── */}
                <TabsContent value="docs" className="mt-4">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {/* TP1 */}
                    <div className="rounded-lg border p-4 space-y-3">
                      <div className="flex items-center gap-2">
                        <Badge variant="outline" className="text-xs">TP1</Badge>
                        <span className="text-sm font-medium">Servicios Personales</span>
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <DocChip label="CDP" value={simulacion.cdp_numero} />
                        <DocChip label="RP" value={simulacion.rp_numero} />
                        <DocChip label="OP" value={simulacion.op_numero} />
                        <DocChip label="PP" value={simulacion.pp_numero} />
                      </div>
                      <div className="text-right">
                        <span className="text-xs text-muted-foreground">Total neto empleados: </span>
                        <span className="font-semibold font-mono text-sm">{fmt(totalesTP1.neto)}</span>
                      </div>
                    </div>

                    {/* TP2 */}
                    <div className={`rounded-lg border p-4 space-y-3 ${!hayTP2 ? 'opacity-50' : ''}`}>
                      <div className="flex items-center gap-2">
                        <Badge variant="outline" className="text-xs">TP2</Badge>
                        <span className="text-sm font-medium">Aportes Patronales</span>
                      </div>
                      {hayTP2 ? (
                        <>
                          <div className="grid grid-cols-2 gap-3">
                            <DocChip label="CDP" value={simulacion.cdp_patronal_numero} />
                            <DocChip label="RP" value={simulacion.rp_patronal_numero} />
                            <DocChip label="OP" value={simulacion.op_patronal_numero} />
                            <DocChip label="PP" value={simulacion.pp_patronal_numero} />
                          </div>
                          <div className="text-right">
                            <span className="text-xs text-muted-foreground">Total aportes: </span>
                            <span className="font-semibold font-mono text-sm">{fmt(totalesTP2.total)}</span>
                          </div>
                        </>
                      ) : (
                        <p className="text-xs text-muted-foreground">No aplica (sin aportes patronales en este retroactivo).</p>
                      )}
                    </div>
                  </div>
                </TabsContent>
              </Tabs>
            </div>
          )}
        </DialogContent>
      </Dialog>

      {/* Comprobante de Egreso Universal */}
      {ceActivo && (
        <ComprobanteEgresoUniversal
          data={ceActivo}
          inmutable={false}
          onCerrar={() => {
            setCeActivo(null)
            // Si se abrió directo desde el botón CE, cerrar todo al salir
            if (autoShowCE) onOpenChange(false)
          }}
        />
      )}
    </>
  )
}
