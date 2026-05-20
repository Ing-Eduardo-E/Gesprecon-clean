import type { ListParams } from '@/types'

export type TipoContrato =
  | 'PLANTA'
  | 'CONTRATISTA'
  | 'PROVISIONAL'
  | 'LIBRE_NOMBRAMIENTO'
  | 'SUPERNUMERARIO'

export type Cargo = {
  id: number
  nombre: string
  codigo: string
  grado: string
}

export type CentrosCostos = {
  id: number
  codigo: string
  nombre: string
}

export type Empleado = {
  id: number
  primer_nombre: string
  segundo_nombre: string | null
  primer_apellido: string
  segundo_apellido: string | null
  nombre_completo: string
  tipo_identificacion: string
  numero_identificacion: string
  fecha_nacimiento: string
  fecha_ingreso: string
  fecha_retiro: string | null
  estado: 'ACTIVO' | 'INACTIVO'
  tipo_contrato: TipoContrato
  cargo: Cargo | null
  centro_costos: CentrosCostos | null
  salario_basico: string
  correo: string | null
  celular: string | null
  empresa: number
  created_at: string
  updated_at: string
}

export type ListarEmpleadosParams = ListParams & {
  search?: string
  estado?: 'ACTIVO' | 'INACTIVO' | ''
  tipo_contrato?: string
  cargo?: string
  centro_costos?: string
}
