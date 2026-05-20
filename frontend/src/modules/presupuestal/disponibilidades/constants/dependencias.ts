// Listas base de dependencias según tipo de entidad
// Fuente orientativa: práctica común en entidades territoriales (Ley 136 de 1994, organización municipal)
// y estructuras típicas en EICE de servicios públicos (Ley 142 de 1994). No exhaustivo.

export const TipoEntidadDependencias = {
  ENTIDAD_PUBLICA: 'PUBLICA',
  EICE: 'EICE',
} as const

export type TipoEntidadDependencias = typeof TipoEntidadDependencias[keyof typeof TipoEntidadDependencias]

export const DEPENDENCIAS_ENTIDAD_PUBLICA: string[] = [
  // Despacho y control
  'Despacho del Alcalde',
  'Secretaría General',
  'Oficina Jurídica',
  'Oficina de Planeación',
  'Oficina de Control Interno',
  'Oficina de Comunicaciones',
  'Oficina de Sistemas / TIC',
  // Secretarías sectoriales
  'Secretaría de Hacienda',
  'Secretaría de Gobierno',
  'Secretaría de Planeación',
  'Secretaría de Salud',
  'Secretaría de Educación',
  'Secretaría de Obras Públicas / Infraestructura',
  'Secretaría de Desarrollo Social',
  'Secretaría de Desarrollo Económico',
  'Secretaría de Tránsito y Transporte',
  'Secretaría de Agricultura y Desarrollo Rural',
  'Secretaría de Medio Ambiente',
  'Secretaría de Cultura, Recreación y Deporte',
  'Secretaría de la Mujer y Equidad de Género',
  // Gestión administrativa
  'Secretaría Administrativa',
  'Talento Humano',
  'Tesorería',
  'Presupuesto',
  'Almacén e Inventarios',
  'Servicios Generales',
  'Contratación',
  // Entidades de control y participación
  'Concejo Municipal',
  'Personería Municipal',
  'Contraloría Municipal',
  // Otras entidades municipales relacionadas
  'Inspección de Policía',
  'UMATA (Unidad Municipal de Asistencia Técnica)',
  'Comisaría de Familia',
  'Gestión del Riesgo de Desastres',
  'Casa de la Cultura',
  'Biblioteca Municipal',
]

export const DEPENDENCIAS_PERSONERIA_MUNICIPAL: string[] = [
  'Despacho del Personero',
  'Secretaría General de la Personería',
  'Delegada de Derechos Humanos',
  'Delegada de Ministerio Público',
  'Delegada de Vigilancia Administrativa',
  'Delegada de Asuntos Electorales',
  'Delegada de Asuntos Penales y Civiles',
  'Delegada de Familia, Infancia y Adolescencia',
  'Atención al Ciudadano / PQRD',
  'Control Interno Disciplinario',
  'Talento Humano de la Personería',
  'Tesorería / Presupuesto de la Personería',
  'Archivo y Correspondencia',
]

export const DEPENDENCIAS_EICE_SERVICIOS_PUBLICOS: string[] = [
  // Gobierno corporativo
  'Gerencia General',
  'Secretaría General de la Empresa',
  'Asesoría Jurídica',
  'Planeación Estratégica y Control',
  'Auditoría Interna / Control Interno',
  // Áreas misionales por servicio
  'Gerencia de Acueducto y Alcantarillado',
  'Operación y Mantenimiento de Acueducto',
  'Operación y Mantenimiento de Alcantarillado',
  'Gerencia de Aseo y Recolección',
  'Operación de Aseo y Limpieza',
  'Gerencia Comercial',
  'Atención al Usuario y Servicio al Cliente',
  'Gestión de Clientes y Facturación',
  'Gestión de Cartera y Cobranza',
  'Medición y Lectura de Consumos',
  // Áreas técnicas especializadas
  'Ingeniería y Proyectos',
  'Laboratorio de Calidad de Agua',
  'Gestión Ambiental y Sostenibilidad',
  'Mantenimiento Preventivo y Correctivo',
  'Gestión de Activos e Inventarios',
  // Soporte administrativo
  'Gerencia Administrativa y Financiera',
  'Finanzas y Tesorería',
  'Contabilidad y Presupuesto',
  'Talento Humano',
  'Seguridad y Salud en el Trabajo (SST)',
  'Contratación y Compras',
  'Almacén General',
  'Sistemas de Información / TIC',
  'Comunicaciones y Marketing',
]

// Utilidad para obtener lista por tipo de empresa. Para personerías usar su propio set si el nombre contiene "Personería".
export function obtenerDependenciasPorTipo(empresaNombre: string | undefined, tipo: TipoEntidadDependencias) {
  if (empresaNombre && empresaNombre.toLowerCase().includes('personer')) {
    return DEPENDENCIAS_PERSONERIA_MUNICIPAL
  }
  if (tipo === TipoEntidadDependencias.EICE) return DEPENDENCIAS_EICE_SERVICIOS_PUBLICOS
  return DEPENDENCIAS_ENTIDAD_PUBLICA
}
