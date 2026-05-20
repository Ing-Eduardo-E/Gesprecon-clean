/**
 * Servicio de API para Departamentos y Municipios de Colombia
 * Catálogo DANE administrable por superadministrador
 */

import api from '@/services/api'

export type Departamento = {
  id: number
  codigo_dane: string
  nombre: string
  activo: boolean
}

export type Municipio = {
  id: number
  codigo_dane: string
  nombre: string
  departamento: number
  activo: boolean
}

export const ubicacionService = {
  /** Lista todos los departamentos activos */
  listarDepartamentos: async (): Promise<Departamento[]> => {
    const response = await api.get('/departamentos/')
    return response.data.results || response.data
  },

  /** Lista municipios activos de un departamento */
  listarMunicipios: async (departamentoId: number): Promise<Municipio[]> => {
    const response = await api.get(`/departamentos/${departamentoId}/municipios/`)
    return response.data.results || response.data
  },
}
