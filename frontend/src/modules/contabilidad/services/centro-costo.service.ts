/**
 * Servicio para gestión de Centros de Costo
 */

import api from '@/services/api'
import type { ApiResponse } from '../types/contabilidad.types'

const BASE_URL = '/contabilidad/centros-costo'

export interface CentroCosto {
    id: string
    codigo: string
    nombre: string
    descripcion?: string
    activo: boolean
    empresa: string
}

class CentroCostoService {
    static async obtenerCentrosCosto(filtros?: Record<string, unknown>): Promise<ApiResponse<{
        count: number
        next: string | null
        previous: string | null
        results: CentroCosto[]
    }>> {
        const response = await api.get(`${BASE_URL}/`, { params: filtros })
        return response.data
    }

    static async obtenerCentroCosto(id: string): Promise<ApiResponse<CentroCosto>> {
        const response = await api.get(`${BASE_URL}/${id}/`)
        return response.data
    }
}

export default CentroCostoService
