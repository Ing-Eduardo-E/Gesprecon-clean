/**
 * Servicio para gestión de Obligaciones Presupuestales (OP)
 */
import api from "@/services/api";
import { downloadPdfDocument } from '../shared/utils';
import { logger } from '@/utils/logger'

// Tipos TypeScript para OPs
export interface ObligacionPresupuestal {
  id: number;
  numero_op: string;
  estado: 'ELABORADA' | 'CAUSADA' | 'PAGADA' | 'ANULADA';
  estado_display: string;
  valor_obligacion: string;
  concepto_obligacion: string;
  numero_factura?: string;
  fecha_factura?: string;
  periodo_causacion_inicio: string;
  periodo_causacion_fin: string;
  beneficiario_nombre: string;
  beneficiario_nit: string;
  rp_numero: string;
  numero_contrato: string;
  empresa_nombre: string;
  cronograma_numero_cuota?: number;
  cronograma_fecha_pago?: string;
  puede_causarse: boolean;
  puede_anularse: boolean;
  puede_editarse: boolean;
  elaborado_por: string;
  fecha_expedicion?: string;
  created_at: string;
  updated_at: string;
}

export interface ObligacionDetalle extends ObligacionPresupuestal {
  rp_info: {
    numero_rp: string;
    numero_contrato: string;
    objeto_contractual: string;
    valor_contrato: string;
    fecha_suscripcion: string;
    fecha_inicio: string;
    plazo_ejecucion_dias: number;
    modalidad_pago: string;
    anulado: boolean;
  };
  beneficiario_info: {
    numero_identificacion: string;
    nombre_completo: string;
    tipo_persona: string;
    direccion: string;
    telefono: string;
    email: string;
  };
  cronograma_info?: {
    numero_cuota: number;
    fecha_pago: string;
    valor_cuota: string;
    concepto: string;
    descripcion: string;
    porcentaje: string;
    requisitos: string;
    estado_cuota: string;
  };
  rubros_presupuestales: Array<{
    codigo_completo: string;
    nombre: string;
    valor_asignado: string;
  }>;
  saldo_contrato_pendiente: string;
}

export interface CrearOPDesdeRP {
  rp_id: number;
  cuota_cronograma_id?: number;
  valor_obligacion: string;
  concepto_obligacion: string;
  fecha_expedicion: string;
  periodo_causacion_inicio: string;
  periodo_causacion_fin: string;
}

export interface RPDisponible {
  id: number;
  numero_rp: string;
  numero_contrato: string;
  beneficiario_nombre: string;
  beneficiario_nit: string;
  objeto_contractual: string;
  valor_contrato: number;
  valor_causado: number;
  saldo_disponible: number;
  vigencia_fiscal: number;
  estado: string;
  tipo_operacion?: string; // Tipo de operación heredado del CDP (TP1-TP5 o C1-C12)
}

export interface CrearOPDesdeCronograma {
  cronograma_cuota_id: number;
  numero_factura?: string;
  fecha_factura?: string;
  concepto_personalizado?: string;
}

export interface PlantillaOP {
  valor_obligacion: string;
  concepto_obligacion: string;
  periodo_causacion_inicio: string;
  periodo_causacion_fin: string;
  requisitos_cumplimiento: string;
  rp_numero: string;
  rp_contrato: string;
  rp_objeto: string;
  tipo_operacion?: string; // Tipo de operación heredado del CDP (TP1-TP5 o C1-C12)
  beneficiario: {
    numero_identificacion: string;
    nombre: string;
    direccion: string;
  };
  cuota_numero: number;
  cuota_fecha: string;
  cuota_porcentaje: string;
  sugerencias: {
    numero_factura: string;
    fecha_factura: string;
    documentos_soporte: string[];
  };
  validacion: {
    puede_crear: boolean;
    errores: string[];
    advertencias: string[];
    total_errores: number;
    total_advertencias: number;
  };
}

export interface CuotaListaOP {
  id: number;
  rp_numero: string;
  numero_cuota: number;
  fecha_pago: string;
  valor_cuota: string;
  concepto: string;
  descripcion: string;
  estado_cuota: string;
  beneficiario_nombre: string;
  contrato_numero: string;
}

export interface DashboardPagos {
  metricas: {
    total_cuotas: number;
    cuotas_pendientes: number;
    cuotas_con_op: number;
    cuotas_vencidas: number;
    valor_total: string;
    valor_pendiente: string;
    valor_con_op: string;
    valor_vencido: string;
  };
  cuotas_por_mes: Record<string, {
    fecha: string;
    cuotas: Array<{ id: number; numero_cuota: number; fecha_pago: string; valor_cuota: string; concepto: string; estado: string }>;
    total_pendiente: string;
    total_con_op: string;
    count_pendiente: number;
    count_con_op: number;
  }>;
  cuotas_pendientes: Array<{
    id: number;
    rp_numero: string;
    numero_cuota: number;
    fecha_pago: string;
    valor_cuota: string;
    concepto: string;
    estado_cuota: string;
  }>;
  cuotas_vencidas: Array<{
    id: number;
    rp_numero: string;
    numero_cuota: number;
    fecha_pago: string;
    valor_cuota: string;
    concepto: string;
    dias_vencida: number;
  }>;
  fecha_desde: string;
  fecha_hasta: string;
}

export interface EstadisticasOP {
  total_ops: number;
  por_estado: {
    elaboradas: number;
    causadas: number;
    /** OPs que ya tienen PP pagado (PAGADA). Agregado en backend v2. */
    pagadas?: number;
    anuladas: number;
  };
  valores: {
    total: number;
    elaboradas: number;
    causadas: number;
    /** Valor total de OPs en estado PAGADA. Agregado en backend v2. */
    pagadas?: number;
    anuladas: number;
  };
  por_vigencia: Record<string, {
    count: number;
    valor_total: number;
  }>;
}

export interface FiltrosOP {
  estado?: 'ELABORADA' | 'CAUSADA' | 'ANULADA';
  rp?: number;
  vigencia_fiscal?: number;
  rp_numero?: string;
  beneficiario?: string;
  fecha_desde?: string;
  fecha_hasta?: string;
  search?: string;
  ordering?: string;
  page?: number;
  page_size?: number;
}

class ObligacionesService {
  private readonly baseUrl = 'presupuestal/obligaciones-presupuestales';

  /**
   * Listar obligaciones presupuestales con filtros
   */
  async listar(filtros: FiltrosOP = {}): Promise<{
    count: number;
    next: string | null;
    previous: string | null;
    results: ObligacionPresupuestal[];
  }> {
    const params = new URLSearchParams();

    Object.entries(filtros).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        params.append(key, value.toString());
      }
    });

    const url = `${this.baseUrl}/?${params.toString()}`;
    const response = await api.get(url);
    return response.data;
  }

  /**
   * Obtener detalle de una obligación presupuestal
   */
  async obtenerDetalle(id: number): Promise<ObligacionDetalle> {
    const response = await api.get(`${this.baseUrl}/${id}/`);
    return response.data;
  }

  /**
   * Obtener RPs disponibles para crear OPs
   */
  async obtenerRPsDisponibles(): Promise<RPDisponible[]> {
    try {
      const response = await api.get('presupuestal/api/v1/registros-presupuestales/', {
        params: {
          anulado: false,
          page_size: 100 // Obtener muchos RPs activos
        }
      });

      // Transformar los datos del backend al formato que necesita el frontend
      return response.data.results.map((rp: { id: number; numero_rp: string; numero_contrato: string; beneficiario_nombre?: string; beneficiario_nit?: string; beneficiario_documento?: string; objeto_contractual: string; valor_contrato: number; valor_causado?: number; vigencia_fiscal: number; estado: string }) => ({
        id: rp.id,
        numero_rp: rp.numero_rp,
        numero_contrato: rp.numero_contrato,
        beneficiario_nombre: rp.beneficiario_nombre || 'Sin beneficiario',
        beneficiario_nit: rp.beneficiario_nit || rp.beneficiario_documento || '',
        objeto_contractual: rp.objeto_contractual,
        valor_contrato: rp.valor_contrato,
        valor_causado: rp.valor_causado || 0,
        saldo_disponible: (rp.valor_contrato || 0) - (rp.valor_causado || 0),
        vigencia_fiscal: rp.vigencia_fiscal,
        estado: rp.anulado ? 'ANULADO' : 'ACTIVO',
        tipo_operacion: rp.tipo_operacion // Tipo de operación del primer CDP relacionado
      }));
    } catch (error) {
      logger.error('Error al obtener RPs disponibles:', error);
      throw error;
    }
  }

  /**
   * Crear OP desde RP (modo manual)
   */
  async crearDesdeRP(datos: CrearOPDesdeRP): Promise<ObligacionDetalle> {
    const response = await api.post(`${this.baseUrl}/crear_desde_rp/`, datos);
    return response.data;
  }

  /**
   * Crear OP desde cronograma (modo asistido)
   */
  async crearDesdeCronograma(datos: CrearOPDesdeCronograma): Promise<ObligacionDetalle> {
    const response = await api.post(`${this.baseUrl}/crear_desde_cronograma/`, datos);
    return response.data;
  }

  /**
   * Obtener plantilla de datos desde cronograma
   */
  async obtenerPlantilla(cronograma_cuota_id: number): Promise<PlantillaOP> {
    const response = await api.post(`${this.baseUrl}/obtener_plantilla/`, {
      cronograma_cuota_id
    });
    return response.data;
  }

  /**
   * Actualizar obligación presupuestal
   */
  async actualizar(id: number, datos: Partial<ObligacionPresupuestal>): Promise<ObligacionDetalle> {
    const response = await api.patch(`${this.baseUrl}/${id}/`, datos);
    return response.data;
  }

  /**
   * Causar obligación (ELABORADA → CAUSADA)
   */
  async causar(id: number, fecha_causacion: string, observaciones?: string): Promise<ObligacionDetalle> {
    const response = await api.post(`${this.baseUrl}/${id}/causar/`, {
      fecha_causacion,
      observaciones
    });
    return response.data;
  }

  /**
   * Anular obligación
   */
  async anular(id: number, motivo_anulacion: string): Promise<ObligacionDetalle> {
    const response = await api.post(`${this.baseUrl}/${id}/anular/`, {
      motivo_anulacion
    });
    return response.data;
  }

  /**
   * Obtener estadísticas de OPs
   */
  async obtenerEstadisticas(vigencia_fiscal?: number): Promise<EstadisticasOP> {
    const params = new URLSearchParams();
    if (vigencia_fiscal) params.append('vigencia_fiscal', vigencia_fiscal.toString());
    const response = await api.get(`${this.baseUrl}/estadisticas/?${params.toString()}`);
    return response.data;
  }

  /**
   * Obtener dashboard de pagos programados
   */
  async obtenerDashboardPagos(fecha_desde?: string, fecha_hasta?: string): Promise<DashboardPagos> {
    const params = new URLSearchParams();
    if (fecha_desde) params.append('fecha_desde', fecha_desde);
    if (fecha_hasta) params.append('fecha_hasta', fecha_hasta);

    const response = await api.get(`${this.baseUrl}/dashboard_pagos/?${params.toString()}`);
    return response.data;
  }

  /**
   * Obtener cuotas listas para generar OP
   */
  async obtenerCuotasListas(fecha_limite?: string): Promise<{
    count: number;
    cuotas: CuotaListaOP[];
  }> {
    const params = new URLSearchParams();
    if (fecha_limite) params.append('fecha_limite', fecha_limite);

    const response = await api.get(`${this.baseUrl}/cuotas_listas/?${params.toString()}`);
    return response.data;
  }

  /**
   * Generar OPs masivamente desde múltiples cuotas
   */
  async generarMasivo(cuotas_ids: number[], datos_comunes: Record<string, unknown> = {}): Promise<{
    total_procesadas: number;
    total_exitosas: number;
    total_errores: number;
    ops_creadas: Array<{
      cuota_id: number;
      op_numero: string;
      valor: string;
    }>;
    errores: Array<{
      cuota_id: number;
      error: string;
    }>;
  }> {
    const response = await api.post(`${this.baseUrl}/generar_masivo/`, {
      cuotas_ids,
      datos_comunes
    });
    return response.data;
  }

  /**
   * Descargar PDF oficial de una OP
   */
  async descargarPDF(id: number): Promise<void> {
    await downloadPdfDocument(
      `presupuestal/reportes/documentos/op/${id}/pdf/`,
      `OP_${id}.pdf`,
    );
  }
}

export const obligacionesService = new ObligacionesService();
export default obligacionesService;