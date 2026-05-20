/**
 * Servicio para consultar contratos del SECOP II a través del proxy backend.
 * El proxy llama a datos.gov.co y normaliza la respuesta.
 *
 * Endpoint: GET /api/contratacion/secop/consulta/
 */
import api from '@/services/api';
import type { SecopConsultaParams, SecopConsultaResponse } from '../types/secopConsulta.types';

export const secopConsultaService = {
    /**
     * Busca contratos de prestación de servicios en SECOP II.
     * El backend filtra automáticamente por:
     *   - tipo_de_contrato = 'Prestación de servicios'
     *   - modalidad_de_contratacion = 'Contratación directa'
     */
    buscar: async (params: SecopConsultaParams): Promise<SecopConsultaResponse> => {
        const response = await api.get<SecopConsultaResponse>(
            '/contratacion/secop/consulta/',
            { params }
        );
        return response.data;
    },
};
