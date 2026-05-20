/**
 * Vista Previa de OP (Obligación Presupuestal) para Impresión
 * Basado en Decreto 111 de 1996 - Artículos 81-85
 * Conforme a normatividad presupuestal colombiana
 */

import React, { useState, useEffect } from 'react'
import { X, Printer } from 'lucide-react'
import './VistaPreviewOP.css'
import { Button } from '@/components/ui/button'
import type { ObligacionPresupuestal } from '../types/op.types'
import { empresaService } from '@/modules/gestion-empresas/services/empresa.service'
import type { Empresa } from '@/modules/gestion-empresas/types/empresa.types'
import { responsablesService } from '@/modules/presupuestal/responsables/services/responsables.service'
import type { ResponsableLista } from '@/modules/presupuestal/responsables/types/responsables.types'
import { logger } from '@/utils/logger'

interface VistaPreviewOPProps {
    op: ObligacionPresupuestal
    onCerrar: () => void
}

const VistaPreviewOP: React.FC<VistaPreviewOPProps> = ({ op, onCerrar }) => {
    const [empresa, setEmpresa] = useState<Empresa | null>(null)
    const [loadingEmpresa, setLoadingEmpresa] = useState(true)
    const [responsables, setResponsables] = useState<ResponsableLista[]>([])
    const [loadingResponsables, setLoadingResponsables] = useState(true)

    // Cargar datos de la empresa
    useEffect(() => {
        const cargarEmpresa = async () => {
            try {
                const datosEmpresa = await empresaService.getEmpresa()
                setEmpresa(datosEmpresa)
            } catch (error) {
                logger.error('Error al cargar datos de empresa:', error)
            } finally {
                setLoadingEmpresa(false)
            }
        }

        cargarEmpresa()
    }, [])

    // Cargar responsables del sistema
    useEffect(() => {
        const cargarResponsables = async () => {
            try {
                const data = await responsablesService.listarActivos()
                setResponsables(data)
            } catch (error) {
                logger.error('Error al cargar responsables:', error)
            } finally {
                setLoadingResponsables(false)
            }
        }

        cargarResponsables()
    }, [])

    // TODO: Cargar rubros presupuestales cuando estén disponibles en la OP

    // Formatear fecha a string legible (sin problemas de zona horaria)
    const formatearFecha = (fecha: string | Date | null | undefined): string => {
        if (!fecha) return 'N/A'

        if (typeof fecha === 'string') {
            const partes = fecha.split('T')[0].split('-')
            if (partes.length === 3) {
                const [año, mes, dia] = partes
                return `${dia.padStart(2, '0')}/${mes.padStart(2, '0')}/${año}`
            }
        }

        const date = typeof fecha === 'string' ? new Date(fecha) : fecha
        const año = date.getUTCFullYear()
        const mes = String(date.getUTCMonth() + 1).padStart(2, '0')
        const dia = String(date.getUTCDate()).padStart(2, '0')

        return `${dia}/${mes}/${año}`
    }

    // Formatear valor monetario con separadores de miles
    const formatearValor = (valor: number | undefined): string => {
        if (!valor) return '0'
        const valorStr = Math.floor(valor).toString()
        const partes = []
        let contador = 0

        for (let i = valorStr.length - 1; i >= 0; i--) {
            if (contador === 3) {
                partes.unshift('.')
                contador = 0
            }
            partes.unshift(valorStr[i])
            contador++
        }

        return partes.join('')
    }

    // Convertir número a letras (siempre enteros)
    const numeroALetras = (numero: number | undefined): string => {
        if (!numero) return 'CERO'

        // Asegurar que trabajamos con enteros
        const entero = Math.floor(numero)

        const unidades = ['', 'UNO', 'DOS', 'TRES', 'CUATRO', 'CINCO', 'SEIS', 'SIETE', 'OCHO', 'NUEVE']
        const decenas = ['', '', 'VEINTE', 'TREINTA', 'CUARENTA', 'CINCUENTA', 'SESENTA', 'SETENTA', 'OCHENTA', 'NOVENTA']
        const especiales = ['DIEZ', 'ONCE', 'DOCE', 'TRECE', 'CATORCE', 'QUINCE', 'DIECISÉIS', 'DIECISIETE', 'DIECIOCHO', 'DIECINUEVE']
        const centenas = ['', 'CIENTO', 'DOSCIENTOS', 'TRESCIENTOS', 'CUATROCIENTOS', 'QUINIENTOS', 'SEISCIENTOS', 'SETECIENTOS', 'OCHOCIENTOS', 'NOVECIENTOS']

        const convertirGrupo = (n: number): string => {
            if (n === 0) return ''
            if (n === 100) return 'CIEN'

            let resultado = ''
            const c = Math.floor(n / 100)
            const d = Math.floor((n % 100) / 10)
            const u = n % 10

            if (c > 0) resultado += centenas[c] + ' '

            if (d === 1) {
                resultado += especiales[u] + ' '
            } else {
                if (d > 0) resultado += decenas[d]
                if (d > 1 && u > 0) resultado += ' Y '
                if (u > 0 && d !== 1) resultado += unidades[u]
            }

            return resultado.trim()
        }

        const millones = Math.floor(entero / 1000000)
        const miles = Math.floor((entero % 1000000) / 1000)
        const resto = entero % 1000

        let resultado = ''

        if (millones > 0) {
            if (millones === 1) {
                resultado += 'UN MILLÓN '
            } else {
                resultado += convertirGrupo(millones) + ' MILLONES '
            }
        }

        if (miles > 0) {
            if (miles === 1) {
                resultado += 'MIL '
            } else {
                resultado += convertirGrupo(miles) + ' MIL '
            }
        }

        if (resto > 0) {
            resultado += convertirGrupo(resto)
        }

        return resultado.trim() || 'CERO'
    }

    // Obtener etiqueta de estado
    const obtenerEstadoLabel = (estado: string): string => {
        const estados: Record<string, string> = {
            'ELABORADA': 'Elaborada',
            'CAUSADA': 'Causada',
            'PAGADA': 'Pagada',
            'ANULADA': 'Anulada'
        }
        return estados[estado] || estado
    }

    const handleImprimir = () => {
        const contenidoImprimir = document.querySelector('.print-content-op')

        if (!contenidoImprimir) {
            alert('No se pudo obtener el contenido para imprimir')
            return
        }

        const ventanaImpresion = window.open('', '_blank', 'width=800,height=600')

        if (ventanaImpresion) {
            ventanaImpresion.document.write(`
        <!DOCTYPE html>
        <html>
        <head>
          <meta charset="utf-8">
          <title>OP ${op.numero_op || 'Documento'}</title>
          <style>
            @page { 
              margin: 1cm; 
              size: 8.5in 11in; /* Tamaño carta / letter */
              /* Eliminar encabezado y pie de página del navegador */
              margin-top: 0.5cm;
              margin-bottom: 0.5cm;
            }
            
            /* Ocultar encabezado y pie de página del navegador al imprimir */
            @media print {
              html, body {
                margin: 0 !important;
                padding: 0.5cm !important;
              }
              /* Eliminar headers/footers del navegador */
              @page :first { margin-top: 0.5cm; }
              @page :left { margin-left: 1cm; }
              @page :right { margin-right: 1cm; }
            }
            
            * {
              margin: 0;
              padding: 0;
              box-sizing: border-box;
              print-color-adjust: exact;
              -webkit-print-color-adjust: exact;
            }
            
            body { 
              font-family: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
              line-height: 1.6;
              color: #000;
              font-size: 0.75rem;
              padding: 0.5rem;
              background: white;
            }
            
            .max-w-7xl {
              max-width: 80rem;
              margin-left: auto;
              margin-right: auto;
            }
            
            /* Utilidades de layout */
            .w-full { width: 100%; }
            .flex { display: flex; }
            .items-center { align-items: center; }
            .justify-center { justify-content: center; }
            .justify-end { justify-content: flex-end; }
            .justify-between { justify-content: space-between; }
            .flex-col { flex-direction: column; }
            
            /* Espaciados */
            .gap-2 { gap: 0.25rem; }
            .gap-4 { gap: 0.5rem; }
            .gap-16 { gap: 2rem; }
            .pb-4 { padding-bottom: 0.5rem; }
            .mb-2 { margin-bottom: 0.25rem; }
            .mb-3 { margin-bottom: 0.5rem; }
            .mb-4 { margin-bottom: 0.75rem; }
            .mb-6 { margin-bottom: 1rem; }
            .mb-10 { margin-bottom: 1.5rem; }
            .mt-0\\.5 { margin-top: 0.125rem; }
            .mt-1 { margin-top: 0.25rem; }
            .mt-1\\.5 { margin-top: 0.375rem; }
            .mt-2 { margin-top: 0.25rem; }
            .mt-3 { margin-top: 0.5rem; }
            .mt-4 { margin-top: 0.75rem; }
            .mt-6 { margin-top: 1rem; }
            .mt-8 { margin-top: 1.5rem; }
            .mt-20 { margin-top: 3rem; }
            .px-2 { padding-left: 0.25rem; padding-right: 0.25rem; }
            .px-3 { padding-left: 0.5rem; padding-right: 0.5rem; }
            .px-4 { padding-left: 0.5rem; padding-right: 0.5rem; }
            .py-2 { padding-top: 0.25rem; padding-bottom: 0.25rem; }
            .py-3 { padding-top: 0.5rem; padding-bottom: 0.5rem; }
            .py-1\\.5 { padding-top: 0.375rem; padding-bottom: 0.375rem; }
            
            /* Anchos */
            .w-1\\/5 { width: 20%; }
            .w-1\\/2 { width: 50%; }
            .w-\\[45\\%\\] { width: 45%; }
            .w-\\[35\\%\\] { width: 35%; }
            .w-56 { width: 14rem; }
            .w-24 { width: 4rem; }
            .h-20 { height: 3.5rem; }
            
            /* Texto */
            .text-center { text-align: center; }
            .text-right { text-align: right; }
            .text-left { text-align: left; }
            .text-justify { text-align: justify; }
            .font-bold { font-weight: 700; }
            .font-semibold { font-weight: 600; }
            .font-mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }
            .uppercase { text-transform: uppercase; }
            .tracking-wide { letter-spacing: 0.025em; }
            .text-xs { font-size: 0.75rem; line-height: 1rem; }
            .text-sm { font-size: 0.875rem; line-height: 1.25rem; }
            .text-base { font-size: 1rem; line-height: 1.5rem; }
            .leading-tight { line-height: 1.25; }
            .leading-normal { line-height: 1.5; }
            .leading-relaxed { line-height: 1.625; }
            .break-words { word-break: break-word; overflow-wrap: break-word; }
            .whitespace-normal { white-space: normal; }
            
            /* Tamaños específicos */
            .text-\\[8px\\] { font-size: 8px; line-height: 1.2; }
            .text-\\[9px\\] { font-size: 9px; line-height: 1.2; }
            .text-\\[10px\\] { font-size: 10px; line-height: 1.3; }
            .text-\\[11px\\] { font-size: 11px; line-height: 1.3; }
            .font-normal { font-weight: 400; }
            
            /* Colores */
            .text-white { color: #fff; }
            .text-amber-900 { color: #78350f; }
            .text-red-700 { color: #b91c1c; }
            .text-black { color: #000; }
            .text-gray-600 { color: #4b5563; }
            .text-gray-700 { color: #374151; }
            .text-gray-800 { color: #1f2937; }
            .bg-white { background-color: #fff; }
            .bg-blue-50 { background-color: #eff6ff; }
            .bg-red-50 { background-color: #fef2f2; }
            .bg-gray-50 { background-color: #f9fafb; }
            .bg-gray-100 { background-color: #f3f4f6; }
            .bg-blue-600 { background-color: #2563eb; }
            .bg-red-600 { background-color: #dc2626; }
            
            /* Bordes */
            .border { border-width: 1px; }
            .border-2 { border-width: 2px; }
            .border-b-2 { border-bottom-width: 2px; }
            .border-gray-300 { border-color: #d1d5db; }
            .border-gray-800 { border-color: #1f2937; }
            .border-red-800 { border-color: #991b1b; }
            .rounded-lg { border-radius: 0.5rem; }
            .rounded { border-radius: 0.25rem; }
            
            /* Imágenes */
            .object-contain { object-fit: contain; }
            
            /* Tablas - Versión compacta para una sola hoja */
            table { 
              width: 100%; 
              border-collapse: collapse;
              font-size: 0.65rem;
            }
            
            thead {
              border-bottom-width: 2px;
              border-color: #1f2937;
            }
            
            th {
              text-align: left;
              padding: 0.2rem 0.3rem;
              font-weight: 700;
              font-size: 0.65rem;
            }
            
            th:last-child {
              text-align: right;
            }
            
            td {
              padding: 0.15rem 0.3rem;
              font-size: 0.65rem;
            }
            
            tbody tr {
              border-bottom: 1px solid #d1d5db;
            }
            
            /* Reducir márgenes entre secciones */
            .mb-6 { margin-bottom: 0.5rem; }
            .mt-6 { margin-top: 0.5rem; }
            .mb-3 { margin-bottom: 0.25rem; }
            .mt-3 { margin-top: 0.25rem; }
            .mb-4 { margin-bottom: 0.35rem; }
            .mt-4 { margin-top: 0.35rem; }
            .py-2 { padding-top: 0.15rem; padding-bottom: 0.15rem; }
            .px-3 { padding-left: 0.3rem; padding-right: 0.3rem; }
            
            /* Firmas más compactas */
            .mt-20 { margin-top: 1.5rem; }
            .w-56 { width: 16rem; }
            .gap-16 { gap: 1.5rem; }
            
            /* Firmas */
            .print-firmas {
              page-break-inside: avoid;
            }
            
            strong {
              font-weight: 700;
            }
            
            /* Marca de agua para documentos ANULADOS */
            .watermark-anulada {
              position: absolute;
              top: 50%;
              left: 50%;
              transform: translate(-50%, -50%) rotate(-35deg);
              font-size: 120px;
              font-weight: bold;
              color: rgba(220, 38, 38, 0.15);
              text-transform: uppercase;
              letter-spacing: 20px;
              pointer-events: none;
              z-index: 1000;
              white-space: nowrap;
              user-select: none;
            }
            
            @media print {
              .watermark-anulada {
                color: rgba(220, 38, 38, 0.12) !important;
                print-color-adjust: exact;
                -webkit-print-color-adjust: exact;
              }
            }
          </style>
        </head>
        <body>
          ${contenidoImprimir.innerHTML}
        </body>
        </html>
      `)

            ventanaImpresion.document.close()

            ventanaImpresion.onload = () => {
                setTimeout(() => {
                    ventanaImpresion.print()
                }, 250)
            }
        } else {
            alert('No se pudo abrir la ventana de impresión. Verifique el bloqueador de ventanas emergentes.')
        }
    }

    // Mostrar indicador de carga
    if (loadingEmpresa || loadingResponsables) {
        return (
            <div className="fixed inset-0 z-[9999] flex items-center justify-center">
                <div className="absolute inset-0 bg-black/70" onClick={onCerrar}></div>
                <div className="relative z-[2] bg-pres-bg-card w-[90%] max-w-[21cm] max-h-[90vh] overflow-y-auto rounded-lg shadow-2xl">
                    <div className="flex justify-between items-center p-4 bg-pres-bg-inset border-b border-pres-border rounded-t-lg">
                        <h3 className="text-lg font-bold text-pres-text">Cargando vista previa...</h3>
                        <Button onClick={onCerrar} variant="outline" size="sm">
                            <X className="h-4 w-4" />
                            Cerrar
                        </Button>
                    </div>
                </div>
            </div>
        )
    }

    // Obtener responsables para OP (usando roles de RP temporalmente hasta implementar roles de OP)
    const responsablesOP = responsables.filter(r => r.rol_en_rp)

    const responsableElabora = responsablesOP.find(r =>
        r.rol_en_rp === 'ELABORO' || r.rol_en_rp === 'ELABORA' || r.rol_en_rp_display?.toLowerCase().includes('elabor')
    )

    const responsableAprueba = responsablesOP.find(r =>
        r.rol_en_rp === 'APROBO' || r.rol_en_rp === 'APRUEBA' || r.rol_en_rp === 'REVISO' ||
        r.rol_en_rp_display?.toLowerCase().includes('aprob') || r.rol_en_rp_display?.toLowerCase().includes('revis')
    )

    return (
        <div className="fixed inset-0 z-[9999] flex items-center justify-center">
            {/* Fondo semitransparente */}
            <div
                className="absolute inset-0 bg-black/70 z-[1]"
                onClick={onCerrar}
            ></div>

            {/* Contenedor del reporte */}
            <div className="relative z-[2] bg-pres-bg-card w-[90%] max-w-[21cm] max-h-[90vh] overflow-y-auto rounded-lg shadow-2xl md:w-[95%] md:max-h-[85vh] print:static print:w-full print:max-w-none print:max-h-none print:overflow-visible print:rounded-none print:shadow-none">

                {/* Barra de acciones (NO SE IMPRIME) */}
                <div className="flex justify-between items-center p-4 bg-pres-bg-inset border-b border-pres-border rounded-t-lg print:hidden">
                    <h3 className="text-lg font-bold text-pres-text">Vista Previa - Obligación Presupuestal</h3>
                    <div className="flex gap-2">
                        <Button
                            onClick={handleImprimir}
                            variant="default"
                            size="sm"
                            className="gap-2"
                        >
                            <Printer className="h-4 w-4" />
                            Imprimir
                        </Button>
                        <Button
                            onClick={onCerrar}
                            variant="outline"
                            size="sm"
                            className="gap-2"
                        >
                            <X className="h-4 w-4" />
                            Cerrar
                        </Button>
                    </div>
                </div>

                {/* Contenido del reporte (SE IMPRIME) */}
                <div className="print-content-op p-8 bg-white font-sans text-xs leading-relaxed text-black print:p-5 relative">

                    {/* Marca de agua para OPs ANULADAS */}
                    {op.estado === 'ANULADA' && (
                        <div className="watermark-anulada">
                            ANULADA
                        </div>
                    )}
                    <div className="max-w-7xl mx-auto">

                        {/* ENCABEZADO - Color rojo para OP */}
                        <div className="w-full border-b-2 border-red-800 pb-4 mb-6">
                            <div className="flex items-center gap-4">
                                {/* Sección 1: Logotipo - 20% */}
                                <div className="w-1/5 flex items-center justify-center">
                                    {empresa?.logotipo_url ? (
                                        <img
                                            src={empresa.logotipo_url}
                                            alt={`Logo ${empresa.nombre}`}
                                            className="w-24 h-20 object-contain rounded-lg"
                                        />
                                    ) : (
                                        <div className="w-24 h-20 bg-red-600 rounded-lg flex items-center justify-center">
                                            <span className="text-white font-bold text-base">LOGO</span>
                                        </div>
                                    )}
                                </div>

                                {/* Sección 2: Datos de la Empresa - 45% */}
                                <div className="w-[45%] flex flex-col justify-center text-center px-2">
                                    <p className="mb-1 font-bold text-amber-900 text-[11px] leading-tight">
                                        {empresa?.nombre?.toUpperCase() || 'ENTIDAD PÚBLICA'}
                                    </p>
                                    <p className="text-amber-900 text-[9px] leading-tight">{empresa?.direccion || 'Dirección'}</p>
                                    <p className="text-amber-900 text-[9px] leading-tight mt-0.5">Tel: {empresa?.telefono || 'Teléfono'}</p>
                                    <p className="text-amber-900 text-[9px] leading-tight mt-0.5">{empresa?.email || 'email@entidad.gov.co'}</p>
                                </div>

                                {/* Sección 3: Nombre del Documento - 35% */}
                                <div className="w-[35%] flex flex-col items-center justify-center bg-red-50 border-2 border-red-800 py-3 px-4">
                                    <h1 className="text-center uppercase tracking-wide text-[11px] font-bold leading-tight text-red-700">
                                        OBLIGACIÓN PRESUPUESTAL
                                    </h1>
                                    <p className="mt-2 text-center font-bold text-sm text-red-700">
                                        {op.numero_op || 'OP-2025-0001'}
                                    </p>
                                    <p className="mt-1 text-center text-[9px] text-gray-600">
                                        Estado: {obtenerEstadoLabel(op.estado)}
                                    </p>
                                </div>
                            </div>
                        </div>

                        {/* Fecha y Vigencia */}
                        <div className="flex justify-between mt-4 mb-3">
                            <p className="text-xs">Vigencia Fiscal: <strong>{op.vigencia_fiscal}</strong></p>
                            <p className="text-xs">Fecha: {formatearFecha(op.fecha_elaboracion)}</p>
                        </div>

                        {/* Párrafo introductorio */}
                        <div className="mt-4 mb-3">
                            <p className="text-justify text-xs leading-normal">
                                Que se registra la presente Obligación Presupuestal con cargo al Registro Presupuestal No. <strong>{op.numero_rp || 'N/A'}</strong> de la vigencia fiscal <strong>{op.vigencia_fiscal}</strong>, por concepto de:
                            </p>
                        </div>

                        {/* Objeto de la obligación */}
                        <div className="mt-3 mb-3">
                            <p className="text-justify text-xs leading-normal font-bold break-words whitespace-normal">
                                {op.objeto_obligacion?.toUpperCase() || 'OBJETO DE LA OBLIGACIÓN'}
                            </p>
                        </div>

                        {/* Valor en letras */}
                        <div className="mt-3 mb-3">
                            <p className="text-xs">
                                Por Valor de: <strong>{numeroALetras(op.valor_total)} PESOS M/CTE ($ {formatearValor(op.valor_total)})</strong>
                            </p>
                        </div>

                        {/* INFORMACIÓN DEL RP ORIGEN */}
                        <div className="mt-6 mb-6">
                            <h3 className="text-xs font-bold mb-2 uppercase">Información del Registro Presupuestal Origen:</h3>
                            <table className="w-full border border-gray-300 text-xs">
                                <tbody>
                                    <tr className="border-b border-gray-300">
                                        <td className="py-2 px-3 font-semibold bg-gray-50 w-1/2">Número RP:</td>
                                        <td className="py-2 px-3">{op.numero_rp || 'N/A'}</td>
                                    </tr>
                                    {op.documento_numero && (
                                        <tr className="border-b border-gray-300">
                                            <td className="py-2 px-3 font-semibold bg-gray-50">Número de Contrato:</td>
                                            <td className="py-2 px-3">{op.documento_numero}</td>
                                        </tr>
                                    )}
                                    {op.documento_fecha && (
                                        <tr className="border-b border-gray-300">
                                            <td className="py-2 px-3 font-semibold bg-gray-50">Fecha Documento:</td>
                                            <td className="py-2 px-3">{formatearFecha(op.documento_fecha)}</td>
                                        </tr>
                                    )}
                                    {op.documento_tipo && (
                                        <tr className="border-b border-gray-300">
                                            <td className="py-2 px-3 font-semibold bg-gray-50">Tipo de Documento:</td>
                                            <td className="py-2 px-3">{op.documento_tipo}</td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>

                        {/* INFORMACIÓN DEL BENEFICIARIO */}
                        <div className="mt-6 mb-6">
                            <h3 className="text-xs font-bold mb-2 uppercase">Información del Beneficiario:</h3>
                            <table className="w-full border border-gray-300 text-xs">
                                <tbody>
                                    <tr className="border-b border-gray-300">
                                        <td className="py-2 px-3 font-semibold bg-gray-50 w-1/2">Nombre / Razón Social:</td>
                                        <td className="py-2 px-3">{op.beneficiario_nombre || 'N/A'}</td>
                                    </tr>
                                    <tr className="border-b border-gray-300">
                                        <td className="py-2 px-3 font-semibold bg-gray-50">Documento de Identificación:</td>
                                        <td className="py-2 px-3">{op.beneficiario_nit || 'N/A'}</td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                        {/* DETALLE PRESUPUESTAL */}
                        <div className="mt-6 mb-3">
                            <p className="text-xs font-bold">De acuerdo con el siguiente detalle presupuestal:</p>
                        </div>

                        {/* Tabla del detalle presupuestal - Rubros del RP */}
                        <div className="mt-4 mb-10">
                            <table className="w-full border-collapse text-xs">
                                <thead className="border-b-2 border-gray-800">
                                    <tr>
                                        <th className="text-left py-2 px-2 font-bold w-1/4">Rubro</th>
                                        <th className="text-left py-2 px-2 font-bold w-2/4">Concepto</th>
                                        <th className="text-right py-2 px-2 font-bold w-1/4">Valor</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {op.detalles_rubro && op.detalles_rubro.length > 0 ? (
                                        op.detalles_rubro.map((detalle, index) => (
                                            <tr key={detalle.id || index} className="border-b border-gray-300 bg-blue-50">
                                                <td className="py-1.5 px-2 text-xs font-mono">{detalle.rubro_codigo}</td>
                                                <td className="py-1.5 px-2 text-xs text-left">{detalle.rubro_nombre}</td>
                                                <td className="py-1.5 px-2 text-xs text-right font-semibold">$ {formatearValor(detalle.valor)}</td>
                                            </tr>
                                        ))
                                    ) : (
                                        /* Fallback si no hay detalles de rubro */
                                        <tr className="border-b border-gray-300 bg-blue-50">
                                            <td className="py-1.5 px-2 text-xs font-mono">-</td>
                                            <td className="py-1.5 px-2 text-xs text-left">{op.objeto_obligacion || 'Valor de la Obligación'}</td>
                                            <td className="py-1.5 px-2 text-xs text-right font-semibold">$ {formatearValor(op.valor_total)}</td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        </div>

                        {/* Observaciones (si existen) */}
                        {op.observaciones && (
                            <div className="mt-6 mb-6">
                                <h3 className="text-xs font-bold mb-2 uppercase">Observaciones:</h3>
                                <p className="text-xs text-gray-700 border border-gray-300 rounded p-3 bg-gray-50">
                                    {op.observaciones}
                                </p>
                            </div>
                        )}

                        {/* Sección de firmas */}
                        <div className="mt-20 mb-6 print:break-inside-avoid">
                            <div className="flex justify-center gap-16">
                                {/* Elaboró */}
                                <div className="flex flex-col items-center w-56">
                                    <div className="w-full border-t-2 border-gray-800 mb-2"></div>
                                    <p className="text-center text-[11px] text-gray-800 font-bold mt-1 leading-tight uppercase">
                                        {responsableElabora
                                            ? responsableElabora.nombre_completo || responsableElabora.nombre_manual
                                            : op.elaborado_por || 'Nombre y Cargo'}
                                    </p>
                                    {(responsableElabora?.cargo || responsableElabora?.cargo_manual) && (
                                        <p className="text-center text-[10px] text-gray-800 mt-0.5 leading-tight">
                                            {responsableElabora.cargo || responsableElabora.cargo_manual}
                                        </p>
                                    )}
                                    <p className="text-center text-[8px] font-normal mt-1.5 leading-tight">Elaboró</p>
                                </div>

                                {/* Aprobó */}
                                <div className="flex flex-col items-center w-56">
                                    <div className="w-full border-t-2 border-gray-800 mb-2"></div>
                                    <p className="text-center text-[11px] text-gray-800 font-bold mt-1 leading-tight uppercase">
                                        {responsableAprueba
                                            ? responsableAprueba.nombre_completo || responsableAprueba.nombre_manual
                                            : 'Nombre y Cargo'}
                                    </p>
                                    {(responsableAprueba?.cargo || responsableAprueba?.cargo_manual) && (
                                        <p className="text-center text-[10px] text-gray-800 mt-0.5 leading-tight">
                                            {responsableAprueba.cargo || responsableAprueba.cargo_manual}
                                        </p>
                                    )}
                                    <p className="text-center text-[8px] font-normal mt-1.5 leading-tight">Aprobó</p>
                                </div>
                            </div>
                        </div>

                        {/* Pie de página normativo */}
                        <div className="mt-8 pt-4 border-t border-gray-300 text-center">
                            <p className="text-[8px] text-gray-500">
                                Documento válido conforme al Decreto 111 de 1996 - Estatuto Orgánico del Presupuesto (Arts. 81-85)
                            </p>
                            <p className="text-[8px] text-gray-500 mt-1">
                                Ley 80 de 1993 - Estatuto General de Contratación de la Administración Pública
                            </p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}

export default VistaPreviewOP
