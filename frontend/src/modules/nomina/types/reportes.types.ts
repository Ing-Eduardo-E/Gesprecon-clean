/**
 * Tipos para el módulo de Nómina - Reportes
 * Alineados con los modelos de Django y la API REST
 * 
 * Sistema de Nómina para entidades públicas colombianas
 */

// ============================================
// TIPOS: Filtros de Reportes
// ============================================

export interface FiltroReporte {
  empresa_id: number;
  periodo_id?: number;
  anio?: number;
  mes?: number;
  fecha_inicio?: string;
  fecha_fin?: string;
  empleado_ids?: number[];
  dependencia?: string;
  centro_costo?: string;
  formato?: 'json' | 'excel' | 'pdf' | 'csv' | 'txt';
}

// ============================================
// TIPOS: Reporte PILA
// ============================================

export interface DatoPILA {
  tipo_registro: string;
  tipo_documento_empleado: string;
  numero_documento: string;
  tipo_cotizante: string;
  subtipo_cotizante: string;
  extranjero_no_obligado_pension: string;
  colombiano_exterior: string;
  codigo_departamento?: string;
  codigo_municipio?: string;
  primer_apellido: string;
  segundo_apellido?: string;
  primer_nombre: string;
  segundo_nombre?: string;
  dias_cotizados_pension: number;
  dias_cotizados_salud: number;
  dias_cotizados_arl: number;
  dias_cotizados_caja: number;
  ibc_pension: number;
  ibc_salud: number;
  ibc_riesgos: number;
  ibc_caja: number;
  tarifa_pension: number;
  tarifa_salud: number;
  tarifa_riesgos: number;
  tarifa_caja: number;
  cotizacion_pension: number;
  cotizacion_salud: number;
  cotizacion_riesgos: number;
  cotizacion_caja: number;
  aporte_fsp_solidaridad: number;
  aporte_fsp_subsistencia: number;
  codigo_eps: string;
  codigo_fondo_pension: string;
  codigo_arl: string;
  codigo_caja: string;
  fecha_ingreso?: string;
  fecha_retiro?: string;
  tipo_salario: string;
  novedad_ingreso?: string;
  novedad_retiro?: string;
  novedad_variacion_permanente_salario?: string;
  novedad_vacaciones?: string;
  novedad_licencia?: string;
  novedad_incapacidad_general?: string;
  novedad_licencia_maternidad?: string;
  dias_incapacidad?: number;
  total_cotizacion: number;
}

export interface ReportePILA {
  periodo_id: number;
  periodo_codigo: string;
  periodo_descripcion: string;
  fecha_generacion: string;
  total_empleados: number;
  total_ibc: number;
  total_aportes_salud: number;
  total_aportes_pension: number;
  total_aportes_riesgos: number;
  total_aportes_parafiscales: number;
  total_general: number;
  datos: DatoPILA[];
  archivo?: string; // URL o base64 del archivo generado
}

// ============================================
// TIPOS: Reporte Banco
// ============================================

export interface LineaArchivoBanco {
  tipo_registro: string;
  numero_cuenta_destino: string;
  tipo_cuenta: string;
  numero_documento: string;
  nombre_beneficiario: string;
  valor: number;
  referencia?: string;
  codigo_banco?: string;
}

export interface ReporteBanco {
  periodo_id: number;
  periodo_codigo: string;
  banco_codigo: string;
  banco_nombre: string;
  fecha_generacion: string;
  fecha_pago: string;
  cuenta_origen: string;
  total_empleados: number;
  total_pagar: number;
  formato: string;
  lineas: LineaArchivoBanco[];
  archivo?: string;
}

// ============================================
// TIPOS: Desprendible de Pago
// ============================================

export interface ReporteDesprendible {
  periodo_codigo: string;
  periodo_descripcion: string;
  empresa_nombre: string;
  empresa_nit: string;
  fecha_pago: string;
  // Datos empleado
  empleado_documento: string;
  empleado_nombre: string;
  empleado_cargo: string;
  empleado_dependencia?: string;
  empleado_fecha_ingreso: string;
  empleado_tipo_contrato: string;
  empleado_tipo_salario: string;
  // Salarios
  salario_basico: number;
  dias_trabajados: number;
  // Devengados
  devengados: {
    concepto: string;
    cantidad?: number;
    valor: number;
  }[];
  total_devengados: number;
  // Deducciones
  deducciones: {
    concepto: string;
    porcentaje?: number;
    valor: number;
  }[];
  total_deducciones: number;
  // Neto
  neto_pagar: number;
  // Aportes empleador (información)
  aportes_empleador?: {
    salud: number;
    pension: number;
    riesgos: number;
    sena: number;
    icbf: number;
    caja: number;
    total: number;
  };
  // Provisiones (información)
  provisiones?: {
    cesantias: number;
    intereses_cesantias: number;
    prima: number;
    vacaciones: number;
    total: number;
  };
}

// ============================================
// TIPOS: Reporte de Provisiones
// ============================================

export interface LineaProvision {
  empleado_id: number;
  empleado_documento: string;
  empleado_nombre: string;
  salario_base: number;
  dias_trabajados: number;
  provision_cesantias: number;
  provision_intereses: number;
  provision_prima: number;
  provision_vacaciones: number;
  total_provision: number;
}

export interface ReporteProvisiones {
  periodo_id: number;
  periodo_codigo: string;
  fecha_corte: string;
  fecha_generacion: string;
  total_empleados: number;
  total_cesantias: number;
  total_intereses: number;
  total_prima: number;
  total_vacaciones: number;
  total_general: number;
  detalle: LineaProvision[];
}

// ============================================
// TIPOS: Reporte Consolidado
// ============================================

export interface ReporteConsolidado {
  periodo_id: number;
  periodo_codigo: string;
  tipo_nomina: string;
  fecha_generacion: string;
  total_empleados: number;
  resumen: {
    total_salarios: number;
    total_horas_extras: number;
    total_comisiones: number;
    total_bonificaciones: number;
    total_otros_devengados: number;
    total_devengados: number;
    total_salud_empleado: number;
    total_pension_empleado: number;
    total_fsp: number;
    total_retencion: number;
    total_otras_deducciones: number;
    total_deducciones: number;
    total_neto_pagar: number;
    total_salud_empleador: number;
    total_pension_empleador: number;
    total_riesgos: number;
    total_sena: number;
    total_icbf: number;
    total_caja: number;
    total_aportes_empleador: number;
    total_provisiones: number;
    costo_total_nomina: number;
  };
  por_dependencia?: {
    dependencia: string;
    empleados: number;
    total_devengado: number;
    total_deducido: number;
    neto_pagar: number;
  }[];
  por_centro_costo?: {
    centro_costo: string;
    empleados: number;
    total_devengado: number;
    total_deducido: number;
    neto_pagar: number;
  }[];
}

// ============================================
// TIPOS: Reporte Costo Laboral
// ============================================

export interface LineaCostoLaboral {
  empleado_id: number;
  empleado_nombre: string;
  cargo: string;
  dependencia?: string;
  salario_base: number;
  total_devengado: number;
  costo_seguridad_social: number;
  costo_parafiscales: number;
  costo_prestaciones: number;
  costo_total: number;
  factor_prestacional: number;
}

export interface ReporteCostoLaboral {
  periodo_id?: number;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_generacion: string;
  total_empleados: number;
  totales: {
    salarios: number;
    seguridad_social: number;
    parafiscales: number;
    prestaciones: number;
    costo_total: number;
    factor_prestacional_promedio: number;
  };
  detalle: LineaCostoLaboral[];
}

// ============================================
// TIPOS: Reporte Ausentismo
// ============================================

export interface LineaAusentismo {
  empleado_id: number;
  empleado_nombre: string;
  cargo: string;
  dependencia?: string;
  dias_incapacidad: number;
  dias_licencia: number;
  dias_vacaciones: number;
  dias_ausencia: number;
  total_dias_ausente: number;
  porcentaje_ausentismo: number;
}

export interface ReporteAusentismo {
  fecha_inicio: string;
  fecha_fin: string;
  fecha_generacion: string;
  total_empleados: number;
  dias_laborables: number;
  totales: {
    dias_incapacidad: number;
    dias_licencia: number;
    dias_vacaciones: number;
    dias_ausencia: number;
    total_dias_ausentes: number;
    porcentaje_ausentismo: number;
  };
  por_tipo_ausencia?: {
    tipo: string;
    cantidad: number;
    dias: number;
    porcentaje: number;
  }[];
  detalle: LineaAusentismo[];
}

// ============================================
// TIPOS: Reporte Horas Extras
// ============================================

export interface LineaHorasExtras {
  empleado_id: number;
  empleado_nombre: string;
  cargo: string;
  dependencia?: string;
  valor_hora_ordinaria: number;
  horas_extra_diurna: number;
  horas_extra_nocturna: number;
  horas_extra_dom_diurna: number;
  horas_extra_dom_nocturna: number;
  recargo_nocturno: number;
  recargo_dominical: number;
  total_horas: number;
  valor_total: number;
}

export interface ReporteHorasExtras {
  periodo_id?: number;
  fecha_inicio: string;
  fecha_fin: string;
  fecha_generacion: string;
  total_empleados: number;
  totales: {
    horas_extra_diurna: number;
    horas_extra_nocturna: number;
    horas_extra_dom_diurna: number;
    horas_extra_dom_nocturna: number;
    recargo_nocturno: number;
    recargo_dominical: number;
    total_horas: number;
    valor_total: number;
  };
  detalle: LineaHorasExtras[];
}

// ============================================
// TIPOS: Reporte Contabilización
// ============================================

export interface AsientoContable {
  cuenta_contable: string;
  nombre_cuenta: string;
  centro_costo?: string;
  tercero_documento?: string;
  tercero_nombre?: string;
  debito: number;
  credito: number;
  concepto: string;
}

export interface ReporteContabilizacion {
  periodo_id: number;
  periodo_codigo: string;
  fecha_contabilizacion: string;
  fecha_generacion: string;
  total_debitos: number;
  total_creditos: number;
  diferencia: number;
  cuadrado: boolean;
  asientos: AsientoContable[];
  resumen_por_cuenta?: {
    cuenta: string;
    nombre: string;
    total_debito: number;
    total_credito: number;
  }[];
}

// ============================================
// TIPOS: Resumen General de Reportes
// ============================================

export interface ResumenReporte {
  tipo_reporte: string;
  periodo_codigo?: string;
  fecha_generacion: string;
  total_registros: number;
  valor_total?: number;
  estado: string;
  url_descarga?: string;
}

// ============================================
// CONSTANTES: Tipos de Reportes
// ============================================

export const TIPOS_REPORTE = [
  { value: 'pila', label: 'Planilla PILA' },
  { value: 'banco', label: 'Archivo Plano Banco' },
  { value: 'desprendibles', label: 'Desprendibles de Pago' },
  { value: 'provisiones', label: 'Provisiones' },
  { value: 'consolidado', label: 'Consolidado de Nómina' },
  { value: 'costo_laboral', label: 'Costo Laboral' },
  { value: 'ausentismo', label: 'Ausentismo' },
  { value: 'horas_extras', label: 'Horas Extras' },
  { value: 'contabilizacion', label: 'Contabilización' },
] as const;

export const FORMATOS_REPORTE = [
  { value: 'json', label: 'JSON' },
  { value: 'excel', label: 'Excel (.xlsx)' },
  { value: 'pdf', label: 'PDF' },
  { value: 'csv', label: 'CSV' },
  { value: 'txt', label: 'Texto Plano (.txt)' },
] as const;

export const BANCOS_FORMATO_ARCHIVO = [
  { value: 'ach', label: 'ACH Colombia' },
  { value: 'bancolombia', label: 'Bancolombia' },
  { value: 'davivienda', label: 'Davivienda' },
  { value: 'bogota', label: 'Banco de Bogotá' },
  { value: 'occidente', label: 'Banco de Occidente' },
  { value: 'popular', label: 'Banco Popular' },
  { value: 'bbva', label: 'BBVA Colombia' },
  { value: 'generico', label: 'Formato Genérico' },
] as const;
