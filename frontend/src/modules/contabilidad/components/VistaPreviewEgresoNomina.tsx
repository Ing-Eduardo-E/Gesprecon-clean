/**
 * Vista Previa de Comprobante de Egreso de Nómina para Impresión
 * Diseño moderno con soporte claro/oscuro — paleta contabilidad (purple/indigo)
 * Vista previa con Tailwind + impresión con CSS inline en ventana separada
 */

import { useState, useEffect } from 'react'
import { X, Printer } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { ComprobanteEgresoNomina, DetalleEgresoNomina } from '../types/comprobantes-nomina.types'
import { empresaService } from '@/modules/gestion-empresas/services/empresa.service'
import type { Empresa } from '@/modules/gestion-empresas/types/empresa.types'

interface VistaPreviewEgresoNominaProps {
  egreso: ComprobanteEgresoNomina
  onCerrar: () => void
}

const formatCurrency = (value: string | number | null | undefined) => {
  const n = Number(value)
  return isNaN(n) ? '$ 0' : new Intl.NumberFormat('es-CO', { style: 'currency', currency: 'COP', minimumFractionDigits: 2 }).format(n)
}

const formatearFecha = (fecha: string): string => {
  if (!fecha) return ''
  const date = new Date(fecha + 'T00:00:00')
  return date.toLocaleDateString('es-CO', { day: '2-digit', month: 'long', year: 'numeric' })
}

const badgeEstadoClases = (estado: string): string => {
  const map: Record<string, string> = {
    APROBADO: 'bg-[#EDE9FE] text-[#6D28D9] border border-[#C4B5FD]',
    PAGADO:   'bg-[#DCFCE7] text-[#166534] border border-[#BBF7D0]',
    BORRADOR: 'bg-[#F3F4F6] text-[#374151] border border-[#D1D5DB]',
    ANULADO:  'bg-[#FEE2E2] text-[#991B1B] border border-[#FECACA]',
  }
  return map[estado] ?? map.BORRADOR
}

/* ── Estilos CSS para la ventana de impresión ─────────────────────────── */
const PRINT_STYLES = `
  @page { margin: 1cm; size: letter; }
  @media print { html, body { margin: 0 !important; padding: 0.5cm !important; } }
  * { margin: 0; padding: 0; box-sizing: border-box; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  body { font-family: 'Space Grotesk', ui-sans-serif, system-ui, sans-serif; line-height: 1.5; color: #1F2937; font-size: 11px; padding: 0.5rem; background: white; }
  table { width: 100%; border-collapse: collapse; }
  th, td { padding: 5px 8px; text-align: left; border-bottom: 1px solid #E5E7EB; }
  th { background: #F3F0FF; font-weight: 600; font-size: 10px; text-transform: uppercase; color: #6D28D9; }
  .text-right { text-align: right; }
  .font-mono { font-family: 'IBM Plex Mono', ui-monospace, Consolas, monospace; }
  .font-bold { font-weight: 700; }
  .font-semibold { font-weight: 600; }
`

export default function VistaPreviewEgresoNomina({ egreso, onCerrar }: VistaPreviewEgresoNominaProps) {
  const [empresa, setEmpresa] = useState<Empresa | null>(null)

  useEffect(() => {
    empresaService.getEmpresa().then(setEmpresa).catch(() => {})
  }, [])

  const porEmpleado = egreso.detalles.reduce<
    Record<number, { nombre: string; identificacion: string; codigo: string; devengado: number; deduccion: number; aporte: number; conceptos: DetalleEgresoNomina[] }>
  >((acc, d) => {
    const key = d.nomina_empleado
    if (!acc[key]) {
      acc[key] = {
        nombre: d.beneficiario_nombre || `Empleado #${d.beneficiario}`,
        identificacion: d.beneficiario_identificacion || '',
        codigo: d.empleado_codigo || '',
        devengado: 0, deduccion: 0, aporte: 0,
        conceptos: [],
      }
    }
    acc[key].conceptos.push(d)
    const valor = Number(d.valor)
    if (d.tipo_concepto === 'DEVENGADO') acc[key].devengado += valor
    else if (d.tipo_concepto === 'DEDUCCION') acc[key].deduccion += valor
    else if (d.tipo_concepto === 'APORTE_PATRONAL') acc[key].aporte += valor
    return acc
  }, {})

  const empleados = Object.values(porEmpleado)
  const totalAportes = empleados.reduce((s, e) => s + e.aporte, 0)

  const handleImprimir = () => {
    const contenido = document.querySelector('.print-content-egreso')
    if (!contenido) return
    const ventana = window.open('', '_blank', 'width=800,height=600')
    if (!ventana) return
    ventana.document.write(`<!DOCTYPE html><html><head>
      <meta charset="utf-8"><title>CE-NOM-${egreso.numero}</title>
      <style>${PRINT_STYLES}</style>
    </head><body>${contenido.innerHTML}</body></html>`)
    ventana.document.close()
    setTimeout(() => ventana.print(), 300)
  }

  return (
    <div className="fixed inset-0 z-[9999] flex items-center justify-center">
      {/* Backdrop oscuro */}
      <div className="absolute inset-0 bg-black/70 z-[1]" onClick={onCerrar} />

      {/* Contenedor principal */}
      <div className="relative z-[2] w-[95%] max-w-[21cm] max-h-[92vh] overflow-y-auto rounded-lg shadow-2xl">
        {/* Toolbar — variables de contabilidad (se adapta a claro/oscuro) */}
        <div className="sticky top-0 z-50 flex items-center justify-between px-5 py-3 rounded-t-lg border-b backdrop-blur-sm bg-cont-bg-card border-cont-border text-cont-text print:hidden">
          <div className="flex items-center gap-3">
            <div className="w-1.5 h-6 rounded-full bg-purple-500" />
            <h2 className="text-sm font-semibold tracking-tight">Vista Previa — CE-NOM-{egreso.numero}</h2>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={handleImprimir} className="border-cont-border text-cont-text hover:bg-cont-bg-surface">
              <Printer className="h-4 w-4 mr-1.5" /> Imprimir
            </Button>
            <Button variant="ghost" size="sm" onClick={onCerrar} className="text-cont-text-muted hover:text-cont-text">
              <X className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {/* ── Papel blanco (simulación de hoja impresa) ─────────────────── */}
        <div className="print-content-egreso bg-white text-gray-800 p-8 font-sans text-[11px] leading-relaxed">

          {/* Header — borde púrpura + gradiente lavanda */}
          <div className="flex items-center border-2 border-purple-500 rounded-md px-4 py-3 mb-4 bg-gradient-to-br from-[#FAFAFE] to-[#F3F0FF]">
            {empresa?.logotipo_url && (
              <img src={empresa.logotipo_url} alt="Logo" className="h-[50px] mr-4 object-contain" />
            )}
            <div className="flex-1 text-center">
              <div className="text-sm font-bold text-gray-800">{empresa?.razon_social || empresa?.nombre || 'EMPRESA'}</div>
              <div className="text-[10px] text-gray-500 mt-px">NIT: {empresa?.nit || ''}</div>
              <div className="text-xs font-bold mt-1.5 text-purple-700 tracking-wide">COMPROBANTE DE EGRESO DE NÓMINA</div>
              <div className="text-[10px] text-gray-600">N° CE-NOM-{egreso.numero}</div>
            </div>
            <div className="text-right">
              <span className={`inline-block px-2.5 py-0.5 rounded-xl text-[10px] font-semibold ${badgeEstadoClases(egreso.estado)}`}>{egreso.estado_display}</span>
              <div className="text-[10px] mt-1.5 text-gray-600">Fecha: {formatearFecha(egreso.fecha)}</div>
            </div>
          </div>

          {/* Concepto */}
          <div className="mb-4">
            <div className="font-bold text-xs mb-1.5 pb-1 border-b-2 border-purple-500 text-purple-700 tracking-wide">Concepto</div>
            <p className="text-[11px] text-gray-700">{egreso.concepto}</p>
          </div>

          {/* Totales — grid de 4 cajas */}
          <div className="grid grid-cols-4 gap-2.5 mb-4">
            <div className="border border-gray-200 px-2.5 py-2 rounded-md bg-gray-50/80">
              <div className="text-[9px] text-gray-500 uppercase tracking-wider">Total Devengados</div>
              <div className="text-sm font-bold text-gray-800 font-mono">{formatCurrency(egreso.total_devengados)}</div>
            </div>
            <div className="border border-gray-200 px-2.5 py-2 rounded-md bg-gray-50/80">
              <div className="text-[9px] text-gray-500 uppercase tracking-wider">Total Deducciones</div>
              <div className="text-sm font-bold text-gray-800 font-mono">{formatCurrency(egreso.total_deducciones)}</div>
            </div>
            <div className="border border-gray-200 px-2.5 py-2 rounded-md bg-gray-50/80">
              <div className="text-[9px] text-gray-500 uppercase tracking-wider">Aportes Patronales</div>
              <div className="text-sm font-bold text-gray-800 font-mono">{formatCurrency(String(totalAportes))}</div>
            </div>
            <div className="border-2 border-emerald-500 px-2.5 py-2 rounded-md bg-emerald-50">
              <div className="text-[9px] text-gray-500 uppercase tracking-wider">Neto a Pagar</div>
              <div className="text-sm font-bold text-emerald-600 font-mono">{formatCurrency(egreso.total_neto)}</div>
            </div>
          </div>

          {/* Detalle por Empleado */}
          <div className="mb-4">
            <div className="font-bold text-xs mb-1.5 pb-1 border-b-2 border-purple-500 text-purple-700 tracking-wide">Detalle por Empleado ({empleados.length})</div>
            <table className="w-full border-collapse text-[11px]">
              <thead>
                <tr>
                  <th className="text-left px-2 py-1.5 bg-purple-50 text-purple-700 text-[10px] font-semibold uppercase border-b border-gray-200">Código</th>
                  <th className="text-left px-2 py-1.5 bg-purple-50 text-purple-700 text-[10px] font-semibold uppercase border-b border-gray-200">Empleado</th>
                  <th className="text-left px-2 py-1.5 bg-purple-50 text-purple-700 text-[10px] font-semibold uppercase border-b border-gray-200">Identificación</th>
                  <th className="text-right px-2 py-1.5 bg-purple-50 text-purple-700 text-[10px] font-semibold uppercase border-b border-gray-200">Devengado</th>
                  <th className="text-right px-2 py-1.5 bg-purple-50 text-purple-700 text-[10px] font-semibold uppercase border-b border-gray-200">Deducción</th>
                  <th className="text-right px-2 py-1.5 bg-purple-50 text-purple-700 text-[10px] font-semibold uppercase border-b border-gray-200">Aporte Pat.</th>
                  <th className="text-right px-2 py-1.5 bg-purple-50 text-purple-700 text-[10px] font-semibold uppercase border-b border-gray-200">Neto</th>
                </tr>
              </thead>
              <tbody>
                {empleados.map((emp, i) => (
                  <tr key={i} className="border-b border-gray-100">
                    <td className="px-2 py-1 font-mono text-gray-600">{emp.codigo}</td>
                    <td className="px-2 py-1 font-medium text-gray-800">{emp.nombre}</td>
                    <td className="px-2 py-1 font-mono text-gray-600">{emp.identificacion}</td>
                    <td className="px-2 py-1 text-right font-mono text-gray-700">{formatCurrency(String(emp.devengado))}</td>
                    <td className="px-2 py-1 text-right font-mono text-gray-700">{formatCurrency(String(emp.deduccion))}</td>
                    <td className="px-2 py-1 text-right font-mono text-gray-700">{formatCurrency(String(emp.aporte))}</td>
                    <td className="px-2 py-1 text-right font-mono font-semibold text-emerald-600">{formatCurrency(String(emp.devengado - emp.deduccion))}</td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr className="border-t-2 border-t-purple-500">
                  <td colSpan={3} className="px-2 py-1.5 font-bold text-purple-700">TOTAL</td>
                  <td className="px-2 py-1.5 text-right font-mono font-bold text-gray-800">{formatCurrency(egreso.total_devengados)}</td>
                  <td className="px-2 py-1.5 text-right font-mono font-bold text-gray-800">{formatCurrency(egreso.total_deducciones)}</td>
                  <td className="px-2 py-1.5 text-right font-mono font-bold text-gray-800">{formatCurrency(String(totalAportes))}</td>
                  <td className="px-2 py-1.5 text-right font-mono font-bold text-emerald-600">{formatCurrency(egreso.total_neto)}</td>
                </tr>
              </tfoot>
            </table>
          </div>

          {/* Detalle por Concepto */}
          <div className="mb-4">
            <div className="font-bold text-xs mb-1.5 pb-1 border-b-2 border-purple-500 text-purple-700 tracking-wide">Detalle por Concepto</div>
            {(['DEVENGADO', 'DEDUCCION', 'APORTE_PATRONAL'] as const).map(tipo => {
              const items = egreso.detalles.filter(d => d.tipo_concepto === tipo)
              if (!items.length) return null
              const agrupados = items.reduce<Record<string, number>>((acc, d) => {
                acc[d.concepto] = (acc[d.concepto] || 0) + Number(d.valor)
                return acc
              }, {})
              const label = tipo === 'DEVENGADO' ? 'Devengados' : tipo === 'DEDUCCION' ? 'Deducciones' : 'Aportes Patronales'
              const subtotal = Object.values(agrupados).reduce((s, v) => s + v, 0)
              return (
                <div key={tipo} className="mb-2.5">
                  <div className="inline-block rounded px-1.5 py-0.5 mb-1 text-[10px] font-semibold uppercase text-purple-700 bg-purple-50">{label}</div>
                  <table className="w-full border-collapse text-[11px]">
                    <tbody>
                      {Object.entries(agrupados).map(([concepto, valor]) => (
                        <tr key={concepto} className="border-b border-gray-100">
                          <td className="px-2 py-1 text-gray-700">{concepto}</td>
                          <td className="px-2 py-1 text-right font-mono text-gray-800 w-[120px]">{formatCurrency(String(valor))}</td>
                        </tr>
                      ))}
                      <tr className="border-t border-purple-500 font-semibold">
                        <td className="px-2 py-1 text-purple-700">Subtotal {label}</td>
                        <td className="px-2 py-1 text-right font-mono text-purple-700">{formatCurrency(String(subtotal))}</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              )
            })}
          </div>

          {/* Firmas */}
          <div className="flex justify-between mt-14">
            <div className="text-center w-[28%]">
              <div className="border-t border-gray-500 pt-1.5 mt-14 text-[10px] text-gray-500">Elaboró</div>
            </div>
            <div className="text-center w-[28%]">
              <div className="border-t border-gray-500 pt-1.5 mt-14 text-[10px] text-gray-500">Revisó</div>
            </div>
            <div className="text-center w-[28%]">
              <div className="border-t border-gray-500 pt-1.5 mt-14 text-[10px] text-gray-500">Aprobó</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
