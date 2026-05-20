/**
 * Página de Comprobantes de Nómina
 * Muestra Egresos de Nómina y Planilla PILA en pestañas
 */

import { useState } from 'react'
import { FileText, Shield, User, Eye, X, Receipt, CreditCard } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useEgresosNomina, usePagosPILA } from '../hooks/useComprobantesNomina'
import type {
  ComprobanteEgresoNomina,
  ComprobantePagoPILA,
  DetalleEgresoNomina,
  DetalleEmpleadoPILA,
} from '../types/comprobantes-nomina.types'
import ReporteEgresoPorEmpleado from '../components/ReporteEgresoPorEmpleado'
import VistaPreviewEgresoNomina from '../components/VistaPreviewEgresoNomina'
import ReciboEgresoEmpleado from '../components/ReciboEgresoEmpleado'

const formatCurrency = (value: string | number | null | undefined) => {
  const num = Number(value)
  if (!value || isNaN(num)) return '$0'
  return new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(num)
}

const estadoColor: Record<string, string> = {
  BORRADOR: 'bg-gray-100 text-gray-700',
  APROBADO: 'bg-blue-100 text-blue-700',
  LIQUIDADO: 'bg-blue-100 text-blue-700',
  PAGADO: 'bg-green-100 text-green-700',
  ANULADO: 'bg-red-100 text-red-700',
}

function EgresosTable({
  egresos,
  loading,
  onSelect,
}: {
  egresos: ComprobanteEgresoNomina[]
  loading: boolean
  onSelect: (e: ComprobanteEgresoNomina) => void
}) {
  if (loading) return <div className="flex justify-center p-8"><div className="animate-spin h-8 w-8 border-4 border-primary border-t-transparent rounded-full" /></div>
  if (!egresos?.length) return <p className="text-muted-foreground text-center py-8">No hay comprobantes de egreso</p>

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b bg-muted/50">
            <th className="text-left p-3 font-medium">N°</th>
            <th className="text-left p-3 font-medium">Fecha</th>
            <th className="text-left p-3 font-medium">Concepto</th>
            <th className="text-right p-3 font-medium">Devengados</th>
            <th className="text-right p-3 font-medium">Deducciones</th>
            <th className="text-right p-3 font-medium">Neto</th>
            <th className="text-center p-3 font-medium">Estado</th>
          </tr>
        </thead>
        <tbody>
          {egresos.map(e => (
            <tr
              key={e.id}
              className="border-b hover:bg-muted/30 cursor-pointer transition-colors"
              onClick={() => onSelect(e)}
            >
              <td className="p-3 font-mono">{e.numero}</td>
              <td className="p-3">{e.fecha}</td>
              <td className="p-3 max-w-xs truncate">{e.concepto}</td>
              <td className="p-3 text-right font-mono">{formatCurrency(e.total_devengados)}</td>
              <td className="p-3 text-right font-mono">{formatCurrency(e.total_deducciones)}</td>
              <td className="p-3 text-right font-mono font-semibold">{formatCurrency(e.total_neto)}</td>
              <td className="p-3 text-center">
                <span className={`px-2 py-1 rounded-full text-xs font-medium ${estadoColor[e.estado] || ''}`}>
                  {e.estado_display}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function EgresoDetalle({
  egreso,
  onVistaPrevia,
  onReciboEmpleado,
}: {
  egreso: ComprobanteEgresoNomina
  onVistaPrevia: () => void
  onReciboEmpleado: (empleadoId: number) => void
}) {
  const [vista, setVista] = useState<'empleado' | 'concepto'>('empleado')

  // Agrupar por empleado (nomina_empleado)
  const porEmpleado = egreso.detalles.reduce<
    Record<number, { nombre: string; identificacion: string; codigo: string; devengado: number; deduccion: number; aporte: number }>
  >((acc, d) => {
    const key = d.nomina_empleado
    if (!acc[key]) {
      acc[key] = {
        nombre: d.beneficiario_nombre || `Empleado #${d.beneficiario}`,
        identificacion: d.beneficiario_identificacion || '',
        codigo: d.empleado_codigo || '',
        devengado: 0,
        deduccion: 0,
        aporte: 0,
      }
    }
    const valor = Number(d.valor)
    if (d.tipo_concepto === 'DEVENGADO') acc[key].devengado += valor
    else if (d.tipo_concepto === 'DEDUCCION') acc[key].deduccion += valor
    else if (d.tipo_concepto === 'APORTE_PATRONAL') acc[key].aporte += valor
    return acc
  }, {})

  // Agrupar por tipo_concepto (vista original)
  const porConcepto = egreso.detalles.reduce<Record<string, DetalleEgresoNomina[]>>((acc, d) => {
    const key = d.tipo_concepto
    if (!acc[key]) acc[key] = []
    acc[key].push(d)
    return acc
  }, {})

  const labels: Record<string, string> = {
    DEVENGADO: 'Devengados',
    DEDUCCION: 'Deducciones',
    APORTE_PATRONAL: 'Aportes Patronales',
  }

  return (
    <div className="space-y-4 p-4 bg-muted/20 rounded-lg">
      {/* Header */}
      <div className="flex justify-between items-center">
        <h3 className="text-lg font-semibold">CE-NOM-{egreso.numero}</h3>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={onVistaPrevia} className="text-xs">
            <Eye className="h-3.5 w-3.5 mr-1" /> Vista Previa
          </Button>
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${estadoColor[egreso.estado] || ''}`}>
            {egreso.estado_display}
          </span>
        </div>
      </div>
      <p className="text-muted-foreground">{egreso.concepto}</p>

      {/* Totales */}
      <div className="grid grid-cols-4 gap-4">
        <div className="bg-background p-3 rounded-md">
          <p className="text-xs text-muted-foreground">Total Devengados</p>
          <p className="text-lg font-semibold">{formatCurrency(egreso.total_devengados)}</p>
        </div>
        <div className="bg-background p-3 rounded-md">
          <p className="text-xs text-muted-foreground">Total Deducciones</p>
          <p className="text-lg font-semibold">{formatCurrency(egreso.total_deducciones)}</p>
        </div>
        <div className="bg-background p-3 rounded-md">
          <p className="text-xs text-muted-foreground">Aportes Patronales</p>
          <p className="text-lg font-semibold">
            {formatCurrency(String(Object.values(porEmpleado).reduce((s, e) => s + e.aporte, 0)))}
          </p>
        </div>
        <div className="bg-background p-3 rounded-md border-l-2 border-green-500">
          <p className="text-xs text-muted-foreground">Neto a Pagar</p>
          <p className="text-lg font-semibold text-green-600">{formatCurrency(egreso.total_neto)}</p>
        </div>
      </div>

      {/* Toggle vista */}
      <div className="flex gap-1 border-b">
        <button
          className={`px-3 py-1.5 text-xs font-medium transition-colors border-b-2 ${
            vista === 'empleado'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
          onClick={() => setVista('empleado')}
        >
          Por Empleado
        </button>
        <button
          className={`px-3 py-1.5 text-xs font-medium transition-colors border-b-2 ${
            vista === 'concepto'
              ? 'border-primary text-primary'
              : 'border-transparent text-muted-foreground hover:text-foreground'
          }`}
          onClick={() => setVista('concepto')}
        >
          Por Concepto
        </button>
      </div>

      {/* Vista por Empleado */}
      {vista === 'empleado' && (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b bg-muted/50">
                <th className="text-left p-2 font-medium">Código</th>
                <th className="text-left p-2 font-medium">Empleado</th>
                <th className="text-left p-2 font-medium">Identificación</th>
                <th className="text-right p-2 font-medium">Devengado</th>
                <th className="text-right p-2 font-medium">Deducción</th>
                <th className="text-right p-2 font-medium">Aporte Pat.</th>
                <th className="text-right p-2 font-medium">Neto</th>
                <th className="text-center p-2 font-medium w-10"></th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(porEmpleado).map(([key, emp]) => (
                <tr key={key} className="border-b hover:bg-muted/30">
                  <td className="p-2 font-mono text-xs">{emp.codigo}</td>
                  <td className="p-2">{emp.nombre}</td>
                  <td className="p-2 font-mono text-xs">{emp.identificacion}</td>
                  <td className="p-2 text-right font-mono">{formatCurrency(String(emp.devengado))}</td>
                  <td className="p-2 text-right font-mono">{formatCurrency(String(emp.deduccion))}</td>
                  <td className="p-2 text-right font-mono">{formatCurrency(String(emp.aporte))}</td>
                  <td className="p-2 text-right font-mono font-semibold">
                    {formatCurrency(String(emp.devengado - emp.deduccion))}
                  </td>
                  <td className="p-2 text-center">
                    <button
                      onClick={() => onReciboEmpleado(Number(key))}
                      className="p-1 rounded hover:bg-muted transition-colors text-muted-foreground hover:text-foreground"
                      title="Recibo individual"
                    >
                      <Receipt className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="border-t-2 font-semibold">
                <td className="p-2" colSpan={4}>Total ({Object.keys(porEmpleado).length} empleados)</td>
                <td className="p-2 text-right font-mono">{formatCurrency(egreso.total_devengados)}</td>
                <td className="p-2 text-right font-mono">{formatCurrency(egreso.total_deducciones)}</td>
                <td className="p-2 text-right font-mono">
                  {formatCurrency(
                    String(Object.values(porEmpleado).reduce((s, e) => s + e.aporte, 0))
                  )}
                </td>
                <td className="p-2 text-right font-mono">{formatCurrency(egreso.total_neto)}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      )}

      {/* Vista por Concepto (original) */}
      {vista === 'concepto' && (
        <>
          {Object.entries(porConcepto).map(([tipo, items]) => (
            <div key={tipo}>
              <h4 className="font-medium mb-2">{labels[tipo] || tipo}</h4>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b">
                    <th className="text-left p-2">Empleado</th>
                    <th className="text-left p-2">Concepto</th>
                    <th className="text-right p-2">Valor</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map(d => (
                    <tr key={d.id} className="border-b">
                      <td className="p-2 text-xs text-muted-foreground">{d.beneficiario_nombre || `#${d.beneficiario}`}</td>
                      <td className="p-2">{d.concepto}</td>
                      <td className="p-2 text-right font-mono">{formatCurrency(d.valor)}</td>
                    </tr>
                  ))}
                  <tr className="border-t font-semibold">
                    <td className="p-2" colSpan={2}>Subtotal {labels[tipo] || tipo}</td>
                    <td className="p-2 text-right font-mono">
                      {formatCurrency(String(items.reduce((s, d) => s + Number(d.valor), 0)))}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          ))}
        </>
      )}
    </div>
  )
}

function PILATable({
  pagos,
  loading,
  onSelect,
}: {
  pagos: ComprobantePagoPILA[]
  loading: boolean
  onSelect: (p: ComprobantePagoPILA) => void
}) {
  if (loading) return <div className="flex justify-center p-8"><div className="animate-spin h-8 w-8 border-4 border-primary border-t-transparent rounded-full" /></div>
  if (!pagos?.length) return <p className="text-muted-foreground text-center py-8">No hay comprobantes PILA</p>

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b bg-muted/50">
            <th className="text-left p-3 font-medium">N°</th>
            <th className="text-left p-3 font-medium">Período</th>
            <th className="text-left p-3 font-medium">Fecha Liquidación</th>
            <th className="text-right p-3 font-medium">Salud</th>
            <th className="text-right p-3 font-medium">Pensión</th>
            <th className="text-right p-3 font-medium">ARL</th>
            <th className="text-right p-3 font-medium">Parafiscales</th>
            <th className="text-right p-3 font-medium">Total</th>
            <th className="text-center p-3 font-medium">Estado</th>
          </tr>
        </thead>
        <tbody>
          {pagos.map(p => (
            <tr
              key={p.id}
              className="border-b hover:bg-muted/30 cursor-pointer transition-colors"
              onClick={() => onSelect(p)}
            >
              <td className="p-3 font-mono">{p.numero}</td>
              <td className="p-3">{p.periodo_cotizacion}</td>
              <td className="p-3">{p.fecha_liquidacion}</td>
              <td className="p-3 text-right font-mono">{formatCurrency(p.total_aportes_salud)}</td>
              <td className="p-3 text-right font-mono">{formatCurrency(p.total_aportes_pension)}</td>
              <td className="p-3 text-right font-mono">{formatCurrency(p.total_aportes_arl)}</td>
              <td className="p-3 text-right font-mono">{formatCurrency(p.total_parafiscales)}</td>
              <td className="p-3 text-right font-mono font-semibold">{formatCurrency(p.total_general)}</td>
              <td className="p-3 text-center">
                <span className={`px-2 py-1 rounded-full text-xs font-medium ${estadoColor[p.estado] || ''}`}>
                  {p.estado_display}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function PILADetalle({
  pago,
  onRegistrarPago,
}: {
  pago: ComprobantePagoPILA
  onRegistrarPago: (id: number, fecha_pago: string, numero_planilla?: string) => Promise<void>
}) {
  const [mostrarFormPago, setMostrarFormPago] = useState(false)
  const [fechaPago, setFechaPago] = useState(new Date().toISOString().split('T')[0])
  const [numeroPlanilla, setNumeroPlanilla] = useState(pago.numero_planilla || '')
  const [guardando, setGuardando] = useState(false)

  const handleRegistrarPago = async () => {
    if (!fechaPago) return
    setGuardando(true)
    await onRegistrarPago(pago.id, fechaPago, numeroPlanilla || undefined)
    setGuardando(false)
    setMostrarFormPago(false)
  }

  const puedeRegistrarPago = pago.estado !== 'PAGADO' && pago.estado !== 'ANULADO'

  return (
    <div className="space-y-4 p-4 bg-muted/20 rounded-lg">
      <div className="flex justify-between items-center">
        <h3 className="text-lg font-semibold">PILA-{pago.numero}</h3>
        <div className="flex items-center gap-2">
          {puedeRegistrarPago && (
            <Button
              size="sm"
              variant="outline"
              className="text-xs border-emerald-500 text-emerald-700 hover:bg-emerald-50"
              onClick={() => setMostrarFormPago(v => !v)}
            >
              <CreditCard className="h-3.5 w-3.5 mr-1" />
              Registrar Pago
            </Button>
          )}
          <span className={`px-3 py-1 rounded-full text-sm font-medium ${estadoColor[pago.estado] || ''}`}>
            {pago.estado_display}
          </span>
        </div>
      </div>

      {/* Formulario inline de pago */}
      {mostrarFormPago && puedeRegistrarPago && (
        <div className="border border-emerald-200 bg-emerald-50 rounded-lg p-4 space-y-3">
          <p className="text-sm font-medium text-emerald-800">Registrar pago de la planilla PILA</p>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">
                Fecha de pago <span className="text-red-500">*</span>
              </label>
              <input
                type="date"
                value={fechaPago}
                onChange={e => setFechaPago(e.target.value)}
                title="Fecha de pago de la planilla PILA"
                className="w-full border rounded-md px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-gray-700 mb-1">
                N° Planilla (opcional)
              </label>
              <input
                type="text"
                value={numeroPlanilla}
                onChange={e => setNumeroPlanilla(e.target.value)}
                placeholder="Ej: 36189234"
                className="w-full border rounded-md px-3 py-1.5 text-sm focus:outline-none focus:ring-2 focus:ring-emerald-400"
              />
            </div>
          </div>
          <div className="flex gap-2 justify-end">
            <Button size="sm" variant="ghost" onClick={() => setMostrarFormPago(false)}>Cancelar</Button>
            <Button
              size="sm"
              className="bg-emerald-600 hover:bg-emerald-700 text-white"
              disabled={!fechaPago || guardando}
              onClick={handleRegistrarPago}
            >
              {guardando ? 'Guardando...' : 'Confirmar Pago'}
            </Button>
          </div>
        </div>
      )}

      <p className="text-muted-foreground">
        Período: {pago.periodo_cotizacion} | Planilla: {pago.numero_planilla || 'N/A'}
        {pago.fecha_pago && <span className="ml-2 text-emerald-700 font-medium">· Pagado: {pago.fecha_pago}</span>}
      </p>

      <div className="grid grid-cols-5 gap-3">
        {[
          { label: 'Salud', value: pago.total_aportes_salud },
          { label: 'Pensión', value: pago.total_aportes_pension },
          { label: 'ARL', value: pago.total_aportes_arl },
          { label: 'Parafiscales', value: pago.total_parafiscales },
          { label: 'Total General', value: pago.total_general },
        ].map(item => (
          <div key={item.label} className="bg-background p-3 rounded-md">
            <p className="text-xs text-muted-foreground">{item.label}</p>
            <p className="text-lg font-semibold">{formatCurrency(item.value)}</p>
          </div>
        ))}
      </div>

      {(pago.detalles_empleado?.length ?? 0) > 0 && (
        <div>
          <h4 className="font-medium mb-2">Detalle por Empleado</h4>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b">
                  <th className="text-left p-2">Empleado</th>
                  <th className="text-right p-2">IBC Salud</th>
                  <th className="text-right p-2">Salud Emp.</th>
                  <th className="text-right p-2">Salud Pat.</th>
                  <th className="text-right p-2">Pensión Emp.</th>
                  <th className="text-right p-2">Pensión Pat.</th>
                  <th className="text-right p-2">ARL</th>
                  <th className="text-right p-2">Caja</th>
                  <th className="text-right p-2">ICBF</th>
                  <th className="text-right p-2">SENA</th>
                  <th className="text-right p-2 font-semibold">Total</th>
                </tr>
              </thead>
              <tbody>
                {pago.detalles_empleado.map((d: DetalleEmpleadoPILA) => (
                  <tr key={d.id} className="border-b">
                    <td className="p-2">{d.beneficiario_nombre || `#${d.beneficiario}`}</td>
                    <td className="p-2 text-right font-mono">{formatCurrency(d.ibc_salud)}</td>
                    <td className="p-2 text-right font-mono">{formatCurrency(d.aporte_salud_empleado)}</td>
                    <td className="p-2 text-right font-mono">{formatCurrency(d.aporte_salud_patronal)}</td>
                    <td className="p-2 text-right font-mono">{formatCurrency(d.aporte_pension_empleado)}</td>
                    <td className="p-2 text-right font-mono">{formatCurrency(d.aporte_pension_patronal)}</td>
                    <td className="p-2 text-right font-mono">{formatCurrency(d.aporte_arl)}</td>
                    <td className="p-2 text-right font-mono">{formatCurrency(d.aporte_caja)}</td>
                    <td className="p-2 text-right font-mono">{formatCurrency(d.aporte_icbf)}</td>
                    <td className="p-2 text-right font-mono">{formatCurrency(d.aporte_sena)}</td>
                    <td className="p-2 text-right font-mono font-semibold">{formatCurrency(d.total_empleado)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

export default function ComprobantesNominaPage() {
  const [tab, setTab] = useState<'egresos' | 'pila' | 'por-empleado'>('egresos')
  const { egresos, egresoSeleccionado, loading: loadingEgresos, seleccionarEgreso } = useEgresosNomina()
  const { pagos, pagoSeleccionado, loading: loadingPILA, seleccionarPago, registrarPago } = usePagosPILA()
  const [vistaPrevia, setVistaPrevia] = useState<ComprobanteEgresoNomina | null>(null)
  const [reciboEmpleado, setReciboEmpleado] = useState<{ egreso: ComprobanteEgresoNomina; empleadoId: number } | null>(null)

  const tabs = [
    { key: 'egresos' as const, label: 'Egresos Nómina', icon: FileText },
    { key: 'pila' as const, label: 'Pagos PILA', icon: Shield },
    { key: 'por-empleado' as const, label: 'Por Empleado', icon: User },
  ]

  return (
    <div className="space-y-6">
      {/* Vista Previa Overlay */}
      {vistaPrevia && (
        <VistaPreviewEgresoNomina egreso={vistaPrevia} onCerrar={() => setVistaPrevia(null)} />
      )}
      {reciboEmpleado && (
        <ReciboEgresoEmpleado
          egreso={reciboEmpleado.egreso}
          empleadoId={reciboEmpleado.empleadoId}
          onCerrar={() => setReciboEmpleado(null)}
        />
      )}

      <div>
        <h1 className="text-2xl font-bold">Comprobantes de Nómina</h1>
        <p className="text-muted-foreground">Egresos de nómina y planilla PILA</p>
      </div>

      {/* Tabs con iconos */}
      <div className="flex gap-1 border-b">
        {tabs.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            className={`flex items-center gap-1.5 px-4 py-2 text-sm font-medium transition-colors border-b-2 ${
              tab === key
                ? 'border-primary text-primary'
                : 'border-transparent text-muted-foreground hover:text-foreground'
            }`}
            onClick={() => setTab(key)}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="bg-card rounded-lg border shadow-sm">
        {tab === 'egresos' && (
          <>
            <EgresosTable egresos={egresos} loading={loadingEgresos} onSelect={seleccionarEgreso} />
            {egresoSeleccionado && (
              <div className="p-4 border-t">
                <div className="flex justify-end mb-2">
                  <button
                    className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
                    onClick={() => seleccionarEgreso(null)}
                  >
                    <X className="h-3.5 w-3.5" /> Cerrar detalle
                  </button>
                </div>
                <EgresoDetalle
                  egreso={egresoSeleccionado}
                  onVistaPrevia={() => setVistaPrevia(egresoSeleccionado)}
                  onReciboEmpleado={(empId) => setReciboEmpleado({ egreso: egresoSeleccionado, empleadoId: empId })}
                />
              </div>
            )}
          </>
        )}

        {tab === 'pila' && (
          <>
            <PILATable pagos={pagos} loading={loadingPILA} onSelect={seleccionarPago} />
            {pagoSeleccionado && (
              <div className="p-4 border-t">
                <div className="flex justify-end mb-2">
                  <button
                    className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1"
                    onClick={() => seleccionarPago(null)}
                  >
                    <X className="h-3.5 w-3.5" /> Cerrar detalle
                  </button>
                </div>
                <PILADetalle pago={pagoSeleccionado} onRegistrarPago={registrarPago} />
              </div>
            )}
          </>
        )}

        {tab === 'por-empleado' && (
          <div className="p-4">
            <ReporteEgresoPorEmpleado />
          </div>
        )}
      </div>
    </div>
  )
}
