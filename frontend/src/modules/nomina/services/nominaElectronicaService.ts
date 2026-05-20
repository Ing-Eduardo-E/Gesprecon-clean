/**
 * Servicio de API para Nómina Electrónica Colombia
 * Resolución DIAN 000013 de 2021
 *
 * Endpoints:
 *   GET    /nomina/nomina-electronica/                  Lista documentos
 *   GET    /nomina/nomina-electronica/{id}/             Detalle documento
 *   POST   /nomina/nomina-electronica/generar/          Genera para un empleado
 *   POST   /nomina/nomina-electronica/generar-periodo/  Genera masivamente
 *   POST   /nomina/nomina-electronica/{id}/enviar/      Envía a DIAN
 *   POST   /nomina/nomina-electronica/enviar-pendientes/ Envía todos pendientes
 *   GET    /nomina/nomina-electronica/{id}/consultar-estado/ Consulta estado
 *   POST   /nomina/nomina-electronica/nota-ajuste/      Genera nota de ajuste
 *   GET    /nomina/nomina-electronica/configuracion/    Ver configuración
 *   PATCH  /nomina/nomina-electronica/configuracion/    Actualizar configuración
 *   GET    /nomina/nomina-electronica/estadisticas/     Estadísticas por periodo
 *   GET    /nomina/nomina-electronica/{id}/descargar-xml/ Descarga XML
 *   GET    /nomina/nomina-electronica/validar-configuracion/ Valida config
 */

import api from '@/services/api';
import type {
  DocumentoNEListItem,
  DocumentoNEDetail,
  DocumentoNEFilters,
  PaginatedDocumentosNE,
  ConfigNominaElectronica,
  ConfigNEUpdateData,
  ResultadoGeneracion,
  ResultadoEnvio,
  ResumenGeneracion,
  ResumenEnvio,
  EstadisticasNE,
  ValidacionConfig,
} from '../types/nominaElectronica.types';

const BASE_URL = '/nomina/nomina-electronica';

export const nominaElectronicaService = {
  // ============================================
  // CRUD de Documentos
  // ============================================

  /**
   * Lista documentos de nómina electrónica con paginación y filtros
   */
  listar: async (filters: DocumentoNEFilters = {}): Promise<PaginatedDocumentosNE> => {
    const params = new URLSearchParams();

    if (filters.estado_dian) params.append('estado_dian', filters.estado_dian);
    if (filters.tipo_documento) params.append('tipo_documento', filters.tipo_documento);
    if (filters.periodo) params.append('periodo', filters.periodo.toString());
    if (filters.search) params.append('search', filters.search);
    if (filters.ordering) params.append('ordering', filters.ordering);
    if (filters.page) params.append('page', filters.page.toString());
    if (filters.page_size) params.append('page_size', filters.page_size.toString());

    const response = await api.get(`${BASE_URL}/?${params}`);
    return response.data;
  },

  /**
   * Obtiene detalle de un documento
   */
  obtener: async (id: number): Promise<DocumentoNEDetail> => {
    const response = await api.get(`${BASE_URL}/${id}/`);
    return response.data;
  },

  // ============================================
  // Generación de Documentos
  // ============================================

  /**
   * Genera documento electrónico para un empleado específico
   */
  generar: async (nominaEmpleadoId: number): Promise<ResultadoGeneracion> => {
    const response = await api.post(`${BASE_URL}/generar/`, {
      nomina_empleado_id: nominaEmpleadoId,
    });
    return response.data;
  },

  /**
   * Genera documentos electrónicos para todos los empleados de un periodo
   */
  generarPeriodo: async (
    periodoId: number,
    empleadosIds?: number[]
  ): Promise<ResumenGeneracion> => {
    const response = await api.post(`${BASE_URL}/generar-periodo/`, {
      periodo_id: periodoId,
      empleados_ids: empleadosIds || [],
    });
    return response.data;
  },

  /**
   * Genera una nota de ajuste para un documento existente
   */
  generarNotaAjuste: async (
    documentoOriginalId: number,
    nominaEmpleadoId: number,
    tipoNota?: string
  ): Promise<ResultadoGeneracion> => {
    const response = await api.post(`${BASE_URL}/nota-ajuste/`, {
      documento_original_id: documentoOriginalId,
      nomina_empleado_id: nominaEmpleadoId,
      tipo_nota: tipoNota || 'reemplazo',
    });
    return response.data;
  },

  // ============================================
  // Envío a DIAN
  // ============================================

  /**
   * Envía un documento específico a DIAN
   */
  enviar: async (documentoId: number): Promise<ResultadoEnvio> => {
    const response = await api.post(`${BASE_URL}/${documentoId}/enviar/`);
    return response.data;
  },

  /**
   * Envía todos los documentos pendientes a DIAN
   */
  enviarPendientes: async (
    limite?: number,
    periodoId?: number
  ): Promise<ResumenEnvio> => {
    const response = await api.post(`${BASE_URL}/enviar-pendientes/`, {
      limite: limite || 50,
      periodo_id: periodoId,
    });
    return response.data;
  },

  /**
   * Consulta el estado de un documento en DIAN
   */
  consultarEstado: async (documentoId: number): Promise<ResultadoEnvio> => {
    const response = await api.get(`${BASE_URL}/${documentoId}/consultar-estado/`);
    return response.data;
  },

  // ============================================
  // Configuración
  // ============================================

  /**
   * Obtiene la configuración de nómina electrónica
   */
  obtenerConfiguracion: async (): Promise<ConfigNominaElectronica> => {
    const response = await api.get(`${BASE_URL}/configuracion/`);
    return response.data;
  },

  /**
   * Actualiza la configuración de nómina electrónica
   */
  actualizarConfiguracion: async (
    data: ConfigNEUpdateData
  ): Promise<ConfigNominaElectronica> => {
    const response = await api.patch(`${BASE_URL}/configuracion/`, data);
    return response.data;
  },

  /**
   * Valida que la configuración esté completa
   */
  validarConfiguracion: async (): Promise<ValidacionConfig> => {
    const response = await api.get(`${BASE_URL}/validar-configuracion/`);
    return response.data;
  },

  // ============================================
  // Estadísticas y Reportes
  // ============================================

  /**
   * Obtiene estadísticas de documentos electrónicos por periodo
   */
  obtenerEstadisticas: async (periodoId: number): Promise<EstadisticasNE> => {
    const response = await api.get(`${BASE_URL}/estadisticas/?periodo_id=${periodoId}`);
    return response.data;
  },

  /**
   * Descarga el XML de un documento
   */
  descargarXML: async (documentoId: number): Promise<Blob> => {
    const response = await api.get(`${BASE_URL}/${documentoId}/descargar-xml/`, {
      responseType: 'blob',
    });
    return response.data;
  },

  // ============================================
  // Helpers
  // ============================================

  /**
   * Descarga y guarda el XML como archivo
   */
  descargarYGuardarXML: async (documentoId: number, nombreArchivo: string): Promise<void> => {
    const blob = await nominaElectronicaService.descargarXML(documentoId);
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = nombreArchivo.endsWith('.xml') ? nombreArchivo : `${nombreArchivo}.xml`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  },
};

export default nominaElectronicaService;
