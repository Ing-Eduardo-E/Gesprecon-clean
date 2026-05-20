/**
 * Mappers para transformación de datos - Empresa
 * Sistema GESPRECON - Clean Architecture
 *
 * Principios aplicados:
 * - Single Responsibility: Cada mapper transforma un tipo específico
 * - Dependency Inversion: Trabaja con abstracciones (interfaces)
 * - Separation of Concerns: Separa la lógica de transformación de otras capas
 *
 * Responsabilidad:
 * - Transformar datos de API a entidades de dominio
 * - Transformar entidades de dominio a DTOs para API
 * - Transformar datos de formulario a DTOs
 */

import { EmpresaEntity } from '../entities/Empresa.entity'
import type {
  Empresa,
  CreateEmpresaDTO,
  UpdateEmpresaDTO,
  ApiSuccessResponse,
  TipoEmpresa,
  SectorEmpresa,
  DepartamentoColombia
} from '../../types/empresa.types'

// ============================================================================
// MAPPERS: API → DOMAIN
// ============================================================================

/**
 * Transformar respuesta de API a entidad de dominio
 *
 * @param apiResponse - Respuesta exitosa de la API
 * @returns Entidad de dominio Empresa
 */
export function mapApiResponseToEntity(
  apiResponse: ApiSuccessResponse<Empresa>
): EmpresaEntity {
  return EmpresaEntity.fromApiData(apiResponse.data)
}

/**
 * Transformar datos planos de API a entidad de dominio
 *
 * @param apiData - Datos de empresa desde API
 * @returns Entidad de dominio Empresa
 */
export function mapApiDataToEntity(apiData: Empresa): EmpresaEntity {
  return EmpresaEntity.fromApiData(apiData)
}

/**
 * Transformar array de datos de API a array de entidades
 *
 * @param apiDataArray - Array de empresas desde API
 * @returns Array de entidades de dominio
 */
export function mapApiDataArrayToEntities(
  apiDataArray: Empresa[]
): EmpresaEntity[] {
  return apiDataArray.map((data) => mapApiDataToEntity(data))
}

// ============================================================================
// MAPPERS: DOMAIN → DTO
// ============================================================================

/**
 * Transformar entidad de dominio a DTO de actualización
 * Solo incluye campos modificables
 *
 * @param entity - Entidad de dominio
 * @returns DTO para actualización
 */
export function mapEntityToUpdateDTO(entity: EmpresaEntity): UpdateEmpresaDTO {
  return {
    nombre: entity.nombre,
    razon_social: entity.razon_social,
    tipo: entity.tipo,
    sector: entity.sector,
    direccion: entity.direccion,
    telefono: entity.telefono,
    email: entity.email
  }
}

/**
 * Transformar entidad de dominio a objeto plano de API
 *
 * @param entity - Entidad de dominio
 * @returns Objeto plano compatible con API
 */
export function mapEntityToApiData(entity: EmpresaEntity): Empresa {
  return entity.toPlainObject()
}

// ============================================================================
// MAPPERS: FORM → DTO
// ============================================================================

/**
 * Datos de formulario de creación
 */
export interface CreateEmpresaFormData {
  nit: string
  nombre: string
  razon_social: string
  tipo: string
  sector: string
  departamento: string
  ciudad: string
  direccion: string
  telefono: string
  email: string
}

/**
 * Datos de formulario de actualización
 */
export interface UpdateEmpresaFormData {
  nombre?: string
  razon_social?: string
  tipo?: string
  sector?: string
  direccion?: string
  telefono?: string
  email?: string
}

/**
 * Transformar datos de formulario de creación a DTO
 *
 * @param formData - Datos del formulario
 * @returns DTO para creación
 */
export function mapCreateFormToDTO(
  formData: CreateEmpresaFormData
): CreateEmpresaDTO {
  return {
    nit: formData.nit.trim(),
    nombre: formData.nombre.trim(),
    razon_social: formData.razon_social.trim(),
    tipo: formData.tipo as TipoEmpresa,
    sector: formData.sector as SectorEmpresa,
    departamento: formData.departamento as DepartamentoColombia,
    ciudad: formData.ciudad.trim(),
    direccion: formData.direccion.trim(),
    telefono: formData.telefono.trim(),
    email: formData.email.toLowerCase().trim()
  }
}

/**
 * Transformar datos de formulario de actualización a DTO
 *
 * @param formData - Datos del formulario
 * @returns DTO para actualización
 */
export function mapUpdateFormToDTO(
  formData: UpdateEmpresaFormData
): UpdateEmpresaDTO {
  const dto: UpdateEmpresaDTO = {}

  if (formData.nombre !== undefined) {
    dto.nombre = formData.nombre.trim()
  }
  if (formData.razon_social !== undefined) {
    dto.razon_social = formData.razon_social.trim()
  }
  if (formData.tipo !== undefined) {
    dto.tipo = formData.tipo as TipoEmpresa
  }
  if (formData.sector !== undefined) {
    dto.sector = formData.sector as SectorEmpresa
  }
  if (formData.direccion !== undefined) {
    dto.direccion = formData.direccion.trim()
  }
  if (formData.telefono !== undefined) {
    dto.telefono = formData.telefono.trim()
  }
  if (formData.email !== undefined) {
    dto.email = formData.email.toLowerCase().trim()
  }

  return dto
}

// ============================================================================
// MAPPERS: DOMAIN → FORM
// ============================================================================

/**
 * Transformar entidad de dominio a datos de formulario
 * Útil para prellenar formularios de edición
 *
 * @param entity - Entidad de dominio
 * @returns Datos para inicializar formulario
 */
export function mapEntityToFormData(
  entity: EmpresaEntity
): UpdateEmpresaFormData {
  return {
    nombre: entity.nombre,
    razon_social: entity.razon_social,
    tipo: entity.tipo,
    sector: entity.sector,
    direccion: entity.direccion,
    telefono: entity.telefono,
    email: entity.email
  }
}

// ============================================================================
// MAPPERS: UTILITIES
// ============================================================================

/**
 * Sanitizar datos de formulario
 * Remueve espacios en blanco y normaliza campos
 *
 * @param formData - Datos del formulario
 * @returns Datos sanitizados
 */
export function sanitizeFormData<T extends Record<string, unknown>>(
  formData: T
): T {
  const sanitized = { ...formData } as Record<string, unknown>

  Object.keys(sanitized).forEach((key) => {
    const value = sanitized[key]
    if (typeof value === 'string') {
      // Trim espacios en blanco
      sanitized[key] = value.trim()

      // Normalizar email a lowercase
      if (key === 'email' && sanitized[key]) {
        sanitized[key] = (sanitized[key] as string).toLowerCase()
      }
    }
  })

  return sanitized as T
}

/**
 * Comparar dos entidades de empresa para detectar cambios
 *
 * @param original - Entidad original
 * @param updated - Entidad actualizada
 * @returns true si hay cambios, false si son iguales
 */
export function hasChanges(
  original: EmpresaEntity,
  updated: Partial<UpdateEmpresaDTO>
): boolean {
  // Solo comparar campos que existen en la entidad (excluir sitio_web)
  type ValidKeys = Exclude<keyof UpdateEmpresaDTO, 'sitio_web'>
  const changes: ValidKeys[] = [
    'nombre',
    'razon_social',
    'tipo',
    'sector',
    'direccion',
    'telefono',
    'email'
  ]

  return changes.some((key) => {
    if (updated[key] === undefined) return false
    return original[key] !== updated[key]
  })
}

/**
 * Obtener solo los campos modificados
 * Útil para enviar solo cambios reales a la API
 *
 * @param original - Entidad original
 * @param formData - Datos del formulario
 * @returns DTO con solo campos modificados
 */
export function getModifiedFields(
  original: EmpresaEntity,
  formData: UpdateEmpresaFormData
): UpdateEmpresaDTO {
  const dto: UpdateEmpresaDTO = {}

  if (formData.nombre !== undefined && formData.nombre !== original.nombre) {
    dto.nombre = formData.nombre.trim()
  }
  if (
    formData.razon_social !== undefined &&
    formData.razon_social !== original.razon_social
  ) {
    dto.razon_social = formData.razon_social.trim()
  }
  if (formData.tipo !== undefined && formData.tipo !== original.tipo) {
    dto.tipo = formData.tipo as TipoEmpresa
  }
  if (formData.sector !== undefined && formData.sector !== original.sector) {
    dto.sector = formData.sector as SectorEmpresa
  }
  if (
    formData.direccion !== undefined &&
    formData.direccion !== original.direccion
  ) {
    dto.direccion = formData.direccion.trim()
  }
  if (
    formData.telefono !== undefined &&
    formData.telefono !== original.telefono
  ) {
    dto.telefono = formData.telefono.trim()
  }
  if (formData.email !== undefined && formData.email !== original.email) {
    dto.email = formData.email.toLowerCase().trim()
  }

  return dto
}
