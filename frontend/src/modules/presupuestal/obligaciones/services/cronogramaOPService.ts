/**
 * Servicio API para Cronogramas de Pago de OP
 * 
 * Consume los endpoints REST del backend para gestionar
 * los cronogramas de pago heredados desde RP hacia OP.
 */
import api from '@/services/api'
import type {
    CuotaCronogramaOP,
    ResumenCronogramaOP,
    HeredarCronogramaRequest,
    HeredarCronogramaResponse,
    CuotasPorOPResponse,
    ResumenCronogramaResponse,
    MarcarCuotaPagadaRequest,
    ActualizarEstadoCuotaRequest,
    CuotaOperacionResponse,
    EstadisticasCronogramasResponse,
    FiltrosCuotasOP,
} from '../types/cronograma.types'

const API_BASE = '/presupuestal/obligaciones-presupuestales/cronogramas'

export const cronogramaOPService = {
    /**
     * Heredar cronograma desde RP a OP
     * 
     * POST /api/presupuestal/obligaciones-presupuestales/cronogramas/heredar/
     */
    async heredarCronograma(
        data: HeredarCronogramaRequest
    ): Promise<HeredarCronogramaResponse> {
        const response = await api.post<HeredarCronogramaResponse>(
            `${API_BASE}/heredar/`,
            data
        )
        return response.data
    },

    /**
     * Obtener todas las cuotas de una OP
     * 
     * GET /api/presupuestal/obligaciones-presupuestales/cronogramas/por_op/{op_id}/
     */
    async obtenerCuotasPorOP(opId: number): Promise<CuotaCronogramaOP[]> {
        const response = await api.get<CuotasPorOPResponse>(
            `${API_BASE}/por_op/${opId}/`
        )
        return response.data.data
    },

    /**
     * Obtener resumen estadístico del cronograma de una OP
     * 
     * GET /api/presupuestal/obligaciones-presupuestales/cronogramas/resumen/{op_id}/
     */
    async obtenerResumenCronograma(opId: number): Promise<ResumenCronogramaOP> {
        const response = await api.get<ResumenCronogramaResponse>(
            `${API_BASE}/resumen/${opId}/`
        )
        return response.data.data
    },

    /**
     * Obtener detalle de una cuota específica
     * 
     * GET /api/presupuestal/obligaciones-presupuestales/cronogramas/{cuota_id}/
     */
    async obtenerCuota(cuotaId: number): Promise<CuotaCronogramaOP> {
        const response = await api.get<CuotaCronogramaOP>(`${API_BASE}/${cuotaId}/`)
        return response.data
    },

    /**
     * Listar todas las cuotas con filtros opcionales
     * 
     * GET /api/presupuestal/obligaciones-presupuestales/cronogramas/
     */
    async listar(filtros?: FiltrosCuotasOP): Promise<CuotaCronogramaOP[]> {
        const params = new URLSearchParams()

        if (filtros?.op) params.append('op', filtros.op.toString())
        if (filtros?.estado) params.append('estado', filtros.estado)
        if (filtros?.numero_cuota) params.append('numero_cuota', filtros.numero_cuota.toString())

        const queryString = params.toString()
        const url = queryString ? `${API_BASE}/?${queryString}` : `${API_BASE}/`

        const response = await api.get<{ results: CuotaCronogramaOP[] }>(url)
        return response.data.results
    },

    /**
     * Marcar una cuota como pagada
     * 
     * POST /api/presupuestal/obligaciones-presupuestales/cronogramas/{cuota_id}/marcar-pagada/
     */
    async marcarCuotaPagada(
        cuotaId: number,
        data?: MarcarCuotaPagadaRequest
    ): Promise<CuotaOperacionResponse> {
        const response = await api.post<CuotaOperacionResponse>(
            `${API_BASE}/${cuotaId}/marcar-pagada/`,
            data || {}
        )
        return response.data
    },

    /**
     * Actualizar el estado de una cuota
     * 
     * POST /api/presupuestal/obligaciones-presupuestales/cronogramas/{cuota_id}/actualizar-estado/
     */
    async actualizarEstadoCuota(
        cuotaId: number,
        data: ActualizarEstadoCuotaRequest
    ): Promise<CuotaOperacionResponse> {
        const response = await api.post<CuotaOperacionResponse>(
            `${API_BASE}/${cuotaId}/actualizar-estado/`,
            data
        )
        return response.data
    },

    /**
     * Obtener estadísticas generales de cronogramas
     * 
     * GET /api/presupuestal/obligaciones-presupuestales/cronogramas/estadisticas/
     */
    async obtenerEstadisticas(): Promise<EstadisticasCronogramasResponse> {
        const response = await api.get<EstadisticasCronogramasResponse>(
            `${API_BASE}/estadisticas/`
        )
        return response.data
    },

    /**
     * Verificar si una OP tiene cronograma heredado
     */
    async verificarCronogramaHeredado(opId: number): Promise<boolean> {
        try {
            const cuotas = await this.obtenerCuotasPorOP(opId)
            return cuotas.length > 0
        } catch {
            return false
        }
    },
}

export default cronogramaOPService
