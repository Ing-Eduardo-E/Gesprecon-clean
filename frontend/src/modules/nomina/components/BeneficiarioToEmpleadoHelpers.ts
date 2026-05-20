import type { BeneficiarioToEmpleadoData } from '../types/integration.types'

// ── Tipos ───────────────────────────────────────────────────────────────────

export interface BeneficiarioToEmpleadoModalProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  onSuccess?: (empleadoCreado: unknown) => void
}

// ── Validación ───────────────────────────────────────────────────────────────

export const validateForm = (data: Omit<BeneficiarioToEmpleadoData, 'beneficiario'>): Record<string, string> => {
  const errors: Record<string, string> = {}
  if (!data.tipo_contrato) errors.tipo_contrato = 'El tipo de contrato es requerido'
  if (!data.categoria) errors.categoria = 'La categoría es requerida'
  if (!data.salario_basico || data.salario_basico <= 0) errors.salario_basico = 'El salario básico es requerido y debe ser mayor a 0'
  if (!data.fecha_ingreso) errors.fecha_ingreso = 'La fecha de ingreso es requerida'
  if (!data.tipo_jornada) errors.tipo_jornada = 'El tipo de jornada es requerido'
  if (!data.tipo_cuenta) errors.tipo_cuenta = 'El tipo de cuenta es requerido'
  if (!data.numero_cuenta) errors.numero_cuenta = 'El número de cuenta es requerido'
  if (!data.banco) errors.banco = 'El banco es requerido'
  if (!data.eps) errors.eps = 'La EPS es requerida'
  if (!data.fondo_pension) errors.fondo_pension = 'El fondo de pensiones es requerido'
  if (!data.fondo_cesantias) errors.fondo_cesantias = 'El fondo de cesantías es requerido'
  if (!data.arl) errors.arl = 'La ARL es requerida'
  if (!data.caja_compensacion) errors.caja_compensacion = 'La caja de compensación es requerida'
  return errors
}

// ── Constantes ───────────────────────────────────────────────────────────────

export const BANCOS_COLOMBIA = [
  'Bancolombia', 'Banco de Bogotá', 'Banco Davivienda', 'BBVA Colombia',
  'Banco Popular', 'Banco Colpatria', 'Banco GNB Sudameris', 'Banco de Occidente',
  'Banco Caja Social', 'Banco Agrario de Colombia', 'Banco AV Villas', 'Banco Pichincha',
  'Banco Cooperativo Coopcentral', 'Banco Serfinanza', 'Bancamía', 'Banco Mundo Mujer',
  'Banco W', 'Banco Falabella', 'Banco Finandina', 'Banco Santander de Negocios Colombia',
  'Banco J.P. Morgan Colombia', 'Banco Itaú', 'Scotiabank Colpatria', 'Banco Credifinanciera',
  'Banco Multibank', 'BNP Paribas Colombia', 'Citibank Colombia', 'Confiar Cooperativa Financiera',
  'Coofinep Cooperativa Financiera', 'Cotrafa Cooperativa Financiera', 'Daviplata', 'Nequi',
  'Lulo Bank', 'Rappipay', 'Nu Colombia', 'Otro',
].sort()

export const tiposContrato = [
  { value: 'TERMINO_INDEFINIDO', label: 'Término Indefinido' },
  { value: 'TERMINO_FIJO', label: 'Término Fijo' },
  { value: 'OBRA_LABOR', label: 'Obra Labor' },
  { value: 'PRESTACION_SERVICIOS', label: 'Prestación de Servicios' },
]

export const categorias = [
  { value: 'ADMINISTRATIVO', label: 'Administrativo' },
  { value: 'OPERATIVO', label: 'Operativo' },
  { value: 'TECNICO', label: 'Técnico' },
  { value: 'PROFESIONAL', label: 'Profesional' },
  { value: 'DIRECTIVO', label: 'Directivo' },
]

export const tiposJornada = [
  { value: 'COMPLETA', label: 'Completa' },
  { value: 'MEDIO_TIEMPO', label: 'Medio Tiempo' },
  { value: 'POR_HORAS', label: 'Por Horas' },
]

export const tiposCuenta = [
  { value: 'AHORROS', label: 'Ahorros' },
  { value: 'CORRIENTE', label: 'Corriente' },
]