/**
 * Servicio de Exportación de Reportes Contables
 * 
 * Conecta con los endpoints:
 *   POST /api/v1/contabilidad/exportacion/chip-icpc/
 *   POST /api/v1/contabilidad/exportacion/chip-bdme/
 *   POST /api/v1/contabilidad/exportacion/chip-ecic/
 *   POST /api/v1/contabilidad/exportacion/sia-f01/
 *   POST /api/v1/contabilidad/exportacion/sia-f03/
 *   POST /api/v1/contabilidad/exportacion/sia-f06a/
 *   POST /api/v1/contabilidad/exportacion/sui-fc01/
 *   POST /api/v1/contabilidad/exportacion/sui-fc04/
 *   POST /api/v1/contabilidad/exportacion/sui-fc09/
 *   GET  /api/v1/contabilidad/exportacion/dashboard/
 *   GET  /api/v1/contabilidad/exportacion/calendario/
 *   GET  /api/v1/contabilidad/exportacion/historial/
 */

import api from '@/services/api'
import type {
    ResultadoExportacion,
    DashboardReportes,
    CalendarioReporte,
    ReporteGenerado,
    ParamsCHIPICPC,
    ParamsCHIPBDME,
    ParamsCHIPECIC,
    ParamsSIA,
    ParamsSUI,
    ParamsSUIVigencia,
} from '../types/reportes.types'

const BASE = '/contabilidad/exportacion'

class ExportacionReportesService {

    // ═══ CHIP ═══

    static async generarChipICPC(params: ParamsCHIPICPC): Promise<ResultadoExportacion> {
        const res = await api.post(`${BASE}/chip-icpc/`, params)
        return res.data
    }

    static async generarChipBDME(params: ParamsCHIPBDME): Promise<ResultadoExportacion> {
        const res = await api.post(`${BASE}/chip-bdme/`, params)
        return res.data
    }

    static async generarChipECIC(params: ParamsCHIPECIC): Promise<ResultadoExportacion> {
        const res = await api.post(`${BASE}/chip-ecic/`, params)
        return res.data
    }

    // ═══ SIA ═══

    static async generarSiaF01(params: ParamsSIA): Promise<ResultadoExportacion> {
        const res = await api.post(`${BASE}/sia-f01/`, params)
        return res.data
    }

    static async generarSiaF03(params: ParamsSIA): Promise<ResultadoExportacion> {
        const res = await api.post(`${BASE}/sia-f03/`, params)
        return res.data
    }

    static async generarSiaF06A(params: ParamsSIA): Promise<ResultadoExportacion> {
        const res = await api.post(`${BASE}/sia-f06a/`, params)
        return res.data
    }

    // ═══ SUI ═══

    static async generarSuiFC01(params: ParamsSUI): Promise<ResultadoExportacion> {
        const res = await api.post(`${BASE}/sui-fc01/`, params)
        return res.data
    }

    static async generarSuiFC04(params: ParamsSUIVigencia): Promise<ResultadoExportacion> {
        const res = await api.post(`${BASE}/sui-fc04/`, params)
        return res.data
    }

    static async generarSuiFC09(params: ParamsSUI): Promise<ResultadoExportacion> {
        const res = await api.post(`${BASE}/sui-fc09/`, params)
        return res.data
    }

    // ═══ Dashboard y Consultas ═══

    static async getDashboard(): Promise<{ success: boolean; data: DashboardReportes }> {
        const res = await api.get(`${BASE}/dashboard/`)
        return res.data
    }

    static async getCalendario(params?: {
        vigencia?: number
        plataforma?: string
        solo_pendientes?: boolean
    }): Promise<{ success: boolean; data: CalendarioReporte[]; total: number }> {
        const queryParams = new URLSearchParams()
        if (params?.vigencia) queryParams.set('vigencia', String(params.vigencia))
        if (params?.plataforma) queryParams.set('plataforma', params.plataforma)
        if (params?.solo_pendientes) queryParams.set('solo_pendientes', 'true')

        const qs = queryParams.toString()
        const res = await api.get(`${BASE}/calendario/${qs ? `?${qs}` : ''}`)
        return res.data
    }

    static async getHistorial(params?: {
        plataforma?: string
        estado?: string
        periodo?: string
        limit?: number
    }): Promise<{ success: boolean; data: ReporteGenerado[] }> {
        const queryParams = new URLSearchParams()
        if (params?.plataforma) queryParams.set('plataforma', params.plataforma)
        if (params?.estado) queryParams.set('estado', params.estado)
        if (params?.periodo) queryParams.set('periodo', params.periodo)
        if (params?.limit) queryParams.set('limit', String(params.limit))

        const qs = queryParams.toString()
        const res = await api.get(`${BASE}/historial/${qs ? `?${qs}` : ''}`)
        return res.data
    }

    // ═══ Utilidades ═══

    /**
     * Descarga un archivo a partir del contenido texto del reporte generado.
     */
    static descargarArchivo(contenido: string, nombreArchivo: string, mimeType = 'text/plain') {
        const blob = new Blob([contenido], { type: `${mimeType};charset=utf-8` })
        const url = window.URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = nombreArchivo
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        window.URL.revokeObjectURL(url)
    }
}

export default ExportacionReportesService
