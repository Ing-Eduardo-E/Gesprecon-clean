/**
 * ComprobanteEgresoUniversal.tsx
 *
 * Comprobante de Egreso universal para Gesprecon.
 * Soporta nómina, aportes, contratistas, gastos, retenciones, estampillas.
 *
 * - Vista previa en modal (Tailwind para responsive + dark mode)
 * - Impresión en hoja carta via ventana emergente con CSS inline
 *
 * Diseño: Formato institucional colombiano con tipografía limpia
 *         y paleta azul institucional (#1E3A5F / #2563EB)
 */

import { X, Printer } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { montoEnLetras } from '@/lib/utils/numero-a-letras'
import type { ComprobanteEgresoProps, InfoPago, AfectacionPresupuestalItem, MovimientoContableItem, CadenaPresupuestal } from './comprobante-egreso.types'

/* ═══════════════════════════════════════════════════════════════════════════
   HELPERS
   ═══════════════════════════════════════════════════════════════════════════ */

const fmtCur = (v: number | string | null | undefined): string => {
  const n = Number(v)
  if (!v || isNaN(n)) return '$ 0'
  return new Intl.NumberFormat('es-CO', {
    style: 'currency', currency: 'COP',
    minimumFractionDigits: 2, maximumFractionDigits: 2,
  }).format(n)
}

/** Formatea el monto con separador de apóstrofe estilo colombiano: $ 5'874'967 */
const fmtApostrofe = (v: number): string => {
  const str = Math.round(Math.abs(v)).toString()
  const partes: string[] = []
  for (let i = str.length; i > 0; i -= 3) {
    partes.unshift(str.slice(Math.max(0, i - 3), i))
  }
  return `$ ${partes.join("'")}`
}

const DIAS_SEMANA = ['domingo', 'lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado']
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']

const parseFecha = (fecha: string | Date): Date => {
  if (fecha instanceof Date) return fecha
  // Si es solo fecha (YYYY-MM-DD), forzar como local para evitar desfase por UTC
  if (/^\d{4}-\d{2}-\d{2}$/.test(fecha)) return new Date(fecha + 'T00:00:00')
  // Django datetime: "2026-03-31 18:45:52.152360+00:00" → reemplazar espacio por T
  const normalized = fecha.replace(' ', 'T')
  const d = new Date(normalized)
  return isNaN(d.getTime()) ? new Date(fecha + 'T00:00:00') : d
}

const fmtFechaLarga = (fecha: string | Date): string => {
  const d = parseFecha(fecha)
  if (isNaN(d.getTime())) return String(fecha)
  return `${DIAS_SEMANA[d.getDay()]}, ${d.getDate()} de ${MESES[d.getMonth()]} de ${d.getFullYear()}`
}

const fmtFechaCorta = (fecha: string | Date): { anio: string; mes: string; dia: string } => {
  const d = parseFecha(fecha)
  if (isNaN(d.getTime())) return { anio: '----', mes: '--', dia: '--' }
  return {
    anio: String(d.getFullYear()),
    mes: String(d.getMonth() + 1).padStart(2, '0'),
    dia: String(d.getDate()).padStart(2, '0'),
  }
}

/* ═══════════════════════════════════════════════════════════════════════════
   PRINT STYLES (CSS inline para ventana de impresión - tamaño carta)
   ═══════════════════════════════════════════════════════════════════════════ */

const PRINT_CSS = `
@page {
  size: letter;
  margin: 1.5cm 2cm 1.5cm 2cm;
}
@media print {
  html, body { margin: 0 !important; padding: 0 !important; }
}
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
  font-size: 10pt;
  line-height: 1.4;
  color: #1a1a1a;
  background: white;
  print-color-adjust: exact;
  -webkit-print-color-adjust: exact;
}

/* ── Sección superior de pago ── */
.pago-section {
  border: 2px solid #1E3A5F;
  border-radius: 4px;
  padding: 8px 14px;
  margin-bottom: 12px;
  background: linear-gradient(135deg, #f0f4f8 0%, #e8edf3 100%);
}
.pago-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 4px;
}
.pago-top-left {
  flex: 1;
}
.pago-top-right {
  text-align: right;
  padding-left: 14px;
}
.pago-paguese-label {
  font-size: 7.5pt;
  font-weight: 600;
  color: #777;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
.pago-paguese-nombre {
  font-size: 11pt;
  font-weight: 700;
  color: #1E3A5F;
}
.pago-valor-label {
  font-size: 7.5pt;
  font-weight: 600;
  color: #777;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
.pago-valor-monto {
  font-size: 12pt;
  font-weight: 800;
  color: #1E3A5F;
  font-family: 'Consolas', 'Courier New', monospace;
  letter-spacing: 0.5px;
}
.pago-letras {
  font-size: 8.5pt;
  text-transform: uppercase;
  color: #555;
  border-bottom: 1px solid #c8d0dc;
  padding-bottom: 5px;
  margin-bottom: 5px;
  line-height: 1.3;
}
.pago-letras-label {
  font-weight: 600;
  color: #777;
}
.pago-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 2px;
}
.pago-badge {
  display: inline-block;
  padding: 2px 8px;
  background: #1E3A5F;
  color: white;
  font-size: 7.5pt;
  font-weight: 700;
  border-radius: 3px;
  letter-spacing: 0.3px;
  text-transform: uppercase;
  white-space: nowrap;
}
.pago-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1px 12px;
  font-size: 8.5pt;
  margin-top: 3px;
}
.pago-label {
  font-weight: 600;
  color: #777;
}

/* ── Encabezado institucional ── */
.header-box {
  display: flex;
  align-items: center;
  border: 2px solid #1E3A5F;
  border-radius: 4px;
  padding: 10px 16px;
  margin-bottom: 14px;
  background: linear-gradient(135deg, #f8fafc 0%, #eef2f7 100%);
}
.header-logo {
  width: 70px;
  height: auto;
  margin-right: 14px;
  object-fit: contain;
}
.header-center {
  flex: 1;
  text-align: center;
}
.header-entity {
  font-size: 12pt;
  font-weight: 700;
  color: #1E3A5F;
  letter-spacing: 0.5px;
}
.header-nit {
  font-size: 9pt;
  color: #555;
  margin-top: 1px;
}
.header-address {
  font-size: 8.5pt;
  color: #666;
  margin-top: 1px;
}

/* ── Título del comprobante ── */
.comp-title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 2px solid #1E3A5F;
  padding-bottom: 4px;
  margin-bottom: 10px;
}
.comp-title {
  font-size: 11pt;
  font-weight: 700;
  color: #1E3A5F;
  letter-spacing: 0.5px;
}
.comp-numero {
  font-size: 12pt;
  font-weight: 700;
  color: #1E3A5F;
  font-family: 'Consolas', 'Courier New', monospace;
}

/* ── Datos del tercero ── */
.tercero-grid {
  display: grid;
  grid-template-columns: 110px 1fr;
  gap: 2px 8px;
  font-size: 9.5pt;
  margin-bottom: 12px;
  padding: 6px 0;
}
.tercero-label {
  font-weight: 600;
  color: #555;
}
.tercero-value {
  color: #1a1a1a;
}

/* ── Egreso presupuestal ── */
.egreso-pptal-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #1E3A5F;
  color: white;
  padding: 5px 12px;
  border-radius: 3px;
  font-size: 9.5pt;
  font-weight: 600;
  margin-bottom: 8px;
  letter-spacing: 0.3px;
}

/* ── Tabla de ítems ── */
table.items-table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 4px;
  font-size: 9pt;
}
table.items-table thead th {
  background: #e8edf3;
  color: #1E3A5F;
  font-weight: 700;
  font-size: 8.5pt;
  padding: 5px 6px;
  border: 1px solid #c8d0dc;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}
table.items-table tbody td {
  padding: 4px 6px;
  border: 1px solid #d4dae3;
  vertical-align: top;
}
table.items-table tbody tr:nth-child(even) {
  background: #f8fafc;
}
.td-code {
  font-family: 'Consolas', 'Courier New', monospace;
  font-size: 8.5pt;
  white-space: nowrap;
  color: #444;
}
.td-money {
  text-align: right;
  font-family: 'Consolas', 'Courier New', monospace;
  white-space: nowrap;
}
table.items-table tfoot td {
  padding: 5px 6px;
  font-weight: 700;
  border: 1px solid #c8d0dc;
  background: #e8edf3;
  color: #1E3A5F;
}

/* ── Sección descuentos / retenciones ── */
.descuentos-header {
  background: #1E3A5F;
  color: white;
  text-align: center;
  padding: 4px 10px;
  font-size: 9pt;
  font-weight: 700;
  letter-spacing: 0.5px;
  margin-top: 8px;
}
table.descuentos-table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 2px;
  font-size: 9pt;
}
table.descuentos-table thead th {
  background: #f0f3f7;
  color: #1E3A5F;
  font-weight: 600;
  font-size: 8.5pt;
  padding: 4px 6px;
  border: 1px solid #d4dae3;
}
table.descuentos-table tbody td {
  padding: 3px 6px;
  border: 1px solid #d4dae3;
}

/* ── Neto a pagar ── */
.neto-row {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 20px;
  margin-top: 10px;
  margin-bottom: 12px;
  padding: 8px 12px;
  border: 2px solid #1E3A5F;
  border-radius: 4px;
  background: #f0f4f8;
}
.neto-label {
  font-size: 10pt;
  font-weight: 600;
  color: #1E3A5F;
}
.neto-value {
  font-size: 13pt;
  font-weight: 800;
  color: #1E3A5F;
  font-family: 'Consolas', 'Courier New', monospace;
  letter-spacing: 0.5px;
}

/* ── Concepto del pago ── */
.concepto-section {
  margin-bottom: 12px;
  font-size: 9.5pt;
  line-height: 1.3;
}
.concepto-label {
  font-weight: 600;
  color: #555;
}
.concepto-text {
  color: #1a1a1a;
  margin-top: 2px;
}

/* ── Afectación Presupuestal (tabla estilo SICAP) ── */
.section-header-bar {
  background: #1E3A5F;
  color: white;
  text-align: center;
  padding: 4px 10px;
  font-size: 9pt;
  font-weight: 700;
  letter-spacing: 0.5px;
  margin-bottom: 6px;
  border-radius: 2px;
}
table.afectacion-table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 12px;
  font-size: 9pt;
}
table.afectacion-table thead th {
  background: #e8edf3;
  color: #1E3A5F;
  font-weight: 700;
  font-size: 8pt;
  padding: 5px 6px;
  border: 1px solid #c8d0dc;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}
table.afectacion-table tbody td {
  padding: 4px 6px;
  border: 1px solid #d4dae3;
  vertical-align: top;
}
table.afectacion-table tbody tr:nth-child(even) {
  background: #f8fafc;
}
table.afectacion-table tfoot td {
  padding: 5px 6px;
  font-weight: 700;
  border: 1px solid #c8d0dc;
  background: #e8edf3;
  color: #1E3A5F;
}

/* ── Movimiento Contable (tabla estilo SICAP) ── */
table.movcontable-table {
  width: 100%;
  border-collapse: collapse;
  margin-bottom: 12px;
  font-size: 9pt;
}
table.movcontable-table thead th {
  background: #e8edf3;
  color: #1E3A5F;
  font-weight: 700;
  font-size: 8pt;
  padding: 5px 6px;
  border: 1px solid #c8d0dc;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}
table.movcontable-table tbody td {
  padding: 4px 6px;
  border: 1px solid #d4dae3;
  vertical-align: top;
}
table.movcontable-table tbody tr:nth-child(even) {
  background: #f8fafc;
}
table.movcontable-table tfoot td {
  padding: 5px 6px;
  font-weight: 700;
  border: 1px solid #c8d0dc;
  background: #e8edf3;
  color: #1E3A5F;
}

/* ── Firmas ── */
.firmas-container {
  display: flex;
  justify-content: space-between;
  margin-top: 50px;
  padding-top: 0;
}
.firma-box {
  width: 30%;
  text-align: center;
}
.firma-line {
  border-top: 1px solid #333;
  padding-top: 4px;
  margin-top: 50px;
}
.firma-nombre {
  font-size: 8.5pt;
  font-weight: 700;
  color: #1a1a1a;
  text-transform: uppercase;
}
.firma-cargo {
  font-size: 8pt;
  color: #666;
}
`

/* ═══════════════════════════════════════════════════════════════════════════
   HELPER: HTML de Info de Pago (para impresión)
   ═══════════════════════════════════════════════════════════════════════════ */

function buildInfoPagoHTML(
  pago: InfoPago | undefined,
  fechaCorta: { anio: string; mes: string; dia: string },
  terceroNombre?: string,
  neto?: number,
): string {
  const tipoCta = pago?.tipo_cuenta === 'AHORROS' ? 'Ahorros' : pago?.tipo_cuenta === 'CORRIENTE' ? 'Corriente' : ''
  const camposBancarios = pago && (pago.medio_pago === 'CHEQUE' || pago.medio_pago === 'TRANSFERENCIA' || pago.medio_pago === 'CONSIGNACION')

  let detallesHTML = ''
  if (camposBancarios && pago) {
    const celdas: string[] = []
    if (pago.banco) celdas.push(`<div><span class="pago-label">Banco:</span> ${pago.banco}</div>`)
    if (pago.medio_pago === 'CHEQUE' && pago.numero_cheque) celdas.push(`<div><span class="pago-label">Cheque No:</span> <span style="font-family:Consolas,monospace">${pago.numero_cheque}</span></div>`)
    if (tipoCta && pago.numero_cuenta) celdas.push(`<div><span class="pago-label">Cuenta:</span> ${tipoCta} <span style="font-family:Consolas,monospace">${pago.numero_cuenta}</span></div>`)
    if (pago.titular_cuenta) celdas.push(`<div><span class="pago-label">Titular:</span> ${pago.titular_cuenta}</div>`)
    if (pago.medio_pago !== 'CHEQUE' && pago.numero_referencia) celdas.push(`<div><span class="pago-label">Ref. Transacción:</span> <span style="font-family:Consolas,monospace">${pago.numero_referencia}</span></div>`)
    if (celdas.length) detallesHTML = `<div class="pago-grid">${celdas.join('')}</div>`
  }
  if (pago?.medio_pago === 'EFECTIVO') {
    detallesHTML = '<div style="margin-top:2px;color:#666;font-style:italic;font-size:8.5pt">Pago realizado en efectivo</div>'
  }
  if (pago?.medio_pago === 'NOTA_CREDITO' && pago.numero_referencia) {
    detallesHTML = `<div style="margin-top:3px"><span class="pago-label">No. Nota Crédito:</span> <span style="font-family:Consolas,monospace">${pago.numero_referencia}</span></div>`
  }

  const badgeHTML = pago
    ? `<span class="pago-badge">${pago.medio_pago_display}</span>`
    : ''

  const netoFmt = neto != null ? fmtApostrofe(neto) : ''
  const letras = neto != null ? montoEnLetras(neto) : ''

  return `
    <div class="pago-section">
      <div class="pago-top">
        <div class="pago-top-left">
          <div class="pago-paguese-label">Páguese a:</div>
          <div class="pago-paguese-nombre">${terceroNombre || ''}</div>
        </div>
        <div class="pago-top-right">
          <div class="pago-valor-label">Valor</div>
          <div class="pago-valor-monto">${netoFmt}</div>
        </div>
      </div>
      <div class="pago-letras"><span class="pago-letras-label">La suma de: </span>${letras}</div>
      <div class="pago-row">${badgeHTML} <span style="font-size:8.5pt;color:#666">${fechaCorta.dia}/${fechaCorta.mes}/${fechaCorta.anio}</span></div>
      ${detallesHTML}
    </div>
  `
}

/* ═══════════════════════════════════════════════════════════════════════════
   COMPONENTE PRINCIPAL
   ═══════════════════════════════════════════════════════════════════════════ */

export default function ComprobanteEgresoUniversal({ data, inmutable = false, onCerrar }: ComprobanteEgresoProps) {
  const {
    entidad, numero_comprobante, fecha, tercero,
    numero_egreso_presupuestal, items, total_credito,
    total_contracredito, tipo_descuentos, descuentos,
    neto_pagar, firmantes, info_pago, generado_por,
    concepto, cadena_presupuestal, afectacion_presupuestal,
    movimientos_contables,
  } = data

  const fechaCorta = fmtFechaCorta(fecha)

  const tituloDescuentos: Record<string, string> = {
    RETENCIONES: 'RETENCIONES',
    APORTES_EMPLEADOS: 'APORTES EMPLEADOS',
    DESCUENTOS: 'DESCUENTOS',
    NINGUNO: '',
  }

  /* ── Imprimir en ventana nueva ── */
  const handleImprimir = () => {
    const el = document.getElementById('ce-print-area')
    if (!el) return
    const win = window.open('', '_blank', 'width=816,height=1056')
    if (!win) return
    win.document.write(`<!DOCTYPE html><html lang="es"><head>
      <meta charset="utf-8">
      <title>Comprobante de Egreso ${numero_comprobante}</title>
      <style>${PRINT_CSS}</style>
    </head><body>${el.innerHTML}</body></html>`)
    win.document.close()
    setTimeout(() => win.print(), 350)
  }

  /* ────────────── JSX (contenido del papel) ────────────── */

  /** Renderiza la sección bancaria según el medio de pago */
  const renderInfoPago = (pago: InfoPago | undefined) => {
    if (!pago) return null
    const { medio_pago } = pago
    const tipoCta = pago.tipo_cuenta === 'AHORROS' ? 'Ahorros' : pago.tipo_cuenta === 'CORRIENTE' ? 'Corriente' : ''

    const camposBancarios = (medio_pago === 'CHEQUE' || medio_pago === 'TRANSFERENCIA' || medio_pago === 'CONSIGNACION')

    return (
      <div className="text-[9px] leading-snug">
        {camposBancarios && (
          <div className="grid grid-cols-2 gap-x-3 gap-y-0.5 mt-1">
            {pago.banco && (
              <div>
                <span className="font-semibold text-gray-500">Banco: </span>
                <span className="text-gray-800">{pago.banco}</span>
              </div>
            )}
            {medio_pago === 'CHEQUE' && pago.numero_cheque && (
              <div>
                <span className="font-semibold text-gray-500">Cheque No: </span>
                <span className="text-gray-800 font-mono">{pago.numero_cheque}</span>
              </div>
            )}
            {tipoCta && pago.numero_cuenta && (
              <div>
                <span className="font-semibold text-gray-500">Cuenta: </span>
                <span className="text-gray-800">{tipoCta} <span className="font-mono">{pago.numero_cuenta}</span></span>
              </div>
            )}
            {pago.titular_cuenta && (
              <div>
                <span className="font-semibold text-gray-500">Titular: </span>
                <span className="text-gray-800">{pago.titular_cuenta}</span>
              </div>
            )}
            {medio_pago !== 'CHEQUE' && pago.numero_referencia && (
              <div>
                <span className="font-semibold text-gray-500">Ref. Transacción: </span>
                <span className="text-gray-800 font-mono">{pago.numero_referencia}</span>
              </div>
            )}
          </div>
        )}
        {medio_pago === 'EFECTIVO' && (
          <div className="mt-0.5 text-gray-500 italic">Pago realizado en efectivo</div>
        )}
        {medio_pago === 'NOTA_CREDITO' && pago.numero_referencia && (
          <div className="mt-1">
            <span className="font-semibold text-gray-500">No. Nota Crédito: </span>
            <span className="text-gray-800 font-mono">{pago.numero_referencia}</span>
          </div>
        )}
      </div>
    )
  }

  const renderPapel = () => (
    <>
      {/* ── Sección superior: Datos de pago ── */}
      <div className="border-2 border-[#1E3A5F] rounded px-4 py-2.5 mb-3 bg-[linear-gradient(135deg,#f0f4f8_0%,#e8edf3_100%)]">
        {/* Fila 1: PÁGUESE A + monto */}
        <div className="flex justify-between items-start mb-1">
          <div className="flex-1">
            <span className="text-[8px] font-semibold text-gray-500 uppercase tracking-wider">Páguese a:</span>
            <div className="text-[11px] font-bold text-[#1E3A5F]">{tercero.nombre}</div>
          </div>
          <div className="text-right pl-4">
            <span className="text-[8px] font-semibold text-gray-500 uppercase tracking-wider">Valor</span>
            <div className="text-[13px] font-extrabold text-[#1E3A5F] font-mono tracking-wide">
              {fmtApostrofe(neto_pagar)}
            </div>
          </div>
        </div>

        {/* Fila 2: Valor en letras */}
        <div className="text-[8.5px] uppercase text-gray-600 leading-snug border-b border-gray-300 pb-1.5 mb-1.5">
          <span className="font-semibold text-gray-500">La suma de: </span>
          {montoEnLetras(neto_pagar)}
        </div>

        {/* Fila 3: Medio de pago + datos bancarios */}
        <div className="flex items-start gap-2">
          {info_pago && (
            <span className="inline-block px-2 py-0.5 bg-[#1E3A5F] text-white text-[8px] font-bold rounded tracking-wide uppercase whitespace-nowrap">
              {info_pago.medio_pago_display}
            </span>
          )}
          <span className="text-[9px] text-gray-500">
            {fechaCorta.dia}/{fechaCorta.mes}/{fechaCorta.anio}
          </span>
        </div>
        {renderInfoPago(info_pago)}
      </div>

      {/* ── Encabezado institucional ── */}
      <div className="flex items-center border-2 border-[#1E3A5F] rounded px-4 py-2.5 mb-3.5 bg-[linear-gradient(135deg,#f8fafc_0%,#eef2f7_100%)]">
        {entidad.logotipo_url && (
          <img src={entidad.logotipo_url} alt="Logo"
               className="h-[55px] w-auto mr-3.5 object-contain" />
        )}
        <div className="flex-1 text-center">
          <div className="text-[12px] font-bold text-[#1E3A5F] tracking-wide">
            {entidad.razon_social}
          </div>
          <div className="text-[9px] text-gray-500 mt-0.5">{entidad.nit}</div>
          <div className="text-[8.5px] text-gray-500 leading-tight mt-0.5">
            {entidad.direccion}
            {entidad.telefono && <><br />Cel. {entidad.telefono}</>}
            {entidad.codigo_postal && <> - Código Postal: {entidad.codigo_postal}</>}
          </div>
        </div>
      </div>

      {/* ── Título + Número ── */}
      <div className="flex justify-between items-center border-b-2 border-[#1E3A5F] pb-1 mb-2.5">
        <span className="text-[11px] font-bold text-[#1E3A5F] tracking-wide">
          COMPROBANTE DE EGRESO No.
        </span>
        <span className="text-[12px] font-bold text-[#1E3A5F] font-mono">
          {numero_comprobante}
        </span>
      </div>

      {/* ── Datos del tercero ── */}
      <div className="grid grid-cols-[110px_1fr] gap-x-2 gap-y-0.5 text-[9.5px] mb-3 py-1">
        <span className="font-semibold text-gray-500">Fecha:</span>
        <span className="text-gray-800">{fmtFechaLarga(fecha)}</span>

        <span className="font-semibold text-gray-500">Identificación:</span>
        <span className="text-gray-800 font-mono">{tercero.identificacion}</span>

        <span className="font-semibold text-gray-500">Tercero:</span>
        <span className="text-gray-800 font-semibold">{tercero.nombre}</span>

        {tercero.direccion && <>
          <span className="font-semibold text-gray-500">Dirección:</span>
          <span className="text-gray-800">{tercero.direccion}</span>
        </>}

        {tercero.telefono && <>
          <span className="font-semibold text-gray-500">Teléfono:</span>
          <span className="text-gray-800">{tercero.telefono}</span>
        </>}
      </div>

      {/* ── Concepto del pago ── */}
      {concepto && (
        <div className="mb-3 text-[9.5px] leading-snug">
          <span className="font-semibold text-gray-500">Concepto:</span>
          <div className="text-gray-800 mt-0.5">{concepto}</div>
        </div>
      )}

      {/* ── AFECTACIÓN PRESUPUESTAL (estilo SICAP: CDP + RP + Rubro + Valor) ── */}
      {afectacion_presupuestal && afectacion_presupuestal.length > 0 && (
        <>
          <div className="bg-[#1E3A5F] text-white text-center py-1 px-2.5 text-[9px] font-bold tracking-wider mb-1.5 rounded-sm">
            AFECTACIÓN PRESUPUESTAL
          </div>
          <table className="w-full border-collapse text-[9px] mb-3">
            <thead>
              <tr>
                <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8px] px-1.5 py-1 border border-[#c8d0dc] text-center uppercase tracking-wide">Disponib.</th>
                <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8px] px-1.5 py-1 border border-[#c8d0dc] text-center uppercase tracking-wide">Reg/Obli</th>
                <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8px] px-1.5 py-1 border border-[#c8d0dc] text-left uppercase tracking-wide">Rubro Pptal</th>
                <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8px] px-1.5 py-1 border border-[#c8d0dc] text-left uppercase tracking-wide">Descripción</th>
                <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8px] px-1.5 py-1 border border-[#c8d0dc] text-right uppercase tracking-wide">Valor</th>
              </tr>
            </thead>
            <tbody>
              {afectacion_presupuestal.map((af, i) => (
                <tr key={i} className={i % 2 === 1 ? 'bg-[#f8fafc]' : ''}>
                  <td className="px-1.5 py-1 border border-[#d4dae3] text-center font-mono text-[8.5px] text-gray-600">
                    {af.cdp_numero}
                  </td>
                  <td className="px-1.5 py-1 border border-[#d4dae3] text-center font-mono text-[8.5px] text-gray-600">
                    {af.rp_numero}
                  </td>
                  <td className="px-1.5 py-1 border border-[#d4dae3] font-mono text-[8.5px] text-gray-500 whitespace-nowrap">
                    {af.rubro_codigo}
                  </td>
                  <td className="px-1.5 py-1 border border-[#d4dae3] text-gray-700 text-[8.5px]">
                    {af.rubro_nombre}
                  </td>
                  <td className="px-1.5 py-1 border border-[#d4dae3] text-right font-mono whitespace-nowrap">
                    {fmtApostrofe(af.valor)}
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td colSpan={4} className="px-1.5 py-1 border border-[#c8d0dc] bg-[#e8edf3] text-right font-bold text-[#1E3A5F] text-[8.5px]">
                  TOTAL
                </td>
                <td className="px-1.5 py-1 border border-[#c8d0dc] bg-[#e8edf3] text-right font-mono font-bold text-[#1E3A5F]">
                  {fmtApostrofe(afectacion_presupuestal.reduce((s, a) => s + a.valor, 0))}
                </td>
              </tr>
            </tfoot>
          </table>
        </>
      )}

      {/* ── Barra "Egreso Presupuestal No." ── */}
      {numero_egreso_presupuestal && (
        <div className="flex justify-between items-center bg-[#1E3A5F] text-white px-3 py-1 rounded text-[9.5px] font-semibold mb-2 tracking-wide">
          <span>EGRESO PRESUPUESTAL No.</span>
          <span className="font-mono">{numero_egreso_presupuestal}</span>
        </div>
      )}

      {/* ── Tabla de ítems presupuestales ── */}
      {items.length > 0 && (
        <table className="w-full border-collapse text-[9px] mb-1">
          <thead>
            <tr>
              <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8.5px] px-1.5 py-1 border border-[#c8d0dc] text-left uppercase tracking-wide">Código</th>
              <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8.5px] px-1.5 py-1 border border-[#c8d0dc] text-left uppercase tracking-wide">Nombre</th>
              <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8.5px] px-1.5 py-1 border border-[#c8d0dc] text-left uppercase tracking-wide">Doc. Afectado</th>
              <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8.5px] px-1.5 py-1 border border-[#c8d0dc] text-center uppercase tracking-wide">No.</th>
              <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8.5px] px-1.5 py-1 border border-[#c8d0dc] text-right uppercase tracking-wide">Crédito</th>
              <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8.5px] px-1.5 py-1 border border-[#c8d0dc] text-right uppercase tracking-wide">Contracrédito</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item, i) => (
              <tr key={i} className={i % 2 === 1 ? 'bg-[#f8fafc]' : ''}>
                <td className="px-1.5 py-1 border border-[#d4dae3] font-mono text-[8.5px] text-gray-500 whitespace-nowrap">
                  {item.codigo}
                </td>
                <td className="px-1.5 py-1 border border-[#d4dae3] text-gray-700">
                  {item.nombre}
                </td>
                <td className="px-1.5 py-1 border border-[#d4dae3] text-gray-600 text-[8.5px]">
                  {item.doc_afectado || ''}
                </td>
                <td className="px-1.5 py-1 border border-[#d4dae3] text-center font-mono text-[8.5px] text-gray-600">
                  {item.numero_doc || ''}
                </td>
                <td className="px-1.5 py-1 border border-[#d4dae3] text-right font-mono whitespace-nowrap">
                  {fmtApostrofe(item.credito)}
                </td>
                <td className="px-1.5 py-1 border border-[#d4dae3] text-right font-mono whitespace-nowrap text-gray-500">
                  {item.contracredito ? fmtApostrofe(item.contracredito) : '$0'}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <td colSpan={4} className="px-1.5 py-1 border border-[#c8d0dc] bg-[#e8edf3] text-right font-bold text-[#1E3A5F] text-[9px]">
                TOTAL
              </td>
              <td className="px-1.5 py-1 border border-[#c8d0dc] bg-[#e8edf3] text-right font-mono font-bold text-[#1E3A5F]">
                {fmtApostrofe(total_credito)}
              </td>
              <td className="px-1.5 py-1 border border-[#c8d0dc] bg-[#e8edf3] text-right font-mono font-bold text-gray-500">
                {total_contracredito ? fmtApostrofe(total_contracredito) : '$0'}
              </td>
            </tr>
          </tfoot>
        </table>
      )}

      {/* ── Sección de Descuentos / Retenciones / Aportes ── */}
      {tipo_descuentos !== 'NINGUNO' && descuentos.length > 0 && (
        <>
          <div className="bg-[#1E3A5F] text-white text-center py-1 px-2.5 text-[9px] font-bold tracking-wider mt-2">
            {tituloDescuentos[tipo_descuentos]}
          </div>
          <table className="w-full border-collapse text-[9px] mb-0.5">
            <thead>
              <tr>
                <th className="bg-[#f0f3f7] text-[#1E3A5F] font-semibold text-[8.5px] px-1.5 py-1 border border-[#d4dae3] text-left">Concepto</th>
                <th className="bg-[#f0f3f7] text-[#1E3A5F] font-semibold text-[8.5px] px-1.5 py-1 border border-[#d4dae3] text-right">Base</th>
                <th className="bg-[#f0f3f7] text-[#1E3A5F] font-semibold text-[8.5px] px-1.5 py-1 border border-[#d4dae3] text-center">%</th>
                <th className="bg-[#f0f3f7] text-[#1E3A5F] font-semibold text-[8.5px] px-1.5 py-1 border border-[#d4dae3] text-right">
                  {tipo_descuentos === 'APORTES_EMPLEADOS' ? 'Vr. Descuento' : 'Vr. Retenido'}
                </th>
              </tr>
            </thead>
            <tbody>
              {descuentos.map((d, i) => (
                <tr key={i}>
                  <td className="px-1.5 py-0.5 border border-[#d4dae3] text-gray-700">{d.concepto}</td>
                  <td className="px-1.5 py-0.5 border border-[#d4dae3] text-right font-mono text-gray-600">
                    {d.base ? fmtApostrofe(d.base) : ''}
                  </td>
                  <td className="px-1.5 py-0.5 border border-[#d4dae3] text-center text-gray-600">
                    {d.porcentaje ? `${d.porcentaje}%` : ''}
                  </td>
                  <td className="px-1.5 py-0.5 border border-[#d4dae3] text-right font-mono">
                    {fmtApostrofe(d.valor)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}

      {/* ── MOVIMIENTO CONTABLE (estilo SICAP: Cuenta + Nombre + Débito + Crédito) ── */}
      {movimientos_contables && movimientos_contables.length > 0 && (
        <>
          <div className="bg-[#1E3A5F] text-white text-center py-1 px-2.5 text-[9px] font-bold tracking-wider mb-1.5 rounded-sm mt-3">
            MOVIMIENTO CONTABLE
          </div>
          <table className="w-full border-collapse text-[9px] mb-3">
            <thead>
              <tr>
                <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8px] px-1.5 py-1 border border-[#c8d0dc] text-center uppercase tracking-wide">Cuenta</th>
                <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8px] px-1.5 py-1 border border-[#c8d0dc] text-left uppercase tracking-wide">Nombre de la Cuenta</th>
                <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8px] px-1.5 py-1 border border-[#c8d0dc] text-right uppercase tracking-wide">Débito</th>
                <th className="bg-[#e8edf3] text-[#1E3A5F] font-bold text-[8px] px-1.5 py-1 border border-[#c8d0dc] text-right uppercase tracking-wide">Crédito</th>
              </tr>
            </thead>
            <tbody>
              {movimientos_contables.map((mc, i) => (
                <tr key={i} className={i % 2 === 1 ? 'bg-[#f8fafc]' : ''}>
                  <td className="px-1.5 py-1 border border-[#d4dae3] text-center font-mono text-[8.5px] text-gray-600">
                    {mc.cuenta}
                  </td>
                  <td className="px-1.5 py-1 border border-[#d4dae3] text-gray-700 text-[8.5px]">
                    {mc.nombre_cuenta}
                  </td>
                  <td className="px-1.5 py-1 border border-[#d4dae3] text-right font-mono whitespace-nowrap">
                    {mc.debito > 0 ? fmtApostrofe(mc.debito) : ''}
                  </td>
                  <td className="px-1.5 py-1 border border-[#d4dae3] text-right font-mono whitespace-nowrap">
                    {mc.credito > 0 ? fmtApostrofe(mc.credito) : ''}
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td colSpan={2} className="px-1.5 py-1 border border-[#c8d0dc] bg-[#e8edf3] text-right font-bold text-[#1E3A5F] text-[8.5px]">
                  SUMAS IGUALES
                </td>
                <td className="px-1.5 py-1 border border-[#c8d0dc] bg-[#e8edf3] text-right font-mono font-bold text-[#1E3A5F]">
                  {fmtApostrofe(movimientos_contables.reduce((s, m) => s + m.debito, 0))}
                </td>
                <td className="px-1.5 py-1 border border-[#c8d0dc] bg-[#e8edf3] text-right font-mono font-bold text-[#1E3A5F]">
                  {fmtApostrofe(movimientos_contables.reduce((s, m) => s + m.credito, 0))}
                </td>
              </tr>
            </tfoot>
          </table>
        </>
      )}

      {/* ── Neto a Pagar ── */}
      <div className="flex justify-end items-center gap-5 mt-2.5 mb-3 px-3 py-2 border-2 border-[#1E3A5F] rounded bg-[#f0f4f8]">
        <span className="text-[10px] font-semibold text-[#1E3A5F]">Neto a pagar</span>
        <span className="text-[14px] font-extrabold text-[#1E3A5F] font-mono tracking-wide">
          {fmtApostrofe(neto_pagar)}
        </span>
      </div>

      {/* ── Firmas ── */}
      <div className="flex justify-between mt-12">
        {firmantes.map((f, i) => (
          <div key={i} className="w-[30%] text-center">
            <div className="border-t border-gray-800 pt-1 mt-12">
              <div className="text-[8.5px] font-bold text-gray-800 uppercase">
                {f.nombre}
              </div>
              <div className="text-[8px] text-gray-500">{f.cargo}</div>
            </div>
          </div>
        ))}
      </div>

      {/* ── Marca de generación (solo documentos finales) ── */}
      {generado_por && (
        <div className="mt-6 pt-2 border-t border-dashed border-gray-300 text-[7.5px] text-gray-400 text-center">
          Documento generado el {generado_por.fecha_generacion} por {generado_por.nombre} ({generado_por.email})
          — Este comprobante es un documento oficial e inmutable.
        </div>
      )}
      {!inmutable && !generado_por && (
        <div className="mt-6 pt-2 border-t border-dashed border-amber-300 text-[7.5px] text-amber-500 text-center font-semibold uppercase tracking-wider">
          *** Vista previa — Este documento no es definitivo ***
        </div>
      )}
    </>
  )

  /* ────────────── HTML string para impresión ────────────── */
  const renderPrintHTML = () => {
    const itemsHTML = items.map((item, i) => `
      <tr${i % 2 === 1 ? ' style="background:#f8fafc"' : ''}>
        <td class="td-code">${item.codigo}</td>
        <td>${item.nombre}</td>
        <td style="font-size:8.5pt;color:#555">${item.doc_afectado || ''}</td>
        <td class="td-money" style="text-align:center;font-size:8.5pt;color:#555">${item.numero_doc || ''}</td>
        <td class="td-money">${fmtApostrofe(item.credito)}</td>
        <td class="td-money" style="color:#888">${item.contracredito ? fmtApostrofe(item.contracredito) : '$0'}</td>
      </tr>
    `).join('')

    const descuentosHTML = descuentos.map(d => `
      <tr>
        <td>${d.concepto}</td>
        <td class="td-money" style="color:#555">${d.base ? fmtApostrofe(d.base) : ''}</td>
        <td style="text-align:center;color:#555">${d.porcentaje ? d.porcentaje + '%' : ''}</td>
        <td class="td-money">${fmtApostrofe(d.valor)}</td>
      </tr>
    `).join('')

    const afectacionHTML = afectacion_presupuestal ? afectacion_presupuestal.map((af, i) => `
      <tr${i % 2 === 1 ? ' style="background:#f8fafc"' : ''}>
        <td class="td-code" style="text-align:center">${af.cdp_numero}</td>
        <td class="td-code" style="text-align:center">${af.rp_numero}</td>
        <td class="td-code">${af.rubro_codigo}</td>
        <td>${af.rubro_nombre}</td>
        <td class="td-money">${fmtApostrofe(af.valor)}</td>
      </tr>
    `).join('') : ''

    const movcontableHTML = movimientos_contables ? movimientos_contables.map((mc, i) => `
      <tr${i % 2 === 1 ? ' style="background:#f8fafc"' : ''}>
        <td class="td-code" style="text-align:center">${mc.cuenta}</td>
        <td>${mc.nombre_cuenta}</td>
        <td class="td-money">${mc.debito > 0 ? fmtApostrofe(mc.debito) : ''}</td>
        <td class="td-money">${mc.credito > 0 ? fmtApostrofe(mc.credito) : ''}</td>
      </tr>
    `).join('') : ''

    const firmasHTML = firmantes.map(f => `
      <div class="firma-box">
        <div class="firma-line">
          <div class="firma-nombre">${f.nombre}</div>
          <div class="firma-cargo">${f.cargo}</div>
        </div>
      </div>
    `).join('')

    // Info de pago HTML para impresión
    const infoPagoHTML = buildInfoPagoHTML(info_pago, fechaCorta, tercero.nombre, neto_pagar)

    return `
      ${infoPagoHTML}

      <div class="header-box">
        ${entidad.logotipo_url ? `<img src="${entidad.logotipo_url}" class="header-logo" alt="Logo" />` : ''}
        <div class="header-center">
          <div class="header-entity">${entidad.razon_social}</div>
          <div class="header-nit">${entidad.nit}</div>
          <div class="header-address">
            ${entidad.direccion}
            ${entidad.telefono ? `<br/>Cel. ${entidad.telefono}` : ''}
            ${entidad.codigo_postal ? ` - Código Postal: ${entidad.codigo_postal}` : ''}
          </div>
        </div>
      </div>

      <div class="comp-title-row">
        <span class="comp-title">COMPROBANTE DE EGRESO No.</span>
        <span class="comp-numero">${numero_comprobante}</span>
      </div>

      <div class="tercero-grid">
        <span class="tercero-label">Fecha:</span>
        <span class="tercero-value">${fmtFechaLarga(fecha)}</span>
        <span class="tercero-label">Identificación:</span>
        <span class="tercero-value" style="font-family:Consolas,monospace">${tercero.identificacion}</span>
        <span class="tercero-label">Tercero:</span>
        <span class="tercero-value" style="font-weight:600">${tercero.nombre}</span>
        ${tercero.direccion ? `<span class="tercero-label">Dirección:</span><span class="tercero-value">${tercero.direccion}</span>` : ''}
        ${tercero.telefono ? `<span class="tercero-label">Teléfono:</span><span class="tercero-value">${tercero.telefono}</span>` : ''}
      </div>

      ${concepto ? `
        <div class="concepto-section">
          <span class="concepto-label">Concepto:</span>
          <div class="concepto-text">${concepto}</div>
        </div>
      ` : ''}

      ${afectacion_presupuestal && afectacion_presupuestal.length > 0 ? `
        <div class="section-header-bar">AFECTACIÓN PRESUPUESTAL</div>
        <table class="afectacion-table">
          <thead>
            <tr>
              <th style="text-align:center">Disponib.</th>
              <th style="text-align:center">Reg/Obli</th>
              <th>Rubro Pptal</th>
              <th>Descripción</th>
              <th style="text-align:right">Valor</th>
            </tr>
          </thead>
          <tbody>${afectacionHTML}</tbody>
          <tfoot>
            <tr>
              <td colspan="4" style="text-align:right">TOTAL</td>
              <td class="td-money">${fmtApostrofe(afectacion_presupuestal.reduce((s, a) => s + a.valor, 0))}</td>
            </tr>
          </tfoot>
        </table>
      ` : ''}

      ${numero_egreso_presupuestal ? `
        <div class="egreso-pptal-row">
          <span>EGRESO PRESUPUESTAL No.</span>
          <span style="font-family:Consolas,monospace">${numero_egreso_presupuestal}</span>
        </div>
      ` : ''}

      ${items.length > 0 ? `
        <table class="items-table">
          <thead>
            <tr>
              <th>Código</th>
              <th>Nombre</th>
              <th>Doc. Afectado</th>
              <th style="text-align:center">No.</th>
              <th style="text-align:right">Crédito</th>
              <th style="text-align:right">Contracrédito</th>
            </tr>
          </thead>
          <tbody>${itemsHTML}</tbody>
          <tfoot>
            <tr>
              <td colspan="4" style="text-align:right">TOTAL</td>
              <td class="td-money">${fmtApostrofe(total_credito)}</td>
              <td class="td-money" style="color:#888">${total_contracredito ? fmtApostrofe(total_contracredito) : '$0'}</td>
            </tr>
          </tfoot>
        </table>
      ` : ''}

      ${tipo_descuentos !== 'NINGUNO' && descuentos.length > 0 ? `
        <div class="descuentos-header">${tituloDescuentos[tipo_descuentos]}</div>
        <table class="descuentos-table">
          <thead>
            <tr>
              <th style="text-align:left">Concepto</th>
              <th style="text-align:right">Base</th>
              <th style="text-align:center">%</th>
              <th style="text-align:right">${tipo_descuentos === 'APORTES_EMPLEADOS' ? 'Vr. Descuento' : 'Vr. Retenido'}</th>
            </tr>
          </thead>
          <tbody>${descuentosHTML}</tbody>
        </table>
      ` : ''}

      ${movimientos_contables && movimientos_contables.length > 0 ? `
        <div class="section-header-bar" style="margin-top:8px">MOVIMIENTO CONTABLE</div>
        <table class="movcontable-table">
          <thead>
            <tr>
              <th style="text-align:center">Cuenta</th>
              <th>Nombre de la Cuenta</th>
              <th style="text-align:right">Débito</th>
              <th style="text-align:right">Crédito</th>
            </tr>
          </thead>
          <tbody>${movcontableHTML}</tbody>
          <tfoot>
            <tr>
              <td colspan="2" style="text-align:right">SUMAS IGUALES</td>
              <td class="td-money">${fmtApostrofe(movimientos_contables.reduce((s, m) => s + m.debito, 0))}</td>
              <td class="td-money">${fmtApostrofe(movimientos_contables.reduce((s, m) => s + m.credito, 0))}</td>
            </tr>
          </tfoot>
        </table>
      ` : ''}

      <div class="neto-row">
        <span class="neto-label">Neto a pagar</span>
        <span class="neto-value">${fmtApostrofe(neto_pagar)}</span>
      </div>

      <div class="firmas-container">${firmasHTML}</div>

      ${generado_por ? `
        <div style="margin-top:20px;padding-top:6px;border-top:1px dashed #ccc;text-align:center;font-size:7pt;color:#999">
          Documento generado el ${generado_por.fecha_generacion} por ${generado_por.nombre} (${generado_por.email})
          — Este comprobante es un documento oficial e inmutable.
        </div>
      ` : !inmutable ? `
        <div style="margin-top:20px;padding-top:6px;border-top:1px dashed #d97706;text-align:center;font-size:7pt;color:#d97706;font-weight:600;letter-spacing:0.05em;text-transform:uppercase">
          *** Vista previa — Este documento no es definitivo ***
        </div>
      ` : ''}
    `
  }

  /* ── Imprimir con HTML string (preserva estilos exactos) ── */
  const handleImprimirPrint = () => {
    const win = window.open('', '_blank', 'width=816,height=1056')
    if (!win) return
    win.document.write(`<!DOCTYPE html><html lang="es"><head>
      <meta charset="utf-8">
      <title>Comprobante de Egreso ${numero_comprobante}</title>
      <style>${PRINT_CSS}</style>
    </head><body>${renderPrintHTML()}</body></html>`)
    win.document.close()
    setTimeout(() => win.print(), 350)
  }

  /* ════════════════ RENDER ════════════════ */
  return (
    <div className="fixed inset-0 z-[9999] flex items-center justify-center">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/70 z-[1]" onClick={onCerrar} />

      {/* Contenedor modal */}
      <div className="relative z-[2] w-[95%] max-w-[21cm] max-h-[92vh] overflow-y-auto rounded-lg shadow-2xl">

        {/* ── Toolbar ── */}
        <div className="sticky top-0 z-50 flex items-center justify-between px-5 py-3 rounded-t-lg border-b backdrop-blur-sm bg-white dark:bg-gray-900 border-gray-200 dark:border-gray-700 print:hidden">
          <div className="flex items-center gap-3">
            <div className="w-1.5 h-6 rounded-full bg-[#1E3A5F]" />
            <h2 className="text-sm font-semibold tracking-tight text-gray-800 dark:text-gray-100">
              Comprobante de Egreso — {numero_comprobante}
            </h2>
            {inmutable ? (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-700">
                <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z" /></svg>
                Documento Final
              </span>
            ) : (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-300 border border-amber-300 dark:border-amber-700">
                <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" /></svg>
                Vista Previa
              </span>
            )}
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={handleImprimirPrint}
                    className="border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-200">
              <Printer className="h-4 w-4 mr-1.5" /> Imprimir
            </Button>
            <Button variant="ghost" size="sm" onClick={onCerrar}
                    className="text-gray-500 hover:text-gray-800 dark:hover:text-gray-200">
              <X className="h-4 w-4" />
            </Button>
          </div>
        </div>

        {/* ── Área del papel (simulación hoja blanca) ── */}
        <div id="ce-print-area"
             className="bg-white text-gray-800 p-8 font-['Segoe_UI','Helvetica_Neue',Arial,sans-serif] text-[11px] leading-relaxed min-h-[29.7cm]">
          {renderPapel()}
        </div>
      </div>
    </div>
  )
}