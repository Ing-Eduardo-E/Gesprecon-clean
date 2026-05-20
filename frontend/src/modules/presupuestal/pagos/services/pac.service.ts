import api from '@/services/api'
import { PAC, InicializarPACParams, DetalleAnticipoParams } from '../types/pac.types'

const BASE_URL = 'presupuestal/pagos-presupuestales/pacs'

export const pacService = {
    getByVigencia: async (vigencia: number): Promise<PAC[]> => {
        const response = await api.get<PAC[]>(`${BASE_URL}/`, {
            params: { vigencia }
        })
        return response.data
    },

    inicializar: async (params: InicializarPACParams): Promise<{ message: string, created_count: number }> => {
        const response = await api.post(`${BASE_URL}/inicializar_vigencia/`, params)
        return response.data
    },

    actualizarCupo: async (id: number, cupo_aprobado: number): Promise<PAC> => {
        const response = await api.patch<PAC>(`${BASE_URL}/${id}/`, { cupo_aprobado })
        return response.data
    },

    anticipar: async (params: DetalleAnticipoParams): Promise<{ message: string }> => {
        const response = await api.post(`${BASE_URL}/anticipar/`, params)
        return response.data
    }
}
