import type { CDPFormData } from '../types/cdp.types'
import { DEPENDENCIAS_ENTIDAD_PUBLICA, DEPENDENCIAS_EICE_SERVICIOS_PUBLICOS, DEPENDENCIAS_PERSONERIA_MUNICIPAL } from './dependencias'

// Opciones típicas por tipo de entidad (sugerencias para Selects)
export const CARGOS_ALCALDIA = [
  'Secretario de Hacienda',
  'Jefe de Presupuesto',
  'Director Financiero',
  'Tesorero Municipal',
  'Jefe de Contratación',
]

export const RESPONSABLES_ALCALDIA = [
  'Secretario de Hacienda',
  'Jefe de Presupuesto',
  'Director Financiero',
]

export const CARGOS_PERSONERIA = [
  'Personero Municipal',
  'Secretaria General',
  'Auxiliar Contable',
]

export const RESPONSABLES_PERSONERIA = [
  'Personero Municipal',
  'Secretaria General',
]

export const CARGOS_EICE = [
  'Gerente General',
  'Director Financiero',
  'Jefe de Presupuesto',
]

export const RESPONSABLES_EICE = [
  'Gerente General',
  'Director Financiero',
]

export type CDPFormPreset = {
  hiddenFields: (keyof CDPFormData)[]
  defaults: Partial<CDPFormData>
  dependenciaOptions: string[]
  responsableOptions: string[]
  cargoOptions: string[]
}

export const PRESET_ALCALDIA: CDPFormPreset = {
  hiddenFields: [],
  defaults: {
    situacion_fondos: 'APROPIACION',
    dias_vigencia_cdp: 30,
  },
  dependenciaOptions: DEPENDENCIAS_ENTIDAD_PUBLICA,
  responsableOptions: RESPONSABLES_ALCALDIA,
  cargoOptions: CARGOS_ALCALDIA,
}

export const PRESET_PERSONERIA: CDPFormPreset = {
  hiddenFields: [
    'plazo_estimado',
    'modalidad_contractual',
  ],
  defaults: {
    situacion_fondos: 'APROPIACION',
    dias_vigencia_cdp: 30,
    dependencia_solicitante: 'Despacho del Personero',
    cargo_responsable: 'Personero Municipal',
  },
  dependenciaOptions: DEPENDENCIAS_PERSONERIA_MUNICIPAL,
  responsableOptions: RESPONSABLES_PERSONERIA,
  cargoOptions: CARGOS_PERSONERIA,
}

export const PRESET_EICE: CDPFormPreset = {
  hiddenFields: [
  ],
  defaults: {
    situacion_fondos: 'APROPIACION',
    dias_vigencia_cdp: 30,
  },
  dependenciaOptions: DEPENDENCIAS_EICE_SERVICIOS_PUBLICOS,
  responsableOptions: RESPONSABLES_EICE,
  cargoOptions: CARGOS_EICE,
}

export function seleccionarPreset(tipoEmpresa: 'PUBLICA' | 'EICE' | 'PERSONERIA') {
  if (tipoEmpresa === 'PERSONERIA') return PRESET_PERSONERIA
  if (tipoEmpresa === 'EICE') return PRESET_EICE
  return PRESET_ALCALDIA
}
