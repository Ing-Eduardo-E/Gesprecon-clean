/**
 * Servicio de Reportes de Empleados
 * Conecta con endpoints existentes de reportes de empleados
 */

import api from '@/services/api';
import type { FiltroReporte } from '../types';

const REPORTES_URL = '/nomina/reportes';

/**
 * Reporte de planta de personal
 */
export interface ReportePlantaPersonal {
  fecha_corte: string;
  total_empleados: number;
  empleados: Array<{
    empleado_id: number;
    nombre_completo: string;
    identificacion: string;
    cargo: string;
    tipo_contrato: string;
    salario_mensual: number;
    centro_costo: string;
    fecha_ingreso: string;
    estado: string;
  }>;
  resumen_por_cargo: Array<{
    cargo: string;
    cantidad: number;
    total_salarios: number;
  }>;
}

/**
 * Reporte de empleados por centro de costo
 */
export interface ReporteEmpleadosPorCC {
  periodo_id: number;
  centros_costo: Array<{
    centro_costo_id: number;
    centro_costo_nombre: string;
    cantidad_empleados: number;
    total_salarios: number;
    total_devengos: number;
    total_deducciones: number;
    total_neto: number;
    empleados: Array<{
      empleado_id: number;
      nombre: string;
      cargo: string;
      salario: number;
    }>;
  }>;
}

/**
 * Reporte de ingresos y retiros
 */
export interface ReporteIngresosRetiros {
  periodo_id: number;
  periodo_descripcion: string;
  ingresos: Array<{
    empleado_id: number;
    nombre: string;
    cargo: string;
    tipo_contrato: string;
    fecha_ingreso: string;
    salario: number;
  }>;
  retiros: Array<{
    empleado_id: number;
    nombre: string;
    cargo: string;
    tipo_contrato: string;
    fecha_retiro: string;
    motivo_retiro: string;
  }>;
  resumen: {
    total_ingresos: number;
    total_retiros: number;
    variacion_neta: number;
  };
}

/**
 * Certificado de ingresos y retenciones (Formulario 220)
 */
export interface CertificadoIngresos {
  empleado_id: number;
  anio: number;
  empleado_nombre: string;
  empleado_identificacion: string;
  ingresos_brutos: number;
  deducciones: Array<{
    concepto: string;
    valor: number;
  }>;
  retenciones: Array<{
    concepto: string;
    valor: number;
  }>;
  neto_percibido: number;
  fecha_generacion: string;
}

/**
 * Servicio de reportes de empleados
 */
export const empleadosService = {
  /**
   * Genera reporte de planta de personal
   */
  generarPlantaPersonal: async (
    filtros?: FiltroReporte
  ): Promise<ReportePlantaPersonal | Blob> => {
    const response = await api.get(
      `${REPORTES_URL}/planta-personal/`,
      {
        params: filtros,
        responseType: filtros?.formato === 'json' ? 'json' : 'blob',
      }
    );
    return response.data;
  },

  /**
   * Genera reporte de empleados por centro de costo
   */
  generarEmpleadosPorCC: async (
    filtros: FiltroReporte
  ): Promise<ReporteEmpleadosPorCC | Blob> => {
    const response = await api.post(
      `${REPORTES_URL}/centro-costo/`,
      {
        ...filtros,
        tipo_reporte: 'EMPLEADOS_POR_CC',
      },
      {
        responseType: filtros.formato === 'json' ? 'json' : 'blob',
      }
    );
    return response.data;
  },

  /**
   * Genera reporte de ingresos y retiros
   */
  generarIngresosRetiros: async (
    filtros: FiltroReporte
  ): Promise<ReporteIngresosRetiros | Blob> => {
    const response = await api.post(
      `${REPORTES_URL}/ingresos-retiros/`,
      filtros,
      {
        responseType: filtros.formato === 'json' ? 'json' : 'blob',
      }
    );
    return response.data;
  },

  /**
   * Genera certificado de ingresos individual
   */
  generarCertificadoIngresos: async (
    empleadoId: number,
    anio: number,
    formato: 'pdf' | 'excel' = 'pdf'
  ): Promise<CertificadoIngresos | Blob> => {
    const response = await api.get(
      `${REPORTES_URL}/certificado-ingresos/`,
      {
        params: {
          empleado: empleadoId,
          anio,
          formato,
        },
        responseType: formato === 'pdf' ? 'blob' : 'json',
      }
    );
    return response.data;
  },

  /**
   * Genera certificados de ingresos masivos
   */
  generarCertificadosMasivos: async (
    anio: number,
    formato: 'pdf' | 'excel' = 'pdf'
  ): Promise<Blob> => {
    const response = await api.get(
      `${REPORTES_URL}/certificados-ingresos-masivo/`,
      {
        params: { anio, formato },
        responseType: 'blob',
      }
    );
    return response.data;
  },

  /**
   * Descarga certificado de ingresos
   */
  descargarCertificado: async (
    empleadoId: number,
    anio: number,
    formato: 'pdf' | 'excel' = 'pdf',
    filename?: string
  ): Promise<void> => {
    const blob = await empleadosService.generarCertificadoIngresos(
      empleadoId,
      anio,
      formato
    ) as Blob;

    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download =
      filename ||
      `certificado_ingresos_${empleadoId}_${anio}.${formato === 'pdf' ? 'pdf' : 'xlsx'}`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  },

  /**
   * Descarga certificados masivos
   */
  descargarCertificadosMasivos: async (
    anio: number,
    formato: 'pdf' | 'excel' = 'pdf',
    filename?: string
  ): Promise<void> => {
    const blob = await empleadosService.generarCertificadosMasivos(anio, formato);

    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download =
      filename || `certificados_masivos_${anio}.${formato === 'pdf' ? 'pdf' : 'xlsx'}`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  },

  /**
   * Descarga reporte de empleados
   */
  descargarReporte: async (
    tipo: 'planta-personal' | 'empleados-por-cc' | 'ingresos-retiros',
    filtros: FiltroReporte,
    filename?: string
  ): Promise<void> => {
    let blob: Blob;

    switch (tipo) {
      case 'planta-personal':
        blob = await empleadosService.generarPlantaPersonal({
          ...filtros,
          formato: 'pdf',
        }) as Blob;
        break;
      case 'empleados-por-cc':
        blob = await empleadosService.generarEmpleadosPorCC({
          ...filtros,
          formato: 'pdf',
        }) as Blob;
        break;
      case 'ingresos-retiros':
        blob = await empleadosService.generarIngresosRetiros({
          ...filtros,
          formato: 'pdf',
        }) as Blob;
        break;
      default:
        throw new Error(`Tipo de reporte no válido: ${tipo}`);
    }

    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename || `${tipo}_${new Date().getTime()}.pdf`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  },
};

export default empleadosService;
