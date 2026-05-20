/**
 * Recibo Individual de Egreso de Nómina por Empleado (Comprobante de Pago / Desprendible)
 * Diseño moderno con soporte claro/oscuro — paleta contabilidad (purple/indigo)
 * Vista previa con Tailwind + impresión con CSS inline en ventana separada
 */

import { X, Printer } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { ComprobanteEgresoNomina, DetalleEgresoNomina } from '../types/comprobantes-nomina.types'
import { useState, useEffect } from 'react'
import { empresaService } from '@/modules/gestion-empresas/services/empresa.service'
import type { Empresa } from '@/modules/gestion-empresas/types/empresa.types'

interface ReciboEmpleadoProps {
  egreso: ComprobanteEgresoNomina
  empleadoId: number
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

/* ── Estilos CSS para la ventana de impresión ─────────────────────────── */
const PRINT_STYLES = `
  @page { margin: 1cm; size: letter; }
  * { margin: 0; padding: 0; box-sizing: border-box; print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  body { font-family: 'Space Grotesk', ui-sans-serif, system-ui, sans-serif; line-height: 1.6; color: #1F2937; font-size: 11px; padding: 1cm; background: white; }
  table { width: 100%; border-collapse: collapse; }
  th, td { padding: 5px 8px; border: 1px solid #E5E7EB; font-size: 11px; }
  th { background: #F3F0FF; font-weight: 600; font-size: 10px; text-transform: uppercase; color: #6D28D9; }
  .text-right { text-align: right; }
  .font-mono { font-family: 'IBM Plex Mono', ui-monospace, Consolas, monospace; }
  .total-row { font-weight: 600; background: #F3F0FF; }
  .total-row td { color: #6D28D9; border-top: 2px solid #7C3AED; }
  .divider { border: none; border-top: 1px dashed #D1D5DB; margin: 16px 0; }
  .footer-note { font-size: 9px; text-align: center; color: #9CA3AF; margin-top: 12px; }
`

export default function ReciboEgresoEmpleado({ egreso, empleadoId, onCerrar }: ReciboEmpleadoProps) {
  const [empresa, setEmpresa] = useState<Empresa | null>(null)

  useEffect(() => {
    empresaService.getEmpresa().then(setEmpresa).catch(() => {})
  }, [])

  const detalles = egreso.detalles.filter(d => d.nomina_empleado === empleadoId)
  if (!detalles.length) return null

  const primera = detalles[0]
  const nombre = primera.beneficiario_nombre || `Empleado #${primera.beneficiario}`
  const identificacion = primera.beneficiario_identificacion || ''
  const codigo = primera.empleado_codigo || ''

  const devengados = detalles.filter(d => d.tipo_concepto === 'DEVENGADO')
  const deducciones = detalles.filter(d => d.tipo_concepto === 'DEDUCCION')
  const aportes = detalles.filter(d => d.tipo_concepto === 'APORTE_PATRONAL')

  const totalDev = devengados.reduce((s, d) => s + Number(d.valor), 0)
  const totalDed = deducciones.reduce((s, d) => s + Number(d.valor), 0)
  const neto = totalDev - totalDed

  const handleImprimir = () => {
    const contenido = document.querySelector('.print-content-recibo')
    if (!contenido) return
    const ventana = window.open('', '_blank', 'width=800,height=600')
    if (!ventana) return
    ventana.document.write(`<!DOCTYPE html><html><head>
      <meta charset="utf-8"><title>Recibo Nómina - ${nombre}</title>
      <style>${PRINT_STYLES}</style>
    </head><body>${contenido.innerHTML}<hr class="divider"><p class="footer-note">Copia para el empleado — Conserve este comprobante</p></body></html>`)
    ventana.document.close()
    setTimeout(() => ventana.print(), 300)
  }

  const renderConceptos = (items: DetalleEgresoNomina[], titulo: string) => {
    if (!items.length) return null
    const total = items.reduce((s, d) => s + Number(d.valor), 0)
    return (
      <div>
        <div className="inline-block rounded px-2 py-0.5 mb-1.5 text-[10px] font-bold uppercase tracking-wide text-purple-700 bg-purple-50">{titulo}</div>
        <table className="w-full border-collapse text-[11px]">
          <thead>
            <tr>
              <th className="text-left px-2 py-1.5 bg-purple-50 text-purple-700 text-[10px] font-semibold uppercase border border-gray-200">Concepto</th>
              <th className="text-right px-2 py-1.5 bg-purple-50 text-purple-700 text-[10px] font-semibold uppercase border border-gray-200 w-[100px]">Valor</th>
            </tr>
          </thead>
          <tbody>
            {items.map(d => (
              <tr key={d.id}>
                <td className="px-2 py-1 border border-gray-200 text-gray-700">{d.concepto}</td>
                <td className="px-2 py-1 border border-gray-200 text-right font-mono text-gray-800">{formatCurrency(d.valor)}</td>
              </tr>
            ))}
            <tr className="total-row">
              <td className="px-2 py-1.5 border border-gray-200 font-semibold text-purple-700 bg-purple-50 border-t-2 border-t-purple-500">Total {titulo}</td>
              <td className="px-2 py-1.5 border border-gray-200 text-right font-mono font-semibold text-purple-700 bg-purple-50 border-t-2 border-t-purple-500">{formatCurrency(String(total))}</td>
            </tr>
          </tbody>
        </table>
      </div>
    )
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
            <h2 className="text-sm font-semibold tracking-tight">Recibo de Nómina — {nombre}</h2>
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
        <div className="print-content-recibo bg-white text-gray-800 p-8 font-sans text-[11px] leading-relaxed">

          {/* Header — borde púrpura + gradiente lavanda */}
          <div className="flex items-center border-2 border-purple-500 rounded-md px-4 py-3 mb-4 bg-gradient-to-br from-[#FAFAFE] to-[#F3F0FF]">
            {empresa?.logotipo_url && (
              <img src={empresa.logotipo_url} alt="Logo" className="h-[45px] mr-4 object-contain" />
            )}
            <div className="flex-1 text-center">
              <div className="text-sm font-bold text-gray-800">{empresa?.razon_social || empresa?.nombre || 'EMPRESA'}</div>
              <div className="text-[10px] text-gray-500 mt-px">NIT: {empresa?.nit || ''}</div>
              <div className="text-[11px] font-bold mt-1.5 text-purple-700 tracking-wide">COMPROBANTE INDIVIDUAL DE NÓMINA</div>
            </div>
            <div className="text-right text-[10px] text-gray-600">
              <div className="font-semibold">CE-NOM-{egreso.numero}</div>
              <div className="mt-1">{formatearFecha(egreso.fecha)}</div>
            </div>
          </div>

          {/* Datos del Empleado — grid con fondo sutil */}
          <div className="grid grid-cols-2 gap-x-4 gap-y-1.5 border border-gray-200 rounded-md px-4 py-3 mb-4 bg-gray-50/80">
            <div>
              <div className="text-[9px] text-gray-500 uppercase tracking-wider">Nombre del Empleado</div>
              <div className="font-semibold text-gray-800">{nombre}</div>
            </div>
            <div>
              <div className="text-[9px] text-gray-500 uppercase tracking-wider">Identificación</div>
              <div className="font-semibold text-gray-800 font-mono">{identificacion}</div>
            </div>
            <div>
              <div className="text-[9px] text-gray-500 uppercase tracking-wider">Código</div>
              <div className="font-semibold text-gray-800 font-mono">{codigo}</div>
            </div>
            <div>
              <div className="text-[9px] text-gray-500 uppercase tracking-wider">Período</div>
              <div className="font-semibold text-gray-800">{egreso.concepto}</div>
            </div>
          </div>

          {/* Devengados y Deducciones en 2 columnas */}
          <div className="grid grid-cols-2 gap-4 mb-4">
            {renderConceptos(devengados, 'Devengados')}
            {renderConceptos(deducciones, 'Deducciones')}
          </div>

          {/* Aportes patronales (ancho completo) */}
          {aportes.length > 0 && (
            <div className="mb-4">
              {renderConceptos(aportes, 'Aportes Patronales')}
            </div>
          )}

          {/* Neto a Pagar — caja destacada verde */}
          <div className="border-2 border-emerald-500 rounded-lg px-4 py-3 text-center my-4 bg-emerald-50">
            <div className="text-[10px] font-semibold text-emerald-600 uppercase tracking-wider">NETO A PAGAR</div>
            <div className="text-xl font-bold text-emerald-600 font-mono mt-0.5">{formatCurrency(String(neto))}</div>
          </div>

          {/* Firmas */}
          <div className="flex justify-between mt-14">
            <div className="text-center w-[40%]">
              <div className="border-t border-gray-500 pt-1.5 mt-14 text-[10px] text-gray-500">Empleador</div>
            </div>
            <div className="text-center w-[40%]">
              <div className="border-t border-gray-500 pt-1.5 mt-14 text-[10px] text-gray-500">Empleado — Recibido conforme</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
