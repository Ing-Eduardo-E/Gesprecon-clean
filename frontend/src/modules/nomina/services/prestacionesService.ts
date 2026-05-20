/**
 * Servicio de API para Prestaciones Sociales
 * Sistema de Nómina para entidades públicas colombianas
 *
 * NOTA: Las URLs usan /nomina/ (api.ts ya incluye /api/ en el baseURL)
 */

import api from '@/services/api';
import type {
  LiquidacionPrestaciones,
  LiquidacionIndividualCreateData,
  SimulacionPrestacionesResponse,
  ControlVacaciones,
  SolicitudVacaciones,
  SolicitudVacacionesListItem,
  SolicitudVacacionesCreateData,
  CompensarVacacionesData,
  SimulacionRetroactivo,
  SimulacionRetroactivoCreateData,
  LiquidarRetroactivoResponse,
  PaginatedResponse,
  ReajustePrestaciones,
  LiquidarReajusteResponse,
} from '../types';

// ============================================
// Servicio de Liquidación de Prestaciones
// ============================================

const LIQUIDACIONES_URL = '/nomina/liquidaciones-prestaciones';

export const liquidacionPrestacionesService = {
  /**
   * Listar liquidaciones
   */
  listar: async (empleadoId?: number): Promise<LiquidacionPrestaciones[]> => {
    const params = empleadoId ? `?empleado_id=${empleadoId}` : '';
    const response = await api.get(`${LIQUIDACIONES_URL}/${params}`);
    return response.data.results || response.data;
  },

  /**
   * Obtener detalle de liquidación
   */
  obtener: async (id: number): Promise<LiquidacionPrestaciones> => {
    const response = await api.get(`${LIQUIDACIONES_URL}/${id}/`);
    return response.data;
  },

  /**
   * Crear liquidación
   */
  crear: async (data: LiquidacionIndividualCreateData): Promise<LiquidacionPrestaciones> => {
    const response = await api.post(`${LIQUIDACIONES_URL}/`, data);
    return response.data;
  },

  /**
   * Simular liquidación individual (sin persistir)
   */
  simular: async (data: LiquidacionIndividualCreateData): Promise<SimulacionPrestacionesResponse> => {
    const response = await api.post(`${LIQUIDACIONES_URL}/calcular/`, data);
    return response.data;
  },

  /**
   * Crear liquidación individual (persiste + documentos presupuestales)
   */
  crearIndividual: async (data: LiquidacionIndividualCreateData): Promise<LiquidacionPrestaciones> => {
    const response = await api.post(`${LIQUIDACIONES_URL}/`, data);
    return response.data;
  },

  /**
   * Listar con filtros
   */
  listarConFiltros: async (filtros: {
    empleado_id?: number;
    tipo?: string;
    estado?: string;
  }): Promise<LiquidacionPrestaciones[]> => {
    const params = new URLSearchParams();
    if (filtros.empleado_id) params.append('empleado_id', String(filtros.empleado_id));
    if (filtros.tipo) params.append('tipo', filtros.tipo);
    if (filtros.estado) params.append('estado', filtros.estado);
    const response = await api.get(`${LIQUIDACIONES_URL}/?${params}`);
    return response.data.results || response.data;
  },

  /**
   * Eliminar liquidación
   */
  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${LIQUIDACIONES_URL}/${id}/`);
  },

  /**
   * Aprobar liquidación (BORRADOR → APROBADA)
   */
  aprobar: async (id: number): Promise<LiquidacionPrestaciones> => {
    const response = await api.post(`${LIQUIDACIONES_URL}/${id}/aprobar/`);
    return response.data;
  },

  /**
   * Pagar liquidación (APROBADA → EN_PAGO + genera PPs individuales por prestación)
   */
  pagar: async (id: number): Promise<LiquidacionPrestaciones & { documentos_presupuestales?: Record<string, unknown> }> => {
    const response = await api.post(`${LIQUIDACIONES_URL}/${id}/pagar/`);
    return response.data;
  },

  /**
   * Consultar estado de pago de cada prestación en una liquidación EN_PAGO.
   * Retorna conceptos (OPDetalleRubro) con estado PENDIENTE o PAGADO.
   */
  estadoPagos: async (id: number): Promise<{
    liquidacion_id: number;
    estado_liquidacion: string;
    total_prestaciones: string;
    total_pagado: string;
    total_pendiente: string;
    conceptos: Array<{
      detalle_op_id: number;
      concepto: string;
      valor: string;
      estado: 'PENDIENTE' | 'PAGADO' | 'ANULADO';
      pp_id: number | null;
      numero_pp: string | null;
      fecha_pago: string | null;
      numero_comprobante: string | null;
    }>;
  }> => {
    const response = await api.get(`${LIQUIDACIONES_URL}/${id}/estado-pagos/`);
    return response.data;
  },

  /**
   * Confirmar pago de conceptos seleccionados. Crea los PPs en este momento
   * con numeración consecutiva y fecha real del pago.
   */
  confirmarPago: async (id: number, data: {
    detalle_op_ids: number[];
    fecha_pago?: string;
    medio_pago?: string;
    numero_comprobante?: string;
    observaciones?: string;
  }): Promise<{
    confirmados: Array<{ numero_pp: string; concepto: string; valor: string; fecha_pago: string }>;
    errores: string[];
    fecha_pago: string;
    estado_liquidacion: string;
    todos_pagados: boolean;
  }> => {
    const response = await api.post(`${LIQUIDACIONES_URL}/${id}/confirmar-pago/`, data);
    return response.data;
  },

  /**
   * Genera el comprobante de pago de una liquidación (HTML o PDF).
   * Abre el resultado en una pestaña nueva del navegador.
   *
   * @param id - ID de la liquidación
   * @param opts.formato - 'pdf' (default) | 'html'
   */
  generarComprobantePago: async (
    id: number,
    opts: { formato?: 'pdf' | 'html' } = {}
  ): Promise<void> => {
    const params = new URLSearchParams();
    if (opts.formato) params.set('formato', opts.formato);

    const baseUrl = import.meta.env.VITE_API_URL || '/api';
    const url = `${baseUrl}${LIQUIDACIONES_URL}/${id}/comprobante-pago/${params.toString() ? '?' + params.toString() : ''}`;
    window.open(url, '_blank');
  },

  /**
   * Obtiene los datos del Comprobante de Egreso de una liquidación individual.
   * Retorna snapshot inmutable (si ya pagada) o vista previa (si en pago).
   */
  comprobanteEgreso: async (id: number): Promise<{
    liquidacion_id: number;
    estado: string;
    inmutable: boolean;
    comprobantes: Record<string, unknown>[];
  }> => {
    const response = await api.get(`${LIQUIDACIONES_URL}/${id}/comprobante-egreso/`);
    return response.data;
  },

  /**
   * Recalcular valores de una liquidación en estado BORRADOR o APROBADA.
   * Actualiza los montos en el registro existente sin cambiar el estado.
   */
  recalcular: async (id: number): Promise<LiquidacionPrestaciones> => {
    const response = await api.post(`${LIQUIDACIONES_URL}/${id}/recalcular/`);
    return response.data;
  },

  /**
   * Anular liquidación (BORRADOR/APROBADA/EN_PAGO → ANULADA)
   */
  anular: async (id: number): Promise<LiquidacionPrestaciones> => {
    const response = await api.post(`${LIQUIDACIONES_URL}/${id}/anular/`);
    return response.data;
  },

  /**
   * Genera la resolución de liquidación de prestaciones (PDF o HTML).
   * Abre el resultado en una pestaña nueva del navegador.
   *
   * @param id - ID de la liquidación
   * @param opts.numeroResolucion - Número textual de la resolución, p.ej. '025-2025'
   * @param opts.fechaResolucion  - Fecha del acto en formato YYYY-MM-DD (default: hoy)
   * @param opts.formato          - 'pdf' (default) | 'html'
   */
  generarResolucion: async (
    id: number,
    opts: {
      numeroResolucion?: string;
      fechaResolucion?: string;
      formato?: 'pdf' | 'html';
    } = {}
  ): Promise<void> => {
    const params = new URLSearchParams();
    if (opts.numeroResolucion) params.set('numero_resolucion', opts.numeroResolucion);
    if (opts.fechaResolucion) params.set('fecha_resolucion', opts.fechaResolucion);
    if (opts.formato) params.set('formato', opts.formato);

    // Usar la URL base de la API para abrir en pestaña nueva
    const baseUrl = import.meta.env.VITE_API_URL || '/api';
    const url = `${baseUrl}${LIQUIDACIONES_URL}/${id}/resolucion/${params.toString() ? '?' + params.toString() : ''}`;
    window.open(url, '_blank');
  },
};

// ============================================
// Servicio de Control de Vacaciones
// ============================================

const CONTROL_VACACIONES_URL = '/nomina/control-vacaciones';

export const controlVacacionesService = {
  /**
   * Listar control de vacaciones
   */
  listar: async (): Promise<ControlVacaciones[]> => {
    const response = await api.get(`${CONTROL_VACACIONES_URL}/`);
    return response.data.results || response.data;
  },

  /**
   * Obtener control de vacaciones por empleado
   */
  obtenerPorEmpleado: async (empleadoId: number): Promise<ControlVacaciones> => {
    const response = await api.get(`${CONTROL_VACACIONES_URL}/?empleado_id=${empleadoId}`);
    const data = response.data.results || response.data;
    return Array.isArray(data) ? data[0] : data;
  },

  /**
   * Obtener detalle de control
   */
  obtener: async (id: number): Promise<ControlVacaciones> => {
    const response = await api.get(`${CONTROL_VACACIONES_URL}/${id}/`);
    return response.data;
  },
};

// ============================================
// Servicio de Solicitudes de Vacaciones
// ============================================

const SOLICITUDES_VACACIONES_URL = '/nomina/solicitudes-vacaciones';

export const solicitudVacacionesService = {
  /**
   * Listar solicitudes
   */
  listar: async (estado?: string, empleadoId?: number): Promise<PaginatedResponse<SolicitudVacacionesListItem>> => {
    const params = new URLSearchParams();
    if (estado) params.append('estado', estado);
    if (empleadoId) params.append('empleado_id', empleadoId.toString());
    
    const response = await api.get(`${SOLICITUDES_VACACIONES_URL}/?${params}`);
    return response.data;
  },

  /**
   * Obtener detalle de solicitud
   */
  obtener: async (id: number): Promise<SolicitudVacaciones> => {
    const response = await api.get(`${SOLICITUDES_VACACIONES_URL}/${id}/`);
    return response.data;
  },

  /**
   * Crear solicitud de vacaciones
   */
  crear: async (data: SolicitudVacacionesCreateData): Promise<SolicitudVacaciones> => {
    const response = await api.post(`${SOLICITUDES_VACACIONES_URL}/`, data);
    return response.data;
  },

  /**
   * Aprobar solicitud
   */
  aprobar: async (id: number, observaciones?: string): Promise<{ mensaje: string }> => {
    const response = await api.post(`${SOLICITUDES_VACACIONES_URL}/${id}/aprobar/`, { observaciones });
    return response.data;
  },

  /**
   * Rechazar solicitud
   */
  rechazar: async (id: number, motivo: string): Promise<{ mensaje: string }> => {
    const response = await api.post(`${SOLICITUDES_VACACIONES_URL}/${id}/rechazar/`, { motivo });
    return response.data;
  },

  /**
   * Eliminar/cancelar solicitud
   */
  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${SOLICITUDES_VACACIONES_URL}/${id}/`);
  },

  /**
   * Compensar vacaciones en dinero
   */
  compensar: async (id: number, data: CompensarVacacionesData): Promise<{ mensaje: string; valor_compensacion: number }> => {
    const response = await api.post(`${SOLICITUDES_VACACIONES_URL}/${id}/compensar/`, data);
    return response.data;
  },
};

// ============================================
// Servicio de Retroactivos
// ============================================

const RETROACTIVOS_URL = '/nomina/retroactivos/simulaciones';

export const retroactivoService = {
  /**
   * Listar simulaciones de retroactivo
   */
  listar: async (estado?: string): Promise<SimulacionRetroactivo[]> => {
    const params = estado ? `?estado=${estado}` : '';
    const response = await api.get(`${RETROACTIVOS_URL}/${params}`);
    return response.data.results || response.data;
  },

  /**
   * Obtener detalle de simulación
   */
  obtener: async (id: number): Promise<SimulacionRetroactivo> => {
    const response = await api.get(`${RETROACTIVOS_URL}/${id}/`);
    return response.data;
  },

  /**
   * Eliminar simulación (solo borrador, simulado, error, cancelado)
   */
  eliminar: async (id: number): Promise<void> => {
    await api.delete(`${RETROACTIVOS_URL}/${id}/`);
  },

  /**
   * Cancelar simulación (soft-delete para aprobado/revision)
   */
  cancelar: async (id: number, motivo?: string): Promise<SimulacionRetroactivo> => {
    const response = await api.post(`${RETROACTIVOS_URL}/${id}/cancelar/`, { motivo: motivo || '' });
    return response.data;
  },

  /**
   * Crear y simular retroactivo
   */
  crear: async (data: SimulacionRetroactivoCreateData): Promise<SimulacionRetroactivo> => {
    const response = await api.post(`${RETROACTIVOS_URL}/`, data);
    return response.data;
  },

  /**
   * Ejecutar simulación
   */
  simular: async (id: number): Promise<SimulacionRetroactivo> => {
    const response = await api.post(`${RETROACTIVOS_URL}/${id}/simular/`);
    return response.data;
  },

  /**
   * Aprobar simulación
   */
  aprobar: async (id: number, observaciones?: string): Promise<{ mensaje: string }> => {
    const response = await api.post(`${RETROACTIVOS_URL}/${id}/aprobar/`, { observaciones });
    return response.data;
  },

  /**
   * Liquidar retroactivo (generar documentos presupuestales CDP→RP→OP→PP→CE)
   */
  liquidar: async (id: number, fechaExpedicion?: string): Promise<LiquidarRetroactivoResponse> => {
    const response = await api.post(`${RETROACTIVOS_URL}/${id}/liquidar/`, { fecha_expedicion: fechaExpedicion });
    return response.data;
  },

  revertir: async (id: number, motivo: string): Promise<{
    mensaje: string;
    simulacion_id: number;
    estado: string;
    documentos_anulados: string[];
    empleados_revertidos: number;
    advertencias: string[];
  }> => {
    const response = await api.post(`${RETROACTIVOS_URL}/${id}/revertir/`, { motivo });
    return response.data;
  },

  devolverBorrador: async (id: number, motivo?: string): Promise<{ mensaje: string; estado: string }> => {
    const response = await api.post(`${RETROACTIVOS_URL}/${id}/devolver-borrador/`, { motivo: motivo || '' });
    return response.data;
  },

  /**
   * Obtiene el reajuste de prestaciones calculado para una simulación.
   * Retorna null si no se ha calculado aún.
   */
  getReajustePrestaciones: async (id: number): Promise<ReajustePrestaciones | null> => {
    const response = await api.get(`${RETROACTIVOS_URL}/${id}/reajuste-prestaciones/`);
    return response.data;
  },

  /**
   * Calcula (o recalcula) el reajuste de prestaciones por retroactivo salarial.
   * Aplica la fórmula: reajuste = valor_pagado × (sal_nuevo - sal_anterior) / sal_anterior
   * Solo aplica a LiquidacionPrestaciones en estado PAGADA o EN_PAGO
   * cuya fecha_fin >= simulacion.fecha_vigencia.
   */
  calcularReajustePrestaciones: async (id: number): Promise<ReajustePrestaciones> => {
    const response = await api.post(`${RETROACTIVOS_URL}/${id}/reajuste-prestaciones/`);
    return response.data;
  },

  /**
   * Genera las liquidaciones de reajuste (LiquidacionPrestaciones tipo RETROACTIVO, estado BORRADOR).
   * Una por empleado afectado. Se procesan luego en el flujo normal de Prestaciones.
   */
  liquidarReajustePrestaciones: async (
    id: number,
    fechaLiquidacion?: string,
  ): Promise<LiquidarReajusteResponse> => {
    const response = await api.post(
      `${RETROACTIVOS_URL}/${id}/liquidar-reajuste-prestaciones/`,
      { fecha_liquidacion: fechaLiquidacion },
    );
    return response.data;
  },

};

export default {
  liquidacionPrestaciones: liquidacionPrestacionesService,
  controlVacaciones: controlVacacionesService,
  solicitudVacaciones: solicitudVacacionesService,
  retroactivo: retroactivoService,
};
